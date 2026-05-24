# AI 协作协议

本协议给所有参与本仓库的 AI 使用，包括 Codex、Claude，以及后续可能加入的其他工具。目标是高效、精准、可追溯地协作，避免不同 AI 各自建立一套口径。

## 总原则

- `hydropower-course-design/` 是长期主线。
- `03_工作流/` 是 legacy generator，只用于对照、迁移和短期实验，不再作为长期 source of truth。
- 参数卡是课程设计输入的唯一可信源。
- 计算结果 JSON 是 Word、PPT、CAD 等成果的唯一可信中间层。
- 旧 Word 只能作为格式、章节完整度和写作风格参考，不能直接继承计算值或结论。

## 每轮开始前

每个 AI 开始工作前必须先做：

```bash
git pull --ff-only
git status --short
```

然后阅读：

- `90_AI交接/PROJECT_STATE.md`
- `90_AI交接/DECISIONS.md`
- `90_AI交接/TODO.md`
- `90_AI交接/ISSUES.md`
- 最近的 `90_AI交接/RUN_LOG.md`

如果任务涉及压力钢管课程设计，还要优先阅读：

- `hydropower-course-design/SKILL.md`
- `hydropower-course-design/references/architecture.md`
- 相关任务所需的 reference 文件。

## 工作优先级

优先级从高到低：

1. 保证参数卡和 schema 稳定。
2. 保证验证器和测试通过。
3. 保证计算结果 JSON 结构稳定。
4. 再考虑 Word、PPT、CAD 等具体产出。
5. 最后才考虑美化、批量化和便利脚本。

不要为了短期产出绕过参数卡和验证器。

## 修改规则

- 修改 schema 时，必须同步修改 examples、references、validator 和 tests。
- 修改参数字段时，必须更新 `references/parameter-card.md`。
- 修改计算流程时，必须更新 `references/calculation-flow.md`。
- 修改 Word 质量标准时，必须更新 `references/word-quality.md` 或 `qa-checklist.md`。
- 新增脚本必须写清楚输入、输出、是否会覆盖文件。
- 不要把临时试验结果混入主线目录；实验文件应放入 `06_问题反馈/` 或单独标记为 draft。

## 交接规则

每轮结束前必须更新 `90_AI交接/RUN_LOG.md`，至少包含：

- 做了什么。
- 读了哪些关键文件。
- 执行了哪些关键命令。
- 新增或修改了哪些文件。
- 运行了哪些测试，结果如何。
- 发现了哪些问题。
- 下一位 AI 应该先看什么。

如果发现问题，必须同步更新 `90_AI交接/ISSUES.md`。

如果改变了项目方向或协作约定，必须同步更新 `90_AI交接/DECISIONS.md`。

如果新增后续任务，必须同步更新 `90_AI交接/TODO.md`。

## Git 规则

- 开始前先 pull，结束后如有有效变更则 commit + push。
- commit message 要说明意图，不要只写 `update`。
- 不要强推。
- 不要删除他人文件，除非用户明确要求，或已经在交接日志中说明并确认。
- 大文件、生成文件、人工修改版要谨慎提交；提交前确认它们对协作有长期价值。

推荐结束流程：

```bash
git status --short
git add <changed files>
git commit -m "clear intent message"
git push
```

## 测试规则

修改 `hydropower-course-design/` 后，至少运行：

```bash
/Users/a123/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 hydropower-course-design/tests/skill_architecture_check.py
/Users/a123/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 hydropower-course-design/tests/skill_self_check.py
/Users/a123/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 hydropower-course-design/tests/validator_unit_tests.py
```

如测试失败，不能假装完成。必须在最终说明和 `RUN_LOG.md` 中写清失败原因。

## 红线

- 不允许只替换姓名、学号、流量就宣称完成课程设计。
- 不允许从参考学生 Word 继承中间值、厚度、应力、安全系数或“满足要求”结论。
- 不允许把分组序号当正式学号。
- 不允许混淆单机流量和总管流量。
- 不允许在没有参数卡或计算结果支撑时生成最终交付版 Word。
- 不允许让 Word、PPT、CAD 各自维护一套独立数据。

## 推荐长期路线

1. 参数卡稳定。
2. 校验器稳定。
3. 计算结果 JSON 稳定。
4. 几何、水击、壁厚、应力、镇墩计算模块化。
5. Word 生成读取计算结果 JSON。
6. PPT 和 CAD 读取同一套计算结果 JSON。
7. 批量生成和批量 QA。

