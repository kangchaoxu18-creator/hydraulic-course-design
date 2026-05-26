# 待办清单

## 高优先级

- 按 `hydropower-course-design/references/textbook-formula-index.md` 的待复核清单，用本地 PDF 页面逐项核对经济管径、壁厚、水锤、应力、镇墩公式。
- 基于已复核公式，先实现 `compute_geometry.py` 和基础水力计算模块，输出 `calculation_results.json`。
- 安装或固定 `jsonschema` 依赖，确保 `hydropower-course-design/tests/validator_unit_tests.py` 能通过。
- 用 `hydropower-course-design/scripts/create_parameter_cards_from_legacy_cases.py` 把旧案例迁移成参数卡，并逐项人工核对未确认假设。
- 收集同事昨晚在 Claude 和 Codex 中跑出的命令、结果、修改文件和失败案例。
- 检查同事是否直接改过当前文件夹里的 Word、脚本、JSON 或模板。
- 把所有学生参数整理到统一数据表。
- 再抽查 `workflow/outputs/2023b01091许康超-水电站课程设计-模板版.docx` 的后半部分公式和镇墩计算。

## 中优先级

- 增加正文与表格数值一致性自检。
- 增加旧结构分析点和旧镇墩点残留检查。
- 把 `03_工作流/` 的有效计算逻辑迁移到 `hydropower-course-design` 规划的计算引擎。
- 创建 CAD/DXF 参数输出模块。

## 低优先级

- 整理优秀作业模板库。
- 整理 PPT 答辩模板。
- 把土力学课程设计纳入同一套自动化框架。
