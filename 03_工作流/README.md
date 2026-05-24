# 课程设计自动化工作流

这个目录用于把当前文件夹里的水电站课程设计材料整理成可复用流水线。目标是：指导书和模板保持原样，学生参数单独维护，生成脚本负责计算、套版和自检。

## 当前已识别资料

| 类型 | 文件 |
| --- | --- |
| 任务书/指导书 | `水电站课程设计指导书+指导书-成果封面2026-加镇墩修改稿.doc` |
| Word模板/往届样例 | `万政希.docx` |
| 已生成成果 | `许康超-水电站课程设计.docx`、`许康超-水电站课程设计-模板版.docx` |
| 规范资料 | `水电站压力钢管设计规范.pdf`、`水电站建筑物设计参考资料.pdf` |
| 计算参考 | `明钢管结构计算设计例子全.pdf`、`镇墩计算.pdf`、`第8章 压力管道例题.pptx` |
| 旧版生成脚本 | `generate_xukangchao_docx.py`、`generate_xukangchao_template_docx.py` |

## 推荐流程

1. 把每个同学的分组参数录入 `water_station_cases.json`。
2. 先运行计算自检，确认管径、水击、厚度、镇墩关键结果合理。
3. 再运行 Word 生成脚本，优先输出模板版，保留原样例里的公式对象和版式。
4. 生成后查看 `outputs/` 里的自检报告，确认姓名、学号、旧数据残留、关键参数是否通过。
5. 如老师要求 CAD/PPT，再基于计算结果生成绘图参数、图纸草图或答辩页。

## 命令

列出当前已录入案例：

```bash
/Users/a123/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 workflow/water_station_workflow.py --list
```

生成某个案例的计算摘要：

```bash
/Users/a123/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 workflow/water_station_workflow.py --case 2023b01091 --summary
```

生成模板版 Word：

```bash
/Users/a123/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 workflow/water_station_workflow.py --case 2023b01091 --template-docx
```

## 当前边界

当前脚本优先支持“无压引水式水电站压力管道设计”这类任务，且模板套版以 `万政希.docx` 的段落结构为基准。计算摘要可以较快扩展，完整 Word 套版需要逐步补齐不同结构分析点、不同镇墩设计点的专用段落和表格替换规则。

