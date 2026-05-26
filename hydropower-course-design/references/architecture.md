# Skill 架构说明

## 信息流

本 skill 的信息流固定为：

```text
分组表/任务书/指导书
  -> 参数卡草稿
  -> 参数卡校验
  -> 计算结果 JSON（含分章节 checkpoint）
  -> Word 说明书
  -> 交付前 QA
```

不能反向从旧 Word 继承计算值。旧 Word 只允许用于检查章节完整度、表格样式和文字组织。

## 职责边界

| 模块 | 职责 | 不负责 |
|---|---|---|
| `SKILL.md` | 触发边界、红线、启动流程 | 具体字段细则、公式细节 |
| `schema/parameter_card.schema.json` | 参数卡结构、字段类型、枚举、是否允许额外字段 | 复杂工程判断 |
| `schema/calculation_results.schema.json` | 计算结果和 checkpoint 表结构 | 代替具体计算公式 |
| `examples/parameter_card.template.json` | 空白参数卡骨架 | 作为可直接提交的有效参数卡 |
| `references/parameter-card.md` | 字段语义、来源、校验口径 | 章节计算顺序 |
| `references/calculation-flow.md` | 章节顺序、控制工况、checkpoint 表 | 旧稿迁移示例 |
| `references/textbook-formula-index.md` | 教材页码、公式族索引、人工复核清单 | 保存教材全文或替代规范/指导书 |
| `references/word-quality.md` | Word 每节写法和表格一致性 | 参数卡字段全集 |
| `references/legacy-notes.md` | 旧稿迁移和旧值隔离 | 新流程的通用计算规则 |
| `references/self-audit-checklist.md` | 修改 skill 时的逐项自检方法 | 具体课程计算 |
| `scripts/validate_parameter_card.py` | 执行 JSON Schema 校验、跨字段一致性检查 | 自动完成计算 |
| `scripts/validate_calculation_results.py` | 执行计算结果 JSON Schema 校验 | 判断计算数值是否正确 |
| `scripts/extract_from_grouping_xlsx.py` | 从分组表生成参数卡骨架 | 自动识别所有课程参数 |
| `tests/skill_self_check.py` | 检查 schema 字段和文档字段是否漂移 | 判断计算公式是否正确 |

## 核心不变量

- 参数卡是唯一数据源；Word 和计算表只能引用参数卡或当前计算结果。
- `schema` 是结构合同，`validate_parameter_card.py` 是工程一致性守门。
- `validate_parameter_card.py` 必须先读取并执行 `schema/parameter_card.schema.json`，再做业务规则校验。
- 空白模板允许包含 `null` 和空字符串，所以它不应该通过完整参数卡校验。
- 真实参数卡不允许未登记的额外字段。旧字段应由校验脚本报错或警告。
- 全局只记录采用内径；外径必须随壁厚分段记录，因为不同分段采用厚度可能不同。
- 旧稿示例值只能出现在 `legacy-notes.md`、`word-residue-keywords.md` 或带有 legacy 标记的 example 中。
- 暂未实现完整计算引擎时，checkpoint 结果也应按 `schema/calculation_results.schema.json` 输出，避免 Word 引用字段漂移。
- 教材 OCR 只作为页码定位工具，计算公式进入脚本前必须由本地 PDF 页面或截图复核；不得把 OCR 全文当作权威公式源。

## 演化规则

新增字段时必须同步修改：

1. `schema/parameter_card.schema.json`
2. `examples/parameter_card.template.json`
3. `references/parameter-card.md`
4. `scripts/validate_parameter_card.py`
5. 必要时修改 `scripts/extract_from_grouping_xlsx.py`
6. 运行 `tests/skill_self_check.py`
7. 运行 `tests/skill_architecture_check.py`
8. 运行 `tests/validator_unit_tests.py`

如果字段只服务某一章计算，优先放到对应的分组或分段对象中，避免把派生量堆到顶层。

## 计算引擎路线（未实现路线图）

长期目标是把计算从 LLM 即兴推导迁移到脚本：

- `compute_geometry.py`：几何、节点桩号、静水头。
- `compute_water_hammer.py`：水击和调保参数。
- `compute_thickness.py`：壁厚。
- `compute_stress.py`：管身应力和支承环。
- `compute_anchor_pier.py`：镇墩荷载、工况组合和稳定迭代。

这些脚本统一输入参数卡 JSON，输出符合 `schema/calculation_results.schema.json` 的结构化结果。
