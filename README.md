# 智商稳定器（IQ Stabilizer）

> 项目：针对大模型“智商时高时低”的可靠性中间件研究。
> 立项：2026-12-16

## 定位（一句话）

给任何大模型用的「状态稳定器」：隔一阵自动做一张固定考卷，和正常水平对比，低了就处理（重测、换更稳的备用、或通知人）。**不承诺让模型更聪明，只让它别忽高忽低。**

完整介绍（问题、原理与未来方向）见 [项目简介.md](项目简介.md)。

> 2026-12-17 方向澄清：用户希望它「所有大模型通用」、灵感来自鹈鹕测试，见 `01-调研/06-人话版-用户真正想要的东西.md`。随后主场景收窄到**写代码**，最终形态建议为「代码考卷规范 + 本地优先的体检网关」。

## 当前状态（2026-12-17）

- 阶段 0、0.5、1A、1B 已完成（问题定义、已有研究/产品、技术路径、代码场景、代码风格与学习路线）。
- **阶段 2：最小可试验版本已跑通**：模型在“高智商状态”（参考解通过隐藏测试）写下可执行标准并冻结；之后每次复检同时跑隐藏测试与标准，数据落盘、报告自动生成。
- 离线演示结果：baseline 隐藏测试 6/6，check 隐藏测试 6/18（33.3%，95% CI 16.3%–56.3%），标准 0/18。**这是 scripted 演示数据，不是真实模型证据**。
- 真实 API 尚未实测；下一步接入真实模型验证稳定性、成本与延迟。

## 快速开始

环境：Python 3.11+（当前机器 3.13），纯标准库，无需安装依赖。

```powershell
cd D:\deepseek\workspace\IQ-Stabilizer
python -m unittest tests.test_core -v
python -m iqstabilizer demo
```

演示产物：

- `reports/latest.md`、`reports/latest.json`
- `data/runs.jsonl`、`data/artifacts/`、`data/standards/`

常用命令：

```powershell
python -m iqstabilizer list
python -m iqstabilizer baseline --profile demo-peak --runs 1
python -m iqstabilizer check --profile demo-normal --runs 3
python -m iqstabilizer report
```

## 接入真实模型

编辑 `profiles.json` 中的 `api-peak` / `api-normal`：把 `model` 改成你要用的模型，`base_url` 改成对应 OpenAI 兼容地址；API key 放到环境变量（默认 `OPENAI_API_KEY`，或改 `api_key_env`）。然后：

```powershell
$env:OPENAI_API_KEY = "你的 key"
python -m iqstabilizer baseline --profile api-peak --runs 1
python -m iqstabilizer check --profile api-normal --runs 3
python -m iqstabilizer report
```

注意：`baseline` 阶段只在该题隐藏测试通过时才生成标准；若参考解本身不过，标准不会生成，记录里会写明原因。

## 核心原则

1. **数据为根本**：每次运行的 prompt、回答、代码、测试输出、标准比对都落盘；报告从数据聚合。
2. **模型自己定标准**：高智商状态下生成标准；标准是冻结的 JSON 数据，不是聊天里的印象。
3. **两类判据分开**：隐藏测试是客观真值；模型标准只做补充，不能覆盖隐藏测试。
4. **标准必须可执行**：v0 只用 `args/kwargs → expected` 或 `expect_error` 检查，不用 LLM 当裁判。

## 目录

- `00-项目问题.md` — 立项问题与状态
- `01-调研/` — 阶段 0 开放调研
  - `01-问题定义与场景.md` — 五层机制拆分与场景优先级
  - `02-已有研究与产品.md` — 学术脉络与产品地图
  - `03-技术路径与产品形态.md` — L0–L7 杠杆、参考架构、指标、MVP
  - `04-风险与边界.md` — 风险与承诺边界
  - `05-结论与下一步.md` — 总体判断、阶段计划、待拍板问题
  - `06-人话版-用户真正想要的东西.md` — 去术语版：体温计+恒温器、标准三件套、v0 方案
  - `07-代码场景与最终形态.md` — 主场景收窄到写代码：智商四维度、验证优先、方案缺口、最终形态
  - `08-代码风格与学习路线.md` — 代码风格作为第二把尺、AI 概念学习地图与四周路线
- `02-进度/` — 阶段总结
  - `阶段0-开放调研.md`
  - `阶段0.5-方向澄清.md`
  - `阶段1A-代码场景与最终形态.md`
  - `阶段1B-代码风格与学习需求.md`
  - `阶段2-最小可试验版本.md`
- `03-设计/` — 设计文档
  - `01-数据模型与高智商标准.md`
- `iqstabilizer/` — 最小版本源码
- `tasks/` — 六道演示题（题面、隐藏测试、三份解、标准样例）
- `tests/` — 自动化测试
- `tools/build_demo_tasks.py` — 演示题生成脚本
- `profiles.json` — 模型配置（demo-peak/demo-normal/api-peak/api-normal）
- `data/` — 运行数据（`README.md` 说明布局；运行数据被 git 忽略）
- `reports/` — 报告输出（被 git 忽略）

## 下一步

1. 接入真实模型跑一版 baseline/check，判断标准是否稳定生成、check 是否更容易暴露漂移、成本/延迟是否可接受。
2. 根据真实结果决定：继续做本地 CLI，还是增加“体检网关”层。
3. 补标准版本 diff、更多任务类型（多文件、依赖、测试夹具），避免六道题过拟合。
