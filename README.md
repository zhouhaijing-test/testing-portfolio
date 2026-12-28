# 测试工程作品集 · 周海静

14 年软件测试经验（近 8 年物联网设备与平台、2 年多测试组长），近两年把 AI 用进测试日常。
这个仓库是**脱敏后的可验证样例**：能跑的脚本、能看的文档、能讲清楚的案例。

> **数据说明**：所有公司名、设备地址、寄存器值、业务数据均为虚构；仓库里的 `eval/`、`docs/reconcile.py` 等用的是自建演示样本，不含任何原公司代码、文档与数据。简历中的提效数字来自本人工作经历，不依赖本仓库数据。

## 目录

| 模块 | 内容 | 入口 |
|---|---|---|
| 1. AI 测试提效包 | 3 个工作流 Skill、评测小集与打分脚本、Prompt 模板 | [skills/](skills/) · [eval/](eval/) · [prompts/](prompts/) |
| 2. 测试工程 demo | Modbus RTU 帧工具与异常帧、虚拟从站；HTTP demo 的接口自动化；Playwright UI 用例；Jenkins / Actions 定时执行 | [tools/](tools/) · [demo_app/](demo_app/) · [automation/](automation/) |
| 3. 质量产出物样例 | 偶现缺陷单、测试报告、数据口径对账脚本 | [docs/](docs/) |
| 4. 案例复盘 | 三个一页案例：用例提效、RS485 偶现异常、报表口径对账 | [case-studies/](case-studies/) |

## 三分钟跑一遍

```bash
# 1) Modbus 帧工具与虚拟从站（纯标准库，无硬件）
python3 -m unittest discover -s tools/tests -v

# 2) 评测小集打分（读取 eval/eval_set.csv，输出两版通过率对比）
python3 eval/score.py

# 3) 报表口径对账 demo（造数据 → 算指标 → 三处口径比对 → 输出差异）
python3 docs/reconcile.py

# 4) 接口自动化冒烟（自带本地服务，不需要外部依赖）
python3 -m unittest automation.test_api -v
```

可选（需装依赖，见 `requirements-dev.txt`）：Playwright UI 用例 `automation/test_ui_playwright.py`。

## 几个数字的口径

- 用例初稿约 2 小时 → 30 分钟内（耗时降约 75%）：同一接口文档 / 需求片段，人工手写与「提示词模板 + 智能体」出初稿的耗时对比。
- 初稿约 80% 可直接或小改后用：最近十来批初稿按「可直接用 / 小改 / 重写」三档标注的占比。
- 回归用例按影响面精简约 40%：按变更影响面锁定必测模块与上下游后，相对全量回归集减少的比例；高风险路径不降频。
- 单模块补出 3–5 条人工漏测的异常场景：例如超范围写入的组合值、半帧后紧跟正常帧的时序情形。
