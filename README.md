# 水利课程设计协作项目

这是一个用于水利工程课程设计自动化的协作工作区。原始资料、模板样例、脚本工作流、生成结果、人工修改版和 AI 交接记录分目录管理，方便使用 GitHub 在多人、多 AI 工具之间同步。

当前项目主线以 `hydropower-course-design/` 为根基：先建立参数卡和校验体系，再逐步扩展计算引擎、Word、PPT 和 CAD 输出。`03_工作流/` 中的旧脚本保留为 legacy generator，只作为过渡产出和数据迁移参考。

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
| `hydropower-course-design/` | 压力钢管课程设计 skill、schema、验证器、QA 标准 |

## 协作原则

- 原始资料不直接修改。
- 参数只改一处，优先维护 `03_工作流/water_station_cases.json`。
- 机器生成结果和人工修改结果分开。
- 每次 Claude/Codex 跑完都更新 `90_AI交接/RUN_LOG.md`。
- 发现问题写入 `90_AI交接/ISSUES.md` 或 `06_问题反馈/`。

## 当前主工作流

验证 skill 结构：

```bash
cd /Users/a123/Desktop/课程设计/水利课程设计协作项目
/Users/a123/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 hydropower-course-design/tests/skill_architecture_check.py
/Users/a123/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 hydropower-course-design/tests/skill_self_check.py
```

安装验证依赖后运行完整验证：

```bash
/Users/a123/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 -m pip install -r hydropower-course-design/requirements.txt
/Users/a123/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 hydropower-course-design/tests/validator_unit_tests.py
```

从旧案例表生成新参数卡：

```bash
/Users/a123/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 hydropower-course-design/scripts/create_parameter_cards_from_legacy_cases.py
```

旧工作流仍可用于对照：

```bash
cd /Users/a123/Desktop/课程设计/水利课程设计协作项目
/Users/a123/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 03_工作流/water_station_workflow.py --list
```
