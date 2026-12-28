"""虚拟从站的正常 / 异常用例（纯标准库 unittest）。运行：python3 -m unittest discover -s tools/tests -v"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from modbus_rtu import (  # noqa: E402
    VirtualSlave,
    append_crc,
    bad_crc,
    build_exception,
    build_read_holding,
    build_write_single,
    check_crc,
    crc16,
    half_frame,
    parse,
    wrong_slave,
)

REG = 0x0100


class TestCrc(unittest.TestCase):
    def test_known_vector(self):
        # 经典向量：01 03 00 00 00 0A → CRC = CD C5（低字节在前）
        self.assertEqual(crc16(bytes.fromhex("01030000000A")), 0xCDC5)

    def test_append_and_check(self):
        frame = append_crc(bytes.fromhex("01030000000A"))
        self.assertEqual(frame.hex().upper(), "01030000000AC5CD")
        self.assertTrue(check_crc(frame))
        self.assertFalse(check_crc(bad_crc(frame)))


class TestVirtualSlave(unittest.TestCase):
    def setUp(self):
        self.slave = VirtualSlave(addr=1, limit=1000)

    def test_write_normal_and_read_back(self):
        req = build_write_single(1, REG, 500)
        rsp = self.slave.handle(req)
        self.assertEqual(rsp, req)  # 回显
        read_rsp = self.slave.handle(build_read_holding(1, REG, 1))
        self.assertEqual(read_rsp[:4], bytes([1, 0x03, 0x02, 0x01]))  # 500 = 0x01F4

    def test_write_boundary_max_ok(self):
        self.assertEqual(self.slave.handle(build_write_single(1, REG, 1000)), build_write_single(1, REG, 1000))

    def test_write_out_of_range_exception_03_keeps_value(self):
        self.slave.handle(build_write_single(1, REG, 1000))
        rsp = self.slave.handle(build_write_single(1, REG, 1001))
        self.assertEqual(rsp, build_exception(1, 0x06, 0x03))
        self.assertEqual(self.slave.holding[REG], 1000)

    def test_write_readonly_register_exception_02(self):
        rsp = self.slave.handle(build_write_single(1, 0x0200, 1))
        self.assertEqual(rsp, build_exception(1, 0x06, 0x02))

    def test_bad_crc_no_response(self):
        self.assertIsNone(self.slave.handle(bad_crc(build_write_single(1, REG, 10))))

    def test_half_frame_no_response(self):
        self.assertIsNone(self.slave.handle(half_frame(build_write_single(1, REG, 10))))

    def test_wrong_slave_no_response(self):
        self.assertIsNone(self.slave.handle(wrong_slave(build_write_single(1, REG, 10), 2)))

    def test_parse_fields(self):
        info = parse(build_write_single(1, REG, 42))
        self.assertEqual((info["addr"], info["fc"], info["reg"], info["value"], info["crc_ok"]), (1, 0x06, REG, 42, True))


if __name__ == "__main__":
    unittest.main()
