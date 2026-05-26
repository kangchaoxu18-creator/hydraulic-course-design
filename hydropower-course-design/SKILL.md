---
name: hydropower-course-design
description: Use when the user asks for a Chinese undergraduate course design specifically about pressure penstock / pressure steel pipe / 压力钢管 / 压力管道 / 明管, including 水锤, 管壁厚度, 管身应力, 支承环, 镇墩, stability checks, or Word write-up. Scope is pressure penstock only; do not use for turbine selection, powerhouse layout, surge tank, intake design, general hydraulics homework, fluid mechanics exercises, or professional penstock engineering.
---

# Hydropower Pressure Penstock Course Design

## Scope

This skill only covers undergraduate pressure penstock / pressure steel pipe course design: hydraulic head, water hammer, wall thickness, pipe stress, external pressure stability, support ring, anchor pier loads, anchor pier stability, and the Chinese Word calculation explanation.

It does not cover turbine selection, powerhouse layout, surge tank design, intake design, general hydraulics homework, fluid mechanics exercises, CAD by default, or real engineering design review.

## Core Rule

Do not treat any previous student's work as a template to copy and replace. Use prior work only as a quality reference for completeness, formatting, and writing style. All calculations must be rebuilt from the target student's parameter card.

CAD is out of scope by default in the current workflow. Only handle CAD/DXF if the user explicitly asks for it.

## Clarification Protocol

If the user only says something vague like "帮我做胡涛的课设" or "做水电站课设", ask the minimum necessary questions before calculating:

1. 任务书、指导书、分组表在哪里？
2. 是否有参考 Word（只作质量参照，不继承计算结果）？
3. 是从零生成，还是检查/修订现有 Word？
4. 本次要做到哪一节：全套、只管径/壁厚、只应力、只镇墩，还是只做一致性检查？

If the user has already provided the target files and requested direct execution, build or validate the parameter card first, then continue.

## Required Workflow

1. Build a parameter card from the grouping sheet and task book.
2. Validate the parameter card before calculating.
3. Recalculate every value affected by flow, diameter, steel, head, thickness, support spacing, or anchor pier geometry.
4. Stop at checkpoints: after each major section, show the intermediate-value table and wait for confirmation before continuing. If the user explicitly asks for a single-pass draft, mark unconfirmed values clearly.
5. Write the Word explanation in the standard calculation order.
6. Validate the final document against the parameter card and computed intermediate results.

## Red Lines

- Never submit a result created only by replacing name, ID, flow, or steel grade.
- Never inherit intermediate values, tables, or "meets requirement" conclusions from a reference student's work.
- Never collapse total-pipe and unit/branch-pipe flow into one ambiguous value.
- Never use the legacy single "design head" field; distinguish gross head and rated head.
- Never allow a short serial number such as `12` to pass as a real student ID unless the user explicitly says it is only a placeholder.
- Never claim CAD geometry is correct if only text/title-block changes were made.
- Never hard-code assumed values such as water-hammer wave speed, weld efficiency, corrosion allowance, or adopted wall thickness without recording basis and confirmation status in the parameter card.

## When Starting

Read these references as needed:

- `references/architecture.md` for the information flow, module boundaries, and evolution rules.
- `references/parameter-card.md` for required input fields and validation rules.
- `references/calculation-flow.md` for the calculation order, control conditions, and checkpoint tables.
- `references/textbook-formula-index.md` for textbook page locations and formula-family source tracing.
- `references/word-quality.md` for section-level Word writing standards.
- `references/qa-checklist.md` for delivery checks.
- `references/word-residue-keywords.md` for configurable old-template residue searches.
- `references/legacy-notes.md` when migrating old Hu Tao / reference-student material.
- `references/self-audit-checklist.md` when editing this skill itself.

Use `examples/parameter_card.template.json` as the starting structure. Use `scripts/validate_parameter_card.py` as the first deterministic guardrail whenever a parameter card exists.

## Output Standard

These are document-level deliverables. For the required structure inside each calculation section, see `references/word-quality.md`.

The final course design should contain:

- A clear parameter card or equivalent basic data table, with version and revised time.
- Formula source or basis notes for each calculation family.
- Complete calculation path: known values, formula, substitution, result, judgment.
- Consistent tables for hydraulic heads, wall thickness, stress checks, anchor-pier loads, load-case combinations, and stability checks.
- A final validation note listing what was checked and any unresolved placeholders.

## Done Means

Detailed delivery checks are in `references/qa-checklist.md`.

- Parameter card required fields are complete or explicitly marked as unresolved.
- Every completed calculation section has a checkpoint table.
- Current values support every "meets requirement" conclusion.
- Word contains no old name, old ID, old flow, old steel grade, old diameter, old head, old thickness, or unsupported old intermediate values.
- Working-head, wall-thickness, stress, load, load-case, and stability tables are internally consistent.
