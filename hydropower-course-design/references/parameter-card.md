# 参数卡规范

参数卡是整份压力钢管课设的唯一数据源。先建参数卡，再计算；采用内径、分段采用厚度、分段外径等值一旦确定，必须冻结进参数卡，后续 Word 数字都从这里追溯。

模板见 `examples/parameter_card.template.json`，结构约束见 `schema/parameter_card.schema.json`。

## 版本规则

每张参数卡必须有：

- `meta.version`：参数卡版本，如 `0.2.0`。
- `meta.revised_at`：最后修订时间，推荐 ISO 8601 格式，如 `2026-05-24T21:30:00+08:00`。

Word 末尾的“基础数据表”必须引用这两个值，便于发现 Word 使用了旧参数卡。

## 推荐结构

- `student`：姓名、真实学号、分组序号。
- `hydraulic`：单机流量、总管流量、经济管径、毛水头、额定水头、采用水头口径、水头损失、调保参数、水锤波速及来源。
- `site`：上游水位、尾水位、厂房地面高程、镇墩底面高程、地基承载力、基底摩擦系数。
- `pipeline`：采用内径、管段、节点桩号/高程/静水头、支撑布置、应力分析断面、计算镇墩、分段计算厚度、采用厚度和分段外径。
- `materials`：钢材、屈服强度、容许应力、焊缝系数、锈蚀余量、钢材/水/混凝土容重、温度应力参数。
- `assumptions`：所有经验取值及是否已确认。

## Source Of Truth

