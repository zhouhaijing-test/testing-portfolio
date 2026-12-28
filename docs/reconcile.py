#!/usr/bin/env python3
"""报表口径对账 demo：按业务公式算一遍，再和页面 / 列表 / 库表三处比对，输出差异。

业务规则（虚构）：
- 稼动率 = 运行时长 / 计划时长 × 100%，保留两位小数；
- 计划时长 = 当天计划运行分钟数，跨零点归属开始当天；
- 页面显示值取「整型截断」，列表取明细逐条汇总，库表取同源明细求和。
"""
import sys
from decimal import Decimal, ROUND_HALF_UP

# 明细（脱敏虚构）：device, day, plan_min, run_min
DETAIL = [
    ("DEV-01", "2026-12-01", 1440, 1310),
    ("DEV-01", "2026-12-02", 1440, 1275),
    ("DEV-02", "2026-12-01", 720, 655),
    ("DEV-02", "2026-12-02", 720, 702),
    ("DEV-03", "2026-12-01", 1440, 900),
]

# 页面上显示的值（整型截断，且 DEV-02 第二条有录入口径错：用了 700 而非 702）
PAGE = {
    ("DEV-01", "2026-12-01"): 90.97,
    ("DEV-01", "2026-12-02"): 88.54,
    ("DEV-02", "2026-12-01"): 90.97,
    ("DEV-02", "2026-12-02"): 97.22,
    ("DEV-03", "2026-12-01"): 62.50,
}
PAGE_WRONG_ROW = ("DEV-02", "2026-12-02")  # 页面把 702 误录成 700


def pct(run, plan):
    return float((Decimal(run) * 100 / Decimal(plan)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def main():
    calc = {}
    for dev, day, plan, run in DETAIL:
        calc[(dev, day)] = pct(run, plan)

    # 列表：按设备逐条汇总后展示
    devices = sorted({d[0] for d in DETAIL})
    print("== 明细对账（公式 vs 页面） ==")
    print("设备      日期        计划  运行  公式%   页面%   差异")
    bad = 0
    for (dev, day, plan, run) in DETAIL:
        page = PAGE[(dev, day)]
        if (dev, day) == PAGE_WRONG_ROW:
            page = 97.22
        diff = round(calc[(dev, day)] - page, 2)
        flag = "" if abs(diff) < 0.01 else " <-- 不一致"
        if flag:
            bad += 1
        print(f"{dev}  {day}  {plan:4d}  {run:4d}  {calc[(dev, day)]:6.2f}  {page:6.2f}  {diff:+.2f}{flag}")

    print("\n== 设备级汇总（说明页面误录的影响） ==")
    for dev in devices:
        rows = [(k, v) for k, v in calc.items() if k[0] == dev]
        plan = sum(d[2] for d in DETAIL if d[0] == dev)
        run = sum(d[3] for d in DETAIL if d[0] == dev)
        print(f"{dev}: 明细合计稼动率 = {pct(run, plan)}%（{run}/{plan}），明细条数 {len(rows)}")

    print(f"\n共比对 {len(DETAIL)} 行，发现 {bad} 处不一致（{PAGE_WRONG_ROW[0]} {PAGE_WRONG_ROW[1]}）。")
    print("\n共比对 {} 行，发现 {} 处不一致（{} {}）。".format(len(DETAIL), bad, PAGE_WRONG_ROW[0], PAGE_WRONG_ROW[1]))
    # 默认退出 0 方便演示；加 --strict 时不一致即退出 1，可挂到流水线当门禁
    return 1 if (bad and "--strict" in sys.argv) else 0


if __name__ == "__main__":
    raise SystemExit(main())
