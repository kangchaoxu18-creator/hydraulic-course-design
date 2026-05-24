# Skill 自检清单

以后每次修改本 skill，都按这套顺序检查，避免只补局部内容而破坏整体逻辑。

## 1. 工程内容完整度

- 经济管径章节明确公式 \(D_{eco}=KQ^{0.43}/H^{0.142}\)，并说明 \(K\)、\(Q\)、\(H\) 的口径。
- 水击章节包含 \(T_w=\sum L_i v_i/(gH_0)\)、\(\sigma=aT_s/(2L)\)、\(\rho=av_0/(2gH_0)\)。
- Allievi 公式必须给出采用位置、符号含义和“按指导书公式编号为准”的约束。
- 壁厚、温度应力、自重弯矩、Von Mises 相当应力均使用 LaTeX 公式。
- 镇墩稳定写成“设尺寸 -> 算荷载 -> 校核 -> 调整 -> 复算”的迭代流程。

## 2. 数据模型闭环

- 每个 reference 中要求记录的字段，都必须进入 `schema/parameter_card.schema.json`。
- 每个 schema 字段，都必须在 `references/parameter-card.md` 中说明来源和含义。
- 空白模板可以不通过完整校验，但字段结构必须和 schema 同步。
- 真实参数卡不允许 schema 之外的字段。
- 全局只存采用内径；分段外径必须随 `pipeline.sections[]` 记录。

## 3. 脚本与 schema 闭环

- `validate_parameter_card.py` 必须先执行 JSON Schema 校验，再执行跨字段业务校验。
- validator 默认中文输出，`--lang en` 至少要能输出可读英文文本。
- Windows 控制台默认编码下，脚本应主动把 stdout/stderr 重配为 UTF-8，避免中文乱码。
- validator 应校验未来时间、学号长度、流量倍数、钢号强度、节点桩号单调性、分段外径与厚度一致性。
- `extract_from_grouping_xlsx.py` 不得复制模板结构，必须读取 `examples/parameter_card.template.json`。
- Excel 提取应支持 `--map` 列映射。
- `validate_calculation_results.py` 必须读取并执行 `schema/calculation_results.schema.json`。

## 4. 文档体系一致性

- `SKILL.md` 只放触发边界、红线和启动流程，不堆公式细节。
- `architecture.md` 维护信息流、模块职责和演化规则。
- `calculation-flow.md` 维护章节顺序、公式、控制工况和 checkpoint。
- `word-quality.md` 维护 Word 正文写法，明确正文五步和 checkpoint 表不互相替代。
- `qa-checklist.md` 必须覆盖 calculation-flow 中的关键风险，例如温度应力省略依据。
- 旧稿数值只允许放在 `legacy-notes.md` 或 legacy example 中；残留关键词文件用占位符。

## 5. 运行检查

每次改完至少运行：

```powershell
Set-Location C:\Users\26632\.codex\skills\hydropower-course-design
$env:PYTHONDONTWRITEBYTECODE='1'
python tests\skill_self_check.py
python tests\skill_architecture_check.py
python tests\validator_unit_tests.py
python -c "from pathlib import Path; [compile(p.read_text(encoding='utf-8'), str(p), 'exec') for p in Path('scripts').glob('*.py')]"
python -c "import json; from pathlib import Path; [json.loads(p.read_text(encoding='utf-8')) for p in list(Path('examples').glob('*.json')) + list(Path('schema').glob('*.json'))]"
python scripts\validate_calculation_results.py --json examples\calculation_results.template.json
python scripts\validate_parameter_card.py --json examples\parameter_card.template.json
python scripts\validate_parameter_card.py --json examples\parameter_card.hutao.json
tests\run_all.bat
```

Windows 上如果 `python` 未配置到 PATH，可把命令中的 `python` 换成当前机器的 Python 绝对路径。

注意：`parameter_card.template.json` 和 `parameter_card.hutao.json` 是预期失败的完整校验样例，`run_all.bat` 会确认它们仍然失败。
