"""Check internal consistency between schema fields and skill documents.

Usage:
    python tests/skill_self_check.py

Exit codes:
    0 ok
    1 consistency errors
    2 usage errors

Requires:
    Python >= 3.8, standard library only.
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Set


FIELD_PATTERN = re.compile(r"`([a-zA-Z_][a-zA-Z0-9_]*(?:\[\])?(?:\.[a-zA-Z_][a-zA-Z0-9_]*(?:\[\])?)+)`")
IGNORED_DOC_FIELDS = {
    "hydraulic.design_head_m",
    "hydraulic.water_hammer_wave_speed_basis",
    "pipeline.analysis_point",
}
SCHEMA_ROOTS = {"meta", "student", "hydraulic", "site", "pipeline", "materials", "assumptions"}


def skill_root() -> Path:
    return Path(__file__).resolve().parents[1]


def collect_schema_leaf_fields(schema: Dict[str, Any]) -> Set[str]:
    fields: Set[str] = set()

    def walk(node: Dict[str, Any], prefix: str) -> None:
        if "properties" in node:
            for name, child in node["properties"].items():
                if name == "_note":
                    continue
                path = f"{prefix}.{name}" if prefix else name
                if isinstance(child, dict):
                    walk(child, path)
            return
        if node.get("type") == "array" and isinstance(node.get("items"), dict):
            walk(node["items"], prefix + "[]")
            return
        if prefix:
            fields.add(prefix)

    walk(schema, "")
    return fields


def iter_doc_paths(root: Path) -> Iterable[Path]:
    yield root / "SKILL.md"
    for path in sorted((root / "references").glob("*.md")):
        yield path


def collect_doc_fields(paths: Iterable[Path]) -> Set[str]:
    fields: Set[str] = set()
    for path in paths:
        text = path.read_text(encoding="utf-8")
        fields.update(FIELD_PATTERN.findall(text))
    return {
        field
        for field in fields
        if field.split(".", 1)[0].replace("[]", "") in SCHEMA_ROOTS
    } - IGNORED_DOC_FIELDS


def is_documented_parent(field: str, schema_fields: Set[str]) -> bool:
    prefix = field + "."
    return any(schema_field.startswith(prefix) for schema_field in schema_fields)


def main(argv: List[str]) -> int:
    parser = argparse.ArgumentParser(description="Check skill schema/document field consistency.")
    parser.add_argument("--json", action="store_true", dest="json_output", help="emit structured JSON")
    args = parser.parse_args(argv)

    root = skill_root()
    schema_path = root / "schema" / "parameter_card.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    schema_fields = collect_schema_leaf_fields(schema)
    doc_fields = collect_doc_fields(iter_doc_paths(root))

    missing_in_docs = sorted(schema_fields - doc_fields)
    missing_in_schema = sorted(
        field for field in doc_fields - schema_fields if not is_documented_parent(field, schema_fields)
    )
    ok = not missing_in_docs and not missing_in_schema

    payload = {
        "ok": ok,
        "schema_field_count": len(schema_fields),
        "doc_field_count": len(doc_fields),
        "schema_fields_not_documented": missing_in_docs,
        "documented_fields_not_in_schema": missing_in_schema,
    }

    if args.json_output:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        if ok:
            print("Skill self-check passed")
        else:
            if missing_in_docs:
                print("Schema fields not documented:")
                for field in missing_in_docs:
                    print(f"  - {field}")
            if missing_in_schema:
                print("Documented fields not in schema:")
                for field in missing_in_schema:
                    print(f"  - {field}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
