# 已确定规则

## 文件规则

- 原始资料不要直接修改。
- 学生参数以 `workflow/water_station_cases.json` 为准。
- 机器生成结果放在 `workflow/outputs/`。
- 人工二次修改版不要覆盖机器生成文件，后续应单独放入人工修改目录。
- 任何 Claude/Codex 会话的重要结论必须写入 `90_AI交接/`，不能只留在聊天记录里。

## Word生成规则

- 当前模板优先使用 `万政希.docx`。
- 模板版 Word 要尽量保留原模板中的公式对象、图片和版式。
- 生成后必须跑自检报告。
- 发现段落错位、表格污染、旧参数残留时，不能继续批量生成，必须先修脚本。

## 协作规则

- 同事夜间批量跑出的结果，需要记录到 `RUN_LOG.md`。
- 失败案例记录到 `ISSUES.md`。
- 新增任务记录到 `TODO.md`。
- 任何一方直接手改 Word 或脚本，都要在 `RUN_LOG.md` 说明改了什么、为什么改。

## 2026-05-24 主线调整

- 项目主线改为以 `hydropower-course-design/` 为根基。
- 先稳定参数卡、schema、校验器、QA 清单和计算结果 JSON，再追求批量 Word/PPT/CAD 产出。
- `03_工作流/` 保留为 legacy generator，用于短期对照和迁移，不再作为长期架构源头。
- 任何新产物都应尽量从参数卡或计算结果 JSON 生成，不直接从旧 Word 继承计算值。

## 2026-05-24 AI 协作协议

- 所有 AI 必须遵守 `90_AI交接/AI_COLLABORATION_PROTOCOL.md`。
- 每轮开始前先 `git pull --ff-only` 和 `git status --short`。
- 每轮结束前更新 `RUN_LOG.md`，必要时同步更新 `ISSUES.md`、`TODO.md`、`DECISIONS.md`。
- 修改 `hydropower-course-design/` 后必须运行对应测试；未能运行或失败必须明说。
