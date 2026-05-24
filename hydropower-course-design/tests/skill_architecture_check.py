"""Check architecture-level requirements for this skill.

Usage:
    python tests/skill_architecture_check.py

Exit codes:
    0 ok
    1 missing architecture requirements
    2 usage errors

Requires:
    Python >= 3.8, standard library only.
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List


def root() -> Path:
    return Path(__file__).resolve().parents[1]


def read(rel_path: str) -> str:
    return (root() / rel_path).read_text(encoding="utf-8")


def add_missing(missing: List[Dict[str, str]], name: str, detail: str) -> None:
    missing.append({"name": name, "detail": detail})


def contains(text: str, *needles: str) -> bool:
    return all(needle in text for needle in needles)


def main(argv: List[str]) -> int:
    parser = argparse.ArgumentParser(description="Check hydropower skill architecture requirements.")
    parser.add_argument("--json", action="store_true", dest="json_output")
    args = parser.parse_args(argv)

    missing: List[Dict[str, str]] = []
    calculation = read("references/calculation-flow.md")
    parameter = read("references/parameter-card.md")
    architecture = read("references/architecture.md")
    word_quality = read("references/word-quality.md")
    qa = read("references/qa-checklist.md")
    residue = read("references/word-residue-keywords.md")
    readme = read("README.md")
    column_map = read("examples/column_map.template.json")
    results_template = read("examples/calculation_results.template.json")
    run_all_bat = read("tests/run_all.bat")
    validator = read("scripts/validate_parameter_card.py")
    results_validator = read("scripts/validate_calculation_results.py")
    extractor = read("scripts/extract_from_grouping_xlsx.py")
    schema = json.loads(read("schema/parameter_card.schema.json"))
    results_schema = json.loads(read("schema/calculation_results.schema.json"))
    core_docs = {
        "SKILL.md": read("SKILL.md"),
        "README.md": read("README.md"),
        "references/parameter-card.md": parameter,
        "references/calculation-flow.md": calculation,
        "references/word-quality.md": word_quality,
        "references/qa-checklist.md": qa,
        "references/architecture.md": architecture,
    }

    checks = [
        ("economic diameter formula", calculation, "D_{eco}=K", "Q^{0.43}", "H^{0.142}"),
        ("water inertia time", calculation, "T_w=", "\\sum L_i v_i"),
        ("water hammer constants", calculation, "\\sigma=", "\\rho="),
        ("allievi placeholder", calculation, "\\xi_n=", "Allievi"),
        ("wall thickness latex", calculation, "t=\\frac{pD}{2[\\sigma]\\phi}+\\Delta"),
        ("temperature latex", calculation, "\\sigma_T=E\\alpha\\Delta T"),
        ("bending latex", calculation, "M=\\frac{qL^2}{8}"),
        ("von mises", calculation, "\\sigma_{eq}=", "Von Mises"),
        ("anchor iteration", calculation, "设尺寸 -> 算重量和荷载 -> 校核 -> 调整尺寸 -> 复算"),
        ("naming convention", parameter, "nodes", "segments", "sections", "angle_deg", "chainage_m"),
        ("schema execution", architecture, "必须先读取并执行 `schema/parameter_card.schema.json`"),
        ("calculation result schema", architecture, "schema/calculation_results.schema.json"),
        ("word checkpoint distinction", word_quality, "不能用 checkpoint 表替代"),
        ("temperature omission QA", qa, "如温度应力被省略"),
        ("residue placeholders", residue, "[旧最大总水头]", "[旧厚度组合"),
        ("jsonschema dependency", readme, "jsonschema", "pip install jsonschema"),
        ("column map documented", readme, "--map", "column_map.template.json"),
        ("validator imports jsonschema", validator, "from jsonschema import Draft202012Validator"),
        ("validator schema first", validator, "validate_json_schema(data, issues)", "issues.extend(validate(data))"),
        ("validator language option", validator, "--lang", "translate_message"),
        ("validator missing dependency", validator, "缺少依赖 jsonschema"),
        ("validator utf8 stdout", validator, "sys.stdout.reconfigure(encoding=\"utf-8\")"),
        ("calculation results validator", results_validator, "calculation_results.schema.json", "Draft202012Validator"),
        ("calculation results template documented", readme, "examples/calculation_results.template.json"),
        ("calculation results run-all", run_all_bat, "validate_calculation_results.py", "calculation_results.template.json"),
        ("calculation results checkpoints", results_template, "basic_data", "water_hammer", "anchor_loads", "stability"),
        ("extractor uses template", extractor, "load_template()", "parameter_card.template.json"),
        ("extractor column map", extractor, "apply_column_map", "column_ref_to_index"),
        ("extractor validates map path", extractor, "collect_mappable_schema_paths", "unsupported mapping path"),
        ("extractor skips blank map entries", extractor, "column_ref is None", "continue"),
        ("extractor exact match first", extractor, "exact_matches or fuzzy_matches"),
        ("column map blank values documented", readme, "右侧留空", "数组字段"),
        ("column map covers site", column_map, "site.tailwater_level_m", "site.foundation_friction_coefficient"),
        ("column map covers support/materials", column_map, "pipeline.supports.saddle_support_spacing_m", "materials.weld_efficiency"),
    ]

    for name, text, *needles in checks:
        if not contains(text, *needles):
            add_missing(missing, name, "missing: " + ", ".join(needles))

    hydraulic = schema["properties"]["hydraulic"]["properties"]
    for field in [
        "economic_diameter_m",
        "head_loss_m",
        "water_flow_inertia_time_s",
        "design_head_basis_note",
    ]:
        if field not in hydraulic:
            add_missing(missing, "schema hydraulic field", field)
    design_enum = hydraulic.get("design_head_basis", {}).get("enum", [])
    if "other" not in design_enum:
        add_missing(missing, "schema design_head_basis", "enum must include other")
    if "supports" not in schema["properties"]["pipeline"]["properties"]:
        add_missing(missing, "schema supports", "pipeline.supports missing")
    if "adopted_outer_diameter_m" in schema["properties"]["pipeline"]["properties"]:
        add_missing(missing, "schema global outer diameter", "pipeline.adopted_outer_diameter_m should not exist")
    if schema.get("$id", "").startswith("https://local.codex.skills"):
        add_missing(missing, "parameter schema id", "$id should not be a fake https URL")
    if results_schema.get("$id", "").startswith("https://local.codex.skills"):
        add_missing(missing, "results schema id", "$id should not be a fake https URL")
    checkpoint_extra = results_schema["properties"]["checkpoints"].get("additionalProperties")
    if not isinstance(checkpoint_extra, dict) or "$ref" not in checkpoint_extra:
        add_missing(missing, "calculation results extensions", "checkpoints should allow additional checkpoint objects")

    forbidden_core_patterns = [
        ("legacy value 135.02", "135.02"),
        ("ascii wall formula", "t = pD"),
        ("ascii temperature formula", "sigma_T ="),
        ("ascii bending formula", "M = q"),
    ]
    for doc_name, text in core_docs.items():
        for rule_name, pattern in forbidden_core_patterns:
            if pattern in text:
                add_missing(missing, f"{rule_name} in {doc_name}", f"forbidden pattern: {pattern}")
    if "```text" in calculation:
        add_missing(missing, "raw text formula fence in calculation-flow.md", "use LaTeX for formulas")
    if re.search(r"\b(positive|nonnegative|minimum|maximum)=", validator):
        add_missing(
            missing,
            "validator/schema role split",
            "business validator should not duplicate schema range checks via range keyword arguments",
        )

    ok = not missing
    payload = {"ok": ok, "missing_count": len(missing), "missing": missing}
    if args.json_output:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        if ok:
            print("Skill architecture check passed")
        else:
            print("Skill architecture check failed:")
            for item in missing:
                print(f"  - {item['name']}: {item['detail']}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
