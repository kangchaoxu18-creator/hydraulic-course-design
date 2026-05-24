# 运行日志

## 2026-05-24 Codex

### 做了什么

- 盘点了当前课程设计文件夹。
- 识别出指导书、模板、规范、参考资料、已有成果和旧生成脚本。
- 新建 `workflow/` 工作流目录。
- 新增学生参数表 `workflow/water_station_cases.json`。
- 新增生成入口 `workflow/water_station_workflow.py`。
- 生成许康超案例的计算摘要和模板版 Word。
- 发现首次工作流 Word 生成存在 XML 段落索引错位和表格污染问题。
- 修复为使用真实 Word XML 段落索引，并加强自检规则。

### 生成文件

- `workflow/README.md`
- `workflow/water_station_cases.json`
- `workflow/water_station_workflow.py`
- `workflow/outputs/2023b01091许康超-计算摘要.json`
- `workflow/outputs/2023b01091许康超-水电站课程设计-模板版.docx`
- `workflow/outputs/2023b01091许康超-模板版自检报告.txt`

### 关键结论

- 当前模板可用，接近真实学生课程设计风格。
- 当前自动化已能支持许康超案例的计算摘要和模板版 Word 生成。
- 当前脚本还不应直接扩展到所有结构分析点和镇墩点，需逐步补规则。

### 下一步

- 建立 AI 交接目录。
- 初始化 Git 本地版本管理。
- 让同事把 Claude/Codex 夜间运行内容补入本目录。