| 字段 | 来源 | 是否需确认 |
|---|---|---|
| `meta.version` | 参数卡维护记录 | 是 |
| `meta.revised_at` | 参数卡维护记录 | 是 |
| `student.name` | 分组表 | 是 |
| `student.student_id` | 学籍信息/用户提供 | 是，不能用分组序号替代正式学号 |
| `student.group_serial` | 分组表 | 否 |
| `hydraulic.unit_flow_m3s` | 分组表勾选列 | 是 |
| `hydraulic.total_flow_m3s` | 分组表第三列或任务书 | 是 |
| `hydraulic.economic_diameter_m` | 经济管径计算结果 | 是，选定标准管径前先记录 |
| `hydraulic.gross_head_m` | 任务书上下游水位差 | 是 |
| `hydraulic.rated_head_m` | 机组额定参数或任务书 | 是 |
| `hydraulic.design_head_basis` | 计算章节选择 | 是，取值为 `gross`、`rated` 或 `other` |
| `hydraulic.design_head_basis_note` | 水头口径说明 | 当 `design_head_basis=other` 时必须写明 |
| `hydraulic.head_loss_m` | 沿程/局部水头损失计算结果 | 需要扣损失时填写，不扣损失时填 0 并说明 |
| `hydraulic.water_flow_inertia_time_s` | 调保参数计算结果 | 是，水击章节引用 |
| `hydraulic.guide_vane_closing_time_s` | 任务书/指导书 | 是 |
| `hydraulic.water_hammer_wave_speed_ms` | 默认采用 1000 m/s；如任务书要求计算实际波速则覆盖 | 是 |
| `hydraulic.wave_speed_source` | 参数来源 | 是，取值为 `adopted` 或 `calculated` |
| `hydraulic.wave_speed_note` | 指导书、计算式或用户确认 | 采用默认值或计算值都要写 |
| `site.upstream_water_level_m` | 任务书/几何资料 | 是 |
| `site.tailwater_level_m` | 任务书/厂房资料 | 是 |
| `site.powerhouse_floor_elevation_m` | 任务书/厂房资料 | 是 |
| `site.anchor_pier_foundation_elevation_m` | 镇墩布置 | 是 |
| `site.foundation_allowable_bearing_mpa` | 指导书/地基资料 | 是 |
| `site.foundation_friction_coefficient` | 指导书/地基材料 | 是 |
| `pipeline.adopted_diameter_m` | 管径计算并选定 | 是，进入壁厚和应力计算前必须冻结 |
| `pipeline.stress_analysis_section` | 任务书/指导书 | 是 |
| `pipeline.stress_analysis_section_note` | 对所选应力断面的位置说明 | 否 |
| `pipeline.anchor_pier_no` | 任务书 | 是 |
| `pipeline.supports.anchor_pier_spacing_m` | 镇墩布置 | 是 |
| `pipeline.supports.saddle_support_spacing_m` | 支墩布置 | 是，自重弯矩使用 |
| `pipeline.supports.expansion_joint_positions[]` | 伸缩节布置 | 是，镇墩荷载使用 |
| `pipeline.segments[].name` | 任务书 | 是 |
| `pipeline.segments[].length_m` | 任务书/几何计算 | 是 |
| `pipeline.segments[].angle_deg` | 任务书/几何计算 | 是 |
| `pipeline.nodes[].name` | 管线节点 | 是 |
| `pipeline.nodes[].chainage_m` | 管线几何计算 | 是 |
| `pipeline.nodes[].elevation_m` | 管线几何计算 | 是 |
| `pipeline.nodes[].static_head_m` | 水位与节点高程计算 | 是 |
| `pipeline.sections[].name` | 壁厚计算分段 | 是 |
| `pipeline.sections[].thickness_calc_mm` | 壁厚计算结果 | 是 |
| `pipeline.sections[].thickness_adopted_mm` | 结构采用厚度 | 是，后续自重、应力、外压、镇墩均引用 |
| `pipeline.sections[].adopted_outer_diameter_m` | 采用内径 + 本分段采用结构厚度 | 是 |
| `materials.steel_grade` | 分组表 | 是 |
| `materials.yield_strength_mpa` | 规范/指导书 | 是 |
| `materials.allowable_stress_mpa` | 指导书折减规则 | 是 |
| `materials.weld_efficiency` | 焊缝质量等级/指导书 | 是 |
| `materials.corrosion_allowance_mm` | 指导书/规范/课程要求 | 是 |
| `materials.steel_unit_weight_kn_m3` | 指导书/常用取值 | 是 |
| `materials.water_unit_weight_kn_m3` | 指导书/常用取值 | 是 |
| `materials.concrete_unit_weight_kn_m3` | 指导书/常用取值 | 是 |
| `materials.elastic_modulus_mpa` | 钢材常用取值 | 是 |
| `materials.linear_expansion_per_c` | 钢材常用取值 | 是 |
| `materials.temperature_rise_c` | 露天明管温升工况 | 是 |
| `materials.temperature_drop_c` | 空管检修/降温工况 | 是 |
| `assumptions[].name` | 人工记录 | 是 |
| `assumptions[].value` | 人工记录 | 是 |
| `assumptions[].unit` | 人工记录 | 是 |
| `assumptions[].source` | 指导书/任务书/用户确认 | 是 |
| `assumptions[].confirmed` | 用户或资料确认 | 是 |

## 字段定义

