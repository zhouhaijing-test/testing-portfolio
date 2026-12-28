#!/usr/bin/env python3
"""评测小集打分：读取 eval_set.csv，输出两版通过率与分维度通过率。"""
import csv
import os
import sys
from collections import defaultdict

DIM_NAMES = {
    "dim_fields": "字段齐全",
    "dim_exception": "异常分支",
    "dim_judgeable": "可判定",
    "dim_boundary": "边界覆盖",
    "dim_dedup": "去重自洽",
}


def load(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    return [{k.strip(): (v or "").strip() for k, v in r.items() if k} for r in rows]


def rate(rows, ver):
    ok = sum(1 for r in rows if r[ver].strip().upper() == "PASS")
    return ok, len(rows), ok / len(rows) if rows else 0.0


def main(argv):
    path = argv[1] if len(argv) > 1 else os.path.join(os.path.dirname(__file__), "eval_set.csv")
    rows = load(path)
    if not rows:
        print("empty eval set")
        return 1

    print(f"样本数：{len(rows)}（{path}）")
    print("\n## 总体通过率\n")
    print("| 版本 | 通过 | 总数 | 通过率 |")
    print("|---|---|---|---|")
    for ver, name in (("ver_a", "旧版提示词"), ("ver_b", "新版提示词")):
        ok, n, rt = rate(rows, ver)
        print(f"| {name} | {ok} | {n} | {rt:.0%} |")

    print("\n## 分维度通过率\n")
    print("| 维度 | 旧版 | 新版 | 变化 |")
    print("|---|---|---|---|")
    by_dim = defaultdict(list)
    for r in rows:
        by_dim[r["dimension"]].append(r)
    for dim, items in sorted(by_dim.items(), key=lambda kv: DIM_NAMES.get(kv[0], kv[0])):
        a_ok, n, a = rate(items, "ver_a")
        b_ok, _, b = rate(items, "ver_b")
        mark = "↑" if b > a else ("↓" if b < a else "—")
        print(f"| {DIM_NAMES.get(dim, dim)} | {a_ok}/{n} ({a:.0%}) | {b_ok}/{n} ({b:.0%}) | {mark} |")

    still_fail = [r["case_id"] + " " + r["scenario"] for r in rows if r["ver_b"].strip().upper() != "PASS"]
    if still_fail:
        print("\n新版仍未通过（下一轮改提示词的候选）：")
        for s in still_fail:
            print(" -", s)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
