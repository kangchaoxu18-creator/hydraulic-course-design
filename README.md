# 水利课程设计协作项目

这是一个用于水利工程课程设计自动化的协作工作区。原始资料、模板样例、脚本工作流、生成结果、人工修改版和 AI 交接记录分目录管理，方便使用 GitHub 在多人、多 AI 工具之间同步。

## 目录

| 目录 | 用途 |
| --- | --- |
| `00_原始资料/` | 指导书、规范、课件、参考 PDF 等，只读保存 |
| `01_模板与样例/` | 往届 Word、学校模板、当前样例成果 |
| `02_分组数据/` | Excel、JSON、CSV 等分组参数 |
| `03_工作流/` | 自动生成脚本、参数表、流程说明 |
| `04_生成结果/` | 机器生成的 Word、计算摘要、自检报告 |
| `05_人工修改版/` | 人工润色后的版本，避免被脚本覆盖 |
| `06_问题反馈/` | 失败案例、截图、老师反馈、同事反馈 |
| `90_AI交接/` | Claude/Codex 之间同步项目上下文 |

## 协作原则

- 原始资料不直接修改。
- 参数只改一处，优先维护 `03_工作流/water_station_cases.json`。
- 机器生成结果和人工修改结果分开。
- 每次 Claude/Codex 跑完都更新 `90_AI交接/RUN_LOG.md`。
- 发现问题写入 `90_AI交接/ISSUES.md` 或 `06_问题反馈/`。

## 当前主工作流

```bash
cd /Users/a123/Desktop/课程设计/水利课程设计协作项目
/Users/a123/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 03_工作流/water_station_workflow.py --list
```

