#!/usr/bin/env python3
"""Modbus RTU 帧构造 / 解析 / 异常帧生成 + 虚拟从站。

纯标准库，不依赖真实硬件：虚拟从站把「写单寄存器（0x06）」「读保持寄存器（0x03）」
的协议行为与业务规则（地址合法性、量程限幅）都模拟出来，用来跑异常用例。
"""
import struct
from typing import Dict, Optional


# ---------- CRC ----------
def crc16(data: bytes) -> int:
    """标准 Modbus CRC16（多项式 0xA001），返回 16 位整数。"""
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            if crc & 1:
                crc = (crc >> 1) ^ 0xA001
            else:
                crc >>= 1
    return crc & 0xFFFF


def append_crc(pdu: bytes) -> bytes:
    c = crc16(pdu)
    return pdu + bytes([c & 0xFF, c >> 8])  # 低字节在前


def check_crc(frame: bytes) -> bool:
    if len(frame) < 4:
        return False
    return crc16(frame[:-2]) == (frame[-1] << 8 | frame[-2])


# ---------- 正常帧 ----------
def build_write_single(addr: int, reg: int, value: int) -> bytes:
    """功能码 0x06：写单个保持寄存器。"""
    return append_crc(struct.pack(">BBHH", addr, 0x06, reg, value))


def build_read_holding(addr: int, start: int, count: int) -> bytes:
    """功能码 0x03：读保持寄存器。"""
    return append_crc(struct.pack(">BBHH", addr, 0x03, start, count))


def build_read_response(addr: int, fc: int, values) -> bytes:
    body = b"".join(struct.pack(">H", v) for v in values)
    return append_crc(struct.pack(">BBB", addr, fc, len(body)) + body)


def build_exception(addr: int, fc: int, code: int) -> bytes:
    """异常响应：功能码最高位置 1，后跟异常码（0x02 非法地址 / 0x03 非法数据值）。"""
    return append_crc(struct.pack(">BBB", addr, fc | 0x80, code))


def parse(frame: bytes) -> Dict:
    """解析请求帧，返回字段字典；不认识的功能码只给 fc。"""
    if len(frame) < 4:
        raise ValueError("frame too short")
    addr, fc = frame[0], frame[1]
    info = {"addr": addr, "fc": fc, "crc_ok": check_crc(frame)}
    if fc in (0x03, 0x06) and len(frame) == 8:
        a, b = struct.unpack(">HH", frame[2:6])
        info["reg" if fc == 0x06 else "start"] = a
        info["value" if fc == 0x06 else "count"] = b
    return info


# ---------- 异常帧（不合法 / 不合规，用于异常用例） ----------
def bad_crc(frame: bytes) -> bytes:
    """仅破坏 CRC：从站应丢弃、不响应。"""
    return frame[:-1] + bytes([frame[-1] ^ 0xFF])


def half_frame(frame: bytes) -> bytes:
    """只发一半的帧（半帧 / 粘包场景）。"""
    return frame[: len(frame) // 2]


def wrong_slave(frame: bytes, addr: int) -> bytes:
    """把从站地址改成别的设备：目标从站应忽略。"""
    return bytes([addr]) + frame[1:]


def out_of_range_write(addr: int, reg: int, value: int) -> bytes:
    """协议层合法、但数值超出业务量程：从站应回 0x03 且不改值。"""
    return build_write_single(addr, reg, value)


def no_response():
    """超时无响应：用 None 表示。"""
    return None


# ---------- 虚拟从站 ----------
class VirtualSlave:
    """按脱敏规则模拟一台设备：
    - 可写寄存器 0x0100–0x0103（目标值 / 控制字），量程 0–1000；
    - 写入超过 1000 回异常码 0x03 且保持原值；写只读地址回 0x02；
    - CRC 错、半帧、地址不是自己：一律不响应。
    """

    def __init__(self, addr: int = 1, limit: int = 1000):
        self.addr = addr
        self.limit = limit
        self.writable = set(range(0x0100, 0x0104))
        self.holding: Dict[int, int] = {r: 0 for r in self.writable}

    def handle(self, frame: Optional[bytes]) -> Optional[bytes]:
        if not frame:
            return None
        if not check_crc(frame):
            return None
        if frame[0] != self.addr:
            return None
        info = parse(frame)
        if info["fc"] == 0x06 and len(frame) == 8:
            reg, value = info["reg"], info["value"]
            if reg not in self.writable:
                return build_exception(self.addr, 0x06, 0x02)
            if value > self.limit:
                return build_exception(self.addr, 0x06, 0x03)
            self.holding[reg] = value
            return frame  # 正常响应：原样回显
        if info["fc"] == 0x03 and len(frame) == 8:
            start, count = info["start"], info["count"]
            if not (1 <= count <= 10):
                return build_exception(self.addr, 0x03, 0x03)
            values = [self.holding.get(start + i, 0) for i in range(count)]
            return build_read_response(self.addr, 0x03, values)
        return build_exception(self.addr, info["fc"], 0x01)
