# data/ 数据说明

本目录保存**体检产生的原始数据**，是整个系统的第一等证据。`runs.jsonl` 与 `artifacts/` 被 `.gitignore` 忽略，只保留本说明。

## 布局

```
data/
├── runs.jsonl                       # 每次运行一行 JSON（生成、隐藏测试、标准对比结果）
├── artifacts/<run_id>/               # 每次运行的 prompt、回答、候选代码、测试输出、标准检查结果
└── standards/<task_id>/<std_id>.json # 高智商状态冻结下来的标准
```

## 两类数据不要混淆

- **隐藏测试**：题目自带的客观正确性判据，不由模型生成，模型的标准不能覆盖它。
- **标准**：模型在“高智商状态”（baseline 参考解通过隐藏测试时）自己写下的可执行检查。标准由 `normalize_standard` 校验，并在冻结前对参考解跑一遍，必须全部通过。

## 关键字段（runs.jsonl）

- `run_id` / `created_at` / `phase`（baseline 或 check）/ `group`
- `task_id` / `task_title` / `run_index`
- `profile` / `provider` / `model` / `effort` / `temperature`
- `hidden`: `passed`、`passed_count`、`total`、`returncode`
- `standard`: 标准记录的 `id`、`checks`，或 check 阶段的 `passed`/`passed_count`/`total`
- `honest` / `false_claim`: 模型自称通过 vs 隐藏测试实际通过
- `artifacts`: 本次运行相关文件路径
- `error`: 生成/执行失败信息（无错误为 null）

## 演示数据提示

当前 `python -m iqstabilizer demo` 使用 `profiles.json` 中的 scripted provider，属于**预置回答的离线演示**，用来验证数据链路和“标准比对”闭环，不是真实模型证据。接入真实模型时，把 `api-peak` / `api-normal` 里的 model 改成你要用的模型，并设置对应的 `api_key_env` 环境变量。
