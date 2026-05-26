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

## 2026-05-24 Codex 拉取同事新增内容

### 做了什么

- 从 GitHub 拉取远程更新 `6f81f6f`。
- 新增目录 `hydropower-course-design/`，内容是一个压力钢管课程设计专用 skill/工具包。
- 阅读了 `README.md`、`SKILL.md`、`references/architecture.md`、`references/parameter-card.md`、`references/calculation-flow.md`、`references/qa-checklist.md`、`references/word-quality.md`。
- 运行了 skill 架构检查、自检和验证器单元测试。

### 运行结果

- `tests/skill_architecture_check.py`：通过。
- `tests/skill_self_check.py`：通过。
- `tests/validator_unit_tests.py`：失败，原因是当前 Python 环境缺少 `jsonschema` 依赖。
- `scripts/validate_parameter_card.py examples/parameter_card.hutao.json`：失败，原因同样是缺少 `jsonschema`，并提示旧稿假设未确认。

### 关键发现

- 同事新增的 `hydropower-course-design/` 偏“规范化 skill 框架”，主线是：分组表/任务书 -> 参数卡 -> 参数卡校验 -> 计算结果 JSON -> Word -> QA。
- 该框架强调不能只用旧 Word 改名替换，必须从目标学生参数卡重算。
- 该框架当前没有完整计算引擎和 Word 生成器，适合作为长期规范和验证层。
- 我们已有 `03_工作流/` 偏“实际生成产物”，已经能生成许康超模板版 Word 和自检报告。

### 建议

- 短期：继续用 `03_工作流/` 生成 Word，但逐步引入 `hydropower-course-design/` 的参数卡、自检清单和残留关键词。
- 中期：把 `03_工作流/water_station_cases.json` 升级/映射到 `hydropower-course-design` 的 `parameter_card.json` 结构。
- 长期：把计算逻辑迁移到 skill 所规划的计算引擎，统一输出 `calculation_results.json`，Word、PPT、CAD 都从这个结构化结果生成。

## 2026-05-24 Codex 主线调整

### 做了什么

- 确认后续以 `hydropower-course-design/` 为项目根基，不再急于短期产出。
- 新增 `hydropower-course-design/requirements.txt`，声明校验器依赖 `jsonschema`。
- 新增 `hydropower-course-design/scripts/create_parameter_cards_from_legacy_cases.py`，用于把旧 `03_工作流/water_station_cases.json` 迁移成新参数卡。
- 更新根 `README.md`，明确 `hydropower-course-design/` 是主线，`03_工作流/` 是 legacy generator。
- 更新 `DECISIONS.md` 和 `TODO.md`，记录主线调整。

### 关键结论

- 未来稳定可靠产出的核心顺序是：参数卡 -> 校验 -> 计算结果 JSON -> Word/PPT/CAD。
- 旧 Word 和旧脚本只能作为样式、对照和迁移参考，不能作为长期 source of truth。

## 2026-05-24 Codex 建立 AI 协作协议

### 做了什么

- 确认本地 `main` 与远程 `origin/main` 同步，当前远程提交为 `d4ac0ae align workflow around hydropower skill`。
- 新增 `90_AI交接/AI_COLLABORATION_PROTOCOL.md`，作为 Codex、Claude 和其他 AI 的共同协作规则。
- 更新 `PROJECT_STATE.md` 和 `DECISIONS.md`，明确所有 AI 后续必须遵守该协议。

### 关键规则

- 每轮开始前先 `git pull --ff-only` 和 `git status --short`。
- 每轮结束前更新交接日志，必要时更新问题、TODO 和决策。
- 长期主线以 `hydropower-course-design/` 为根基。
- 不允许绕过参数卡和验证器直接做最终交付产物。

## 2026-05-26 Codex 纳入教材

### 做了什么

- 从桌面找到 `水电站  第4版.pdf`。
- 复制到 `00_原始资料/教材/水电站  第4版.pdf`。
- 检查 PDF：共 356 页，约 37MB。
- 使用 `pypdf` 抽取多页文本，结果均为空，判断该 PDF 是扫描图像版或不可直接文本提取版。

