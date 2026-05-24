"""Validate hydropower pressure penstock calculation results JSON.

Usage:
    python validate_calculation_results.py <calculation_results.json>
    python validate_calculation_results.py --json <calculation_results.json>

Exit codes:
    0 ok
    1 validation or read errors
    2 usage errors

Requires:
    Python >= 3.8, jsonschema.
"""

import argparse
import json
import sys
from json import JSONDecodeError
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    from jsonschema import Draft202012Validator
except ImportError:  # pragma: no cover
    Draft202012Validator = None


if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except (AttributeError, OSError):
        pass


def issue(level: str, path: str, message: str) -> Dict[str, str]:
    return {"level": level, "path": path, "message": message}


def add_error(issues: List[Dict[str, str]], path: str, message: str) -> None:
    issues.append(issue("error", path, message))


def load_json(path: Path, issues: List[Dict[str, str]]) -> Optional[Dict[str, Any]]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        add_error(issues, str(path), "文件不存在")
        return None
    except JSONDecodeError as exc:
        add_error(issues, str(path), f"JSON 格式错误：第 {exc.lineno} 行，第 {exc.colno} 列：{exc.msg}")
        return None
    except OSError as exc:
        add_error(issues, str(path), f"无法读取文件：{exc}")
        return None
    if not isinstance(data, dict):
        add_error(issues, "$", "顶层 JSON 必须是对象")
        return None
    return data


def format_schema_path(error: Any) -> str:
    parts = ["$"]
    for part in error.absolute_path:
        if isinstance(part, int):
            parts[-1] = parts[-1] + f"[{part}]"
        else:
            parts.append(str(part))
    return ".".join(parts)


def schema_message(error: Any) -> str:
    if error.validator == "required":
        missing = ", ".join(str(item) for item in error.validator_value if item not in error.instance)
        return f"缺少必填字段：{missing}"
    if error.validator == "additionalProperties":
        if isinstance(error.instance, dict):
            allowed = set(error.schema.get("properties", {}).keys())
            extras = sorted(set(error.instance.keys()) - allowed)
            if extras:
                return "存在 schema 未允许的字段：" + ", ".join(repr(item) for item in extras)
        return "存在 schema 未允许的额外字段"
    if error.validator == "type":
        return f"字段类型不符合 schema，要求 {error.validator_value}"
    if error.validator == "enum":
        return "取值不在允许范围：" + ", ".join(str(item) for item in error.validator_value)
    return f"不符合 schema：{error.message}"


def validate_schema(data: Dict[str, Any], issues: List[Dict[str, str]]) -> None:
    if Draft202012Validator is None:
        add_error(issues, "jsonschema", "缺少依赖 jsonschema，请先运行：python -m pip install jsonschema")
        return
    schema_path = Path(__file__).resolve().parents[1] / "schema" / "calculation_results.schema.json"
    schema = load_json(schema_path, issues)
    if schema is None:
        return
    validator = Draft202012Validator(schema)
    for error in sorted(validator.iter_errors(data), key=lambda item: list(item.absolute_path)):
        add_error(issues, format_schema_path(error), schema_message(error))


def emit_text(path: Path, issues: List[Dict[str, str]]) -> None:
    for item in issues:
        print(f"错误: {item['path']}: {item['message']}")
    if not issues:
        print(f"计算结果校验通过：{path}")


def emit_json(path: Path, issues: List[Dict[str, str]]) -> None:
    print(json.dumps({
        "ok": not issues,
        "path": str(path),
        "error_count": len(issues),
        "issues": issues,
    }, ensure_ascii=False, indent=2))


def parse_args(argv: List[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate pressure penstock calculation results JSON.")
    parser.add_argument("calculation_results", help="path to calculation_results.json")
    parser.add_argument("--json", action="store_true", dest="json_output", help="emit structured JSON output")
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    path = Path(args.calculation_results)
    issues: List[Dict[str, str]] = []
    data = load_json(path, issues)
    if data is not None:
        validate_schema(data, issues)
    if args.json_output:
        emit_json(path, issues)
    else:
        emit_text(path, issues)
    return 1 if issues else 0


if __name__ == "__main__":
    raise SystemExit(main())
