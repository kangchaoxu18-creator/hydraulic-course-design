# 项目状态

## 项目目标

把水利工程专业课程设计做成可复用自动化流程。当前优先方向是《水电站》无压引水式水电站压力管道课程设计，目标成果包括 Word 计算书、计算摘要、自检报告，后续扩展到 CAD 和 PPT。

## 当前资料

| 类型 | 文件 |
| --- | --- |
| 指导书 | `水电站课程设计指导书+指导书-成果封面2026-加镇墩修改稿.doc` |
| Word模板/往届样例 | `万政希.docx` |
| 已有生成成果 | `许康超-水电站课程设计.docx`、`许康超-水电站课程设计-模板版.docx` |
| 规范资料 | `水电站压力钢管设计规范.pdf`、`水电站建筑物设计参考资料.pdf` |
| 计算参考 | `明钢管结构计算设计例子全.pdf`、`镇墩计算.pdf`、`第8章 压力管道例题.pptx` |

## 当前工作流

已建立 `workflow/` 目录：

- `workflow/README.md`：工作流说明和命令。
- `workflow/water_station_cases.json`：学生参数表。
- `workflow/water_station_workflow.py`：计算摘要和模板版 Word 生成入口。
- `workflow/outputs/`：生成结果、自检报告和计算摘要。

## 当前可运行命令

列出案例：

```bash
/Users/a123/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 workflow/water_station_workflow.py --list
```

生成计算摘要：

```bash
/Users/a123/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 workflow/water_station_workflow.py --case 2023b01091 --summary
```

生成模板版 Word：

```bash
/Users/a123/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 workflow/water_station_workflow.py --case 2023b01091 --template-docx
```

## 当前状态

- 许康超案例已跑通。
- 已生成模板版 Word，保留原模板媒体对象和 OLE 公式对象。
- 已加强自检，能检查姓名、学号、单机流量、结构分析点、镇墩设计点、成绩表表头污染、模板学生残留和典型旧参数残留。
- 后续长期主线已调整为 `hydropower-course-design/`：先稳定参数卡、schema、校验器、计算结果 JSON，再扩展 Word/PPT/CAD。
- AI 协作规则见 `90_AI交接/AI_COLLABORATION_PROTOCOL.md`。