### 后续建议

- 若要系统读取公式和章节，需要做 OCR 或人工指定页码截图。
- 短期可以先把该教材作为权威资料归档，计算流程仍以指导书和当前样例为主。

## 2026-05-26 Codex 建立教材公式索引

### 做了什么

- 按协作协议先执行 `git pull --ff-only` 和 `git status --short`，确认远端已同步。
- 阅读 `AI_COLLABORATION_PROTOCOL.md`、`PROJECT_STATE.md`、`TODO.md`、`RUN_LOG.md`、`DECISIONS.md`、`ISSUES.md`。
- 阅读 `hydropower-course-design/SKILL.md`、`references/architecture.md`、`references/calculation-flow.md`、`references/parameter-card.md`。
- 对本地扫描版教材继续做 OCR 定位：
  - 压力管道相关页：PDF 145-180。
  - 水锤相关页：PDF 190-235。
- 建立 `hydropower-course-design/references/textbook-formula-index.md`，只记录教材页码、公式族、对应工作流章节和人工复核清单，不保存教材全文。
- 更新 `calculation-flow.md`，在经济管径、水击、壁厚、管身应力、外压稳定、镇墩荷载章节补入教材索引位置。
- 更新 `architecture.md` 和 `SKILL.md`，明确教材 OCR 只作为页码定位工具，正式公式进入脚本前必须用本地 PDF 页面或截图复核。
- 更新 `.gitignore`，忽略 `06_问题反馈/textbook_ocr/` 和 OCR 探测 PNG，避免提交教材 OCR 全文、页面图片或版权敏感内容。
- 更新 `TODO.md`，把“做 OCR”推进为“按公式索引逐项人工复核并开始计算模块”。
- 新增 OCR 辅助脚本 `hydropower-course-design/scripts/ocr_textbook_pages.py`，用于本地按页 OCR 扫描版教材。

### 关键发现

- 教材正文页码大致满足：PDF 页码 = 教材印刷页码 + 13。
- 已抽查对应关系：
  - PDF 152 对应印刷页 139，压力管道水力计算和经济管径。
  - PDF 164 对应印刷页 151，管壁应力。
  - PDF 196 对应印刷页 183，水锤波速和直接/间接水锤。
- 压力管道计算关键来源已定位：
  - PDF 153-154：钢材与容许应力、最小结构厚度。
  - PDF 157-159：镇墩设计、管道轴向力表、稳定原则。
  - PDF 163-168：明钢管荷载、三个计算断面、管壁和支承环附近应力。
  - PDF 170-171：第四强度理论、外压稳定、加劲环。
- 水锤计算关键来源已定位：
  - PDF 192-196：水锤现象、基本方程、波速。
  - PDF 196-198：直接/间接水锤、连锁方程、表 9-1。
  - PDF 200-205：直线关闭、第一相/极限水锤、沿线水锤分布。
- OCR 对公式符号识别噪声较大，不能直接作为公式编码依据；必须以 PDF 页面复核。

### 运行结果

- `hydropower-course-design/tests/skill_architecture_check.py`：通过。
- `hydropower-course-design/tests/skill_self_check.py`：通过。
- `hydropower-course-design/tests/validator_unit_tests.py`：通过。

### 新增或修改文件

- 新增：`hydropower-course-design/references/textbook-formula-index.md`
- 新增：`hydropower-course-design/scripts/ocr_textbook_pages.py`
- 修改：`.gitignore`
- 修改：`hydropower-course-design/SKILL.md`
- 修改：`hydropower-course-design/references/architecture.md`
- 修改：`hydropower-course-design/references/calculation-flow.md`
- 修改：`90_AI交接/TODO.md`
- 修改：`90_AI交接/RUN_LOG.md`

### 下一步

- 先按 `textbook-formula-index.md` 的待复核清单，用本地 PDF 页面逐项确认公式符号。
- 优先实现 `compute_geometry.py` 和基础水力计算模块，输出符合 `schema/calculation_results.schema.json` 的结果。
- 以许康超参数卡作为第一个回归样例，但不能继承旧 Word 的中间值。
