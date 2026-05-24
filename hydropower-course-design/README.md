# hydropower-course-design

用于中文本科《水电站》压力钢管/压力管道课程设计。当前 skill 只覆盖压力钢管课设，不覆盖水轮机选型、厂房布置、调压室、取水建筑物、普通水力学作业或真实工程审查。

## 使用顺序

1. 在项目目录建立 `parameter_card.json`，可从 `examples/parameter_card.template.json` 复制。
2. 用分组表、任务书、指导书填写参数卡；也可先用 `scripts/extract_from_grouping_xlsx.py` 从分组表提取骨架。
3. 运行 `scripts/validate_parameter_card.py parameter_card.json`。
4. 按 `references/calculation-flow.md` 逐节计算，每节完成后输出 checkpoint 表。
5. 按 `references/word-quality.md` 写说明书，并按 `references/qa-checklist.md` 做交付前 QA。

## 脚本

默认用已配置到 PATH 的 `python` 或 `python3` 运行。Windows 上如果 PATH 没配，可以改用本机绝对路径，例如 `D:\python\python.exe`。

PowerShell 示例：

```powershell
python scripts\validate_parameter_card.py parameter_card.json
python scripts\validate_parameter_card.py --json parameter_card.json
python scripts\validate_parameter_card.py --lang en parameter_card.json
python scripts\validate_calculation_results.py 姓名_calculation_results.json
python scripts\extract_from_grouping_xlsx.py 分组-给学生-2026.xlsx 学生姓名
python scripts\extract_from_grouping_xlsx.py 分组-给学生-2026.xlsx 学生姓名 --map examples\column_map.template.json
tests\run_all.bat
```

bash / macOS / Linux 示例：

```bash
python3 scripts/validate_parameter_card.py parameter_card.json
python3 scripts/validate_parameter_card.py --json parameter_card.json
python3 scripts/validate_parameter_card.py --lang en parameter_card.json
python3 scripts/validate_calculation_results.py 姓名_calculation_results.json
python3 scripts/extract_from_grouping_xlsx.py 分组-给学生-2026.xlsx 学生姓名
sh tests/run_all.sh
```

脚本要求 Python >= 3.8。`validate_parameter_card.py` 需要 `jsonschema`：

```powershell
python -m pip install jsonschema
```

## 文件命名建议

- 参数卡：`姓名_parameter_card.json`
- 计算结果：`姓名_calculation_results.json`
- Word 说明书：`姓名.docx`

## 目录说明

- `references/architecture.md`：整体信息流、模块职责和演化规则。
- `schema/parameter_card.schema.json`：参数卡字段结构。
- `schema/calculation_results.schema.json`：计算结果与 checkpoint JSON 结构。
- `examples/parameter_card.template.json`：空白模板。
- `examples/calculation_results.template.json`：计算结果与 checkpoint 空白模板。
- `examples/parameter_card.hutao.json`：胡涛旧稿迁移参考片段，标注为非新流程产物，不能直接当计算结果。
- `examples/column_map.template.json`：分组表列名到参数卡字段的映射模板。
- `references/legacy-notes.md`：旧稿迁移注意事项。
- `references/qa-checklist.md`：交付前检查表。
- `references/word-residue-keywords.md`：旧模板残留关键词配置。
- `references/self-audit-checklist.md`：修改 skill 时的自检清单。

`--map` 文件的 key 可以使用参数卡 schema 中存在、且不含数组下标的字段路径，例如 `hydraulic.unit_flow_m3s`、`materials.steel_grade`。列引用可写表头名、Excel 列字母或 1 起始列号；右侧留空或填 `null` 时会跳过该字段。数组字段如 `segments[]`、`nodes[]`、`sections[]` 通常需要人工补齐。
