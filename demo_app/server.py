#!/usr/bin/env python3
"""脱敏 demo 服务：控气目标值接口 + 设备稼动率报表接口（纯标准库 http.server）。

用法：python3 demo_app/server.py 8000
接口：
  GET /                     简单索引页
  GET /api/valve?current=5.0&samples=10,10,10   目标气量（启动条件 / 基准建立 / 安全限幅）
  GET /api/report?bug=1     设备稼动率报表（bug=1 时注入一处页面误录，用于演示能对出来）
"""
import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

START_CURRENT = 4.0   # mA：低于此值未启动
DEFAULT_BASELINE = 10.0
MAX_FLOW = 100.0      # 安全限幅
WINDOW = 3            # 基准建立需要的采样点数

# 脱敏虚构：设备, 计划分钟, 运行分钟, 页面显示值
REPORT_ROWS = [
    {"device": "DEV-01", "plan": 1440, "run": 1310, "page": 90.97},
    {"device": "DEV-02", "plan": 720, "run": 655, "page": 90.97},
    {"device": "DEV-03", "plan": 1440, "run": 900, "page": 62.50},
]


def valve_target(current: float, samples) -> dict:
    """规则：未达启动电流不启动；有 3 个采样后用采样均值做基准；输出限幅不超过 MAX_FLOW。"""
    if current < START_CURRENT:
        return {"status": "not_started", "target": 0.0, "baseline": None, "clamped": False}
    if len(samples) >= WINDOW:
        baseline = sum(samples[:WINDOW]) / WINDOW
    else:
        baseline = DEFAULT_BASELINE
    raw = baseline + (current - START_CURRENT) * 1.5
    clamped = raw > MAX_FLOW
    return {"status": "running", "baseline": round(baseline, 2), "target": round(min(raw, MAX_FLOW), 2), "clamped": clamped}


def availability(run: float, plan: float) -> float:
    return round(run * 100.0 / plan, 2)


def report_rows(bug: int = 0):
    rows = []
    for r in REPORT_ROWS:
        page = r["page"]
        if bug and r["device"] == "DEV-02":
            page = 97.22  # 页面误录
        rows.append({**r, "page": page, "calc": availability(r["run"], r["plan"])})
    return rows


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):  # 简化输出
        pass

    def _json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlparse(self.path)
        qs = parse_qs(url.query)
        if url.path == "/":
            body = "<h1>demo</h1><p>GET /api/valve?current=5.0&amp;samples=10,10,10</p><p>GET /api/report</p>".encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif url.path == "/api/valve":
            try:
                current = float(qs.get("current", ["0"])[0])
                samples = [float(s) for s in qs.get("samples", [""])[0].split(",") if s.strip()]
            except ValueError:
                self._json({"error": "bad param"}, 400)
                return
            self._json(valve_target(current, samples))
        elif url.path == "/api/report":
            bug = int(qs.get("bug", ["0"])[0])
            self._json({"rows": report_rows(bug)})
        else:
            self._json({"error": "not found"}, 404)


def create_server(port: int = 0):
    httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd


if __name__ == "__main__":
    p = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    httpd = ThreadingHTTPServer(("127.0.0.1", p), Handler)
    print(f"serving http://127.0.0.1:{p}")
    httpd.serve_forever()
