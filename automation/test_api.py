"""接口自动化冒烟（纯标准库 unittest，自带被测服务）。

运行：python3 -m unittest automation.test_api -v
"""
import json
import os
import sys
import unittest
from urllib.request import urlopen

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from demo_app.server import create_server  # noqa: E402


class TestApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = create_server(0)
        cls.base = f"http://127.0.0.1:{cls.httpd.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def get(self, path):
        with urlopen(self.base + path) as r:
            return json.loads(r.read().decode("utf-8"))

    def test_valve_not_started_below_threshold(self):
        d = self.get("/api/valve?current=3.9")
        self.assertEqual((d["status"], d["target"]), ("not_started", 0.0))

    def test_valve_boundary_starts_at_threshold(self):
        d = self.get("/api/valve?current=4.0&samples=10,10,10")
        self.assertEqual(d["status"], "running")
        self.assertEqual(d["target"], 10.0)

    def test_valve_uses_baseline_after_window(self):
        d = self.get("/api/valve?current=6.0&samples=12,12,12,99")
        self.assertEqual(d["baseline"], 12.0)
        self.assertEqual(d["target"], 15.0)

    def test_valve_default_baseline_without_enough_samples(self):
        d = self.get("/api/valve?current=5.0&samples=10,10")
        self.assertEqual((d["baseline"], d["target"]), (10.0, 11.5))

    def test_valve_clamped_to_max_flow(self):
        d = self.get("/api/valve?current=90&samples=90,90,90")
        self.assertEqual((d["target"], d["clamped"]), (100.0, True))

    def test_report_calc_matches_formula(self):
        rows = self.get("/api/report")["rows"]
        for r in rows:
            self.assertAlmostEqual(r["calc"], round(r["run"] * 100.0 / r["plan"], 2))
            self.assertAlmostEqual(r["page"], r["calc"], msg=r["device"])

    def test_report_injected_bug_is_detected(self):
        rows = self.get("/api/report?bug=1")["rows"]
        bad = [r for r in rows if abs(r["page"] - r["calc"]) > 0.01]
        self.assertEqual([r["device"] for r in bad], ["DEV-02"])

    def test_index_page_ok(self):
        with urlopen(self.base + "/") as r:
            self.assertEqual(r.status, 200)
            self.assertIn(b"demo", r.read())


if __name__ == "__main__":
    unittest.main()
