"""Playwright UI 冒烟（可选，需 pip install -r requirements-dev.txt && playwright install chromium）。

运行：pytest automation/test_ui_playwright.py -q
被测对象：本地 demo_app/server.py 的索引页与两个接口页；无外部站点依赖。
"""
import os
import sys

import pytest
from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from demo_app.server import create_server  # noqa: E402


@pytest.fixture(scope="module")
def base_url():
    httpd = create_server(0)
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()
    httpd.server_close()


def test_index_page_title(base_url):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(base_url + "/")
        assert "demo" in page.title().lower() or "demo" in page.inner_text("body")
        browser.close()


def test_api_valve_json_rendered(base_url):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(base_url + "/api/valve?current=5.0&samples=10,10,10")
        body = page.inner_text("body")
        assert '"status": "running"' in body
        assert '"target": 11.5' in body
        browser.close()