- `hydraulic.gross_head_m`：毛水头，通常为上游设计水位与下游水位差。水击、工作水头、壁厚常从静水头和水击增量出发。
- `hydraulic.rated_head_m`：额定水头，常用于机组或经济管径相关公式。不能和毛水头混用。
- `hydraulic.economic_diameter_m`：经济管径计算值，记录公式计算结果；`pipeline.adopted_diameter_m` 是选用标准管径后的采用值。
- `hydraulic.design_head_basis`：说明本轮计算中“设计水头”按毛水头、额定水头还是其他指定水头解释。正文中不要只写“设计水头”而不说明口径。
- `hydraulic.design_head_basis_note`：当任务书给某个特定计算水头，或不同章节使用不同水头口径时，用这一项说明。
- `hydraulic.head_loss_m`：管路沿程和局部水头损失，可用于净水头或工作水头说明。若课程简化不扣损失，填 0 并记录依据。
- `hydraulic.water_flow_inertia_time_s`：水流惯性时间常数，常写作 `T_w`，用于调节保证和水击判断。
- `hydraulic.water_hammer_wave_speed_ms`：默认采用 1000 m/s；若任务书要求按管材、管径、壁厚计算实际波速，则用计算值覆盖。
- `hydraulic.wave_speed_source`：`adopted` 表示采用默认或指导书给定值，`calculated` 表示按公式计算。
- `pipeline.adopted_diameter_m`：采用钢管内径。管径选定后，流速、壁厚、自重、水重、镇墩荷载均引用它。
- `pipeline.supports.saddle_support_spacing_m`：支墩间距，自重弯矩 \(M=qL^2/8\) 中的 \(L\) 取该值或对应局部跨距。
- `pipeline.supports.anchor_pier_spacing_m`：镇墩间距，用于镇墩控制段长度和荷载分配。
- `pipeline.supports.expansion_joint_positions[]`：伸缩节桩号或沿管线累计距离，用于判断伸缩节不平衡力和盘根摩擦力作用位置。
- `pipeline.nodes[].elevation_m`：节点高程；静水头必须由节点高程和水位关系计算或明确给出。
- `pipeline.stress_analysis_section`：管身应力分析所选断面或管段，例如“2#镇墩上游侧 D/E 段控制断面”。它不等同于计算镇墩编号。
- `pipeline.anchor_pier_no`：本次镇墩计算对象，例如 `2`。不要再另设含义不清的 analysis point 字段。
- `pipeline.sections[].thickness_adopted_mm`：本分段采用结构厚度。
- `pipeline.sections[].adopted_outer_diameter_m`：本分段采用外径。由于不同分段采用厚度可能不同，外径必须随分段记录，不能只设一个全局外径。

旧稿示例值只放在 `references/legacy-notes.md`，不要写进新参数卡正文。

## 命名与几何约定

- `nodes` 是几何节点，固定为 O、A、B、C、D、E。
- `segments` 是两节点之间的管线分段，固定为 OA、AB、BC、CD、DE。
- `sections` 是壁厚/应力计算分段，可按控制断面命名，如 B、C、D/E。通常“B 段”指以 B 节点附近或 AB/BC 交界控制的壁厚分段，不能和几何节点 B 混写。Word 中第一次出现时要说明“B 段对应的几何范围”。
- `segments[].angle_deg` 为该管段相对水平面的倾角，向下游上坡为正、下坡为负；若课程任务书采用相反符号，必须在 `assumptions` 中记录。
- `nodes[].chainage_m` 为从管线起点 O 沿管轴累计的桩号，不是单段长度。节点桩号应按 O、A、B、C、D、E 单调递增。

## 校验规则

- 单机流量和总管流量必须同时存在，不允许混成一个“流量”。
- 总管流量必须大于等于单机流量，且总管流量 / 单机流量应为整数倍。
- 经济管径、毛水头、额定水头、导叶关闭时间、水锤波速、调保参数、采用内径、分段外径、管段长度均必须为正数。
- 管段顺序必须为 OA、AB、BC、CD、DE；倾角建议限制在 -90° 到 90°。
- O、A、B、C、D、E 的桩号、高程、静水头必须齐全。
- O、A、B、C、D、E 的桩号必须单调递增。
- 每个分段外径应大于采用内径，且应与“采用内径 + 2 倍采用厚度”一致；采用结构厚度不得小于计算厚度。
- 焊缝系数和锈蚀余量必须是参数卡字段，不能只在 Word 公式里硬写。
- Q345 的屈服强度应为 345 MPa；容许应力不应超过 0.6 倍屈服强度，Q345 约为 207 MPa。
- 学号若为 4 位以内纯数字，视为分组序号占位，最终提交前必须确认。
- 每个经验假设都要有来源或用户确认。
