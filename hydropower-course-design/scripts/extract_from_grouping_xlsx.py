"""Extract a parameter-card skeleton from the course grouping XLSX.

Usage:
    python extract_from_grouping_xlsx.py <grouping.xlsx> <student_name>
    python extract_from_grouping_xlsx.py <grouping.xlsx> <student_name> --out card.json
    python extract_from_grouping_xlsx.py <grouping.xlsx> <student_name> --map column_map.json

Exit codes:
    0 ok
    1 extraction or read errors
    2 usage errors

Requires:
    Python >= 3.8, standard library only.
"""

import argparse
import json
import re
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple
from xml.etree import ElementTree as ET


if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except (AttributeError, OSError):
        pass


NS_MAIN = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
NS_REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
NS_PACKAGE_REL = "{http://schemas.openxmlformats.org/package/2006/relationships}"


def text_of(element: ET.Element) -> str:
    return "".join(element.itertext())


def read_xml(zf: zipfile.ZipFile, name: str) -> ET.Element:
    with zf.open(name) as fh:
        return ET.fromstring(fh.read())


def read_shared_strings(zf: zipfile.ZipFile) -> List[str]:
    try:
        root = read_xml(zf, "xl/sharedStrings.xml")
    except KeyError:
        return []
    values = []
    for item in root.findall(f"{NS_MAIN}si"):
        values.append(text_of(item))
    return values


def read_sheet_paths(zf: zipfile.ZipFile) -> List[Tuple[str, str]]:
    workbook = read_xml(zf, "xl/workbook.xml")
    rels = read_xml(zf, "xl/_rels/workbook.xml.rels")

    rel_map = {}
    for rel in rels.findall(f"{NS_PACKAGE_REL}Relationship"):
        rel_id = rel.attrib.get("Id")
        target = rel.attrib.get("Target", "").lstrip("/")
        if rel_id and target.startswith("worksheets/"):
            rel_map[rel_id] = "xl/" + target
        elif rel_id and target.startswith("xl/worksheets/"):
            rel_map[rel_id] = target

    result = []
    for sheet in workbook.findall(f"{NS_MAIN}sheets/{NS_MAIN}sheet"):
        name = sheet.attrib.get("name", "")
        rel_id = sheet.attrib.get(f"{NS_REL}id", "")
        path = rel_map.get(rel_id)
        if path:
            result.append((name, path))
    return result


def cell_value(cell: ET.Element, shared_strings: List[str]) -> str:
    cell_type = cell.attrib.get("t")
    if cell_type == "s":
        value_node = cell.find(f"{NS_MAIN}v")
        if value_node is None or value_node.text is None:
            return ""
        try:
            return shared_strings[int(value_node.text)]
        except (ValueError, IndexError):
            return ""
    if cell_type == "inlineStr":
        inline = cell.find(f"{NS_MAIN}is")
        return text_of(inline) if inline is not None else ""
    value_node = cell.find(f"{NS_MAIN}v")
    return "" if value_node is None or value_node.text is None else value_node.text


def read_rows(zf: zipfile.ZipFile, sheet_path: str, shared_strings: List[str]) -> List[List[str]]:
    root = read_xml(zf, sheet_path)
    rows = []
    for row in root.findall(f".//{NS_MAIN}row"):
        values = []
        for cell in row.findall(f"{NS_MAIN}c"):
            values.append(cell_value(cell, shared_strings).strip())
        if any(values):
            rows.append(values)
    return rows


def find_student_rows(rows: Iterable[List[str]], student_name: str) -> List[List[str]]:
    needle = student_name.strip()
    exact_matches = []
    fuzzy_matches = []
    for row in rows:
        if any(needle == value.strip() for value in row):
            exact_matches.append(row)
        elif any(needle in value for value in row):
            fuzzy_matches.append(row)
    return exact_matches or fuzzy_matches


def first_short_serial(row: List[str]) -> str:
    for value in row:
        text = value.strip()
        if re.fullmatch(r"\d{1,4}", text):
            return text
    return ""


def column_ref_to_index(ref: Any, header: List[str]) -> int:
    if isinstance(ref, int):
        return ref - 1
    text = str(ref).strip()
    if not text:
        raise ValueError("empty column reference")
    if re.fullmatch(r"\d+", text):
        return int(text) - 1
    if re.fullmatch(r"[A-Za-z]+", text):
        index = 0
        for char in text.upper():
            index = index * 26 + (ord(char) - ord("A") + 1)
        return index - 1
    for index, value in enumerate(header):
        if value.strip() == text:
            return index
    raise ValueError(f"column reference not found in header: {text}")


def convert_value(path: str, value: str) -> Any:
    if value == "":
        return None
    numeric_suffixes = (
        "_m",
        "_m3s",
        "_mpa",
        "_mm",
        "_ms",
        "_s",
        "_c",
        "_per_c",
        "_kn_m3",
        "_coefficient",
    )
    if path.endswith(numeric_suffixes):
        try:
            return float(value)
        except ValueError:
            return value
    return value


def set_path(card: Dict[str, Any], path: str, value: Any) -> None:
    parts = path.split(".")
    current: Any = card
    for part in parts[:-1]:
        if not isinstance(current, dict) or part not in current:
            raise ValueError(f"unsupported mapping path: {path}")
        current = current[part]
    if not isinstance(current, dict) or parts[-1] not in current:
        raise ValueError(f"unsupported mapping path: {path}")
    current[parts[-1]] = value


def load_parameter_schema() -> Dict[str, Any]:
    schema_path = Path(__file__).resolve().parents[1] / "schema" / "parameter_card.schema.json"
    return json.loads(schema_path.read_text(encoding="utf-8"))


def collect_mappable_schema_paths(schema_node: Dict[str, Any], prefix: str = "") -> List[str]:
    paths: List[str] = []
    for name, child in schema_node.get("properties", {}).items():
        if name == "_note":
            continue
        path = f"{prefix}.{name}" if prefix else name
        if child.get("type") == "object":
            paths.extend(collect_mappable_schema_paths(child, path))
        elif child.get("type") != "array":
            paths.append(path)
    return paths


def apply_column_map(card: Dict[str, Any], row: List[str], header: List[str], map_path: Optional[Path]) -> None:
    if map_path is None:
        return
    mapping = json.loads(map_path.read_text(encoding="utf-8"))
    if not isinstance(mapping, dict):
        raise ValueError("column map must be a JSON object")
    allowed_paths = set(collect_mappable_schema_paths(load_parameter_schema()))
    invalid_paths = sorted(str(field_path) for field_path in mapping if str(field_path) not in allowed_paths)
    if invalid_paths:
        raise ValueError("unsupported mapping path(s): " + ", ".join(invalid_paths))
    for field_path, column_ref in mapping.items():
        if column_ref is None or str(column_ref).strip() == "":
            continue
        index = column_ref_to_index(column_ref, header)
        if index < 0 or index >= len(row):
            raise ValueError(f"mapped column out of range for {field_path}: {column_ref}")
        set_path(card, field_path, convert_value(field_path, row[index].strip()))


def load_template() -> Dict[str, Any]:
    template_path = Path(__file__).resolve().parents[1] / "examples" / "parameter_card.template.json"
    return json.loads(template_path.read_text(encoding="utf-8"))


def blank_card(student_name: str, group_serial: str, source_note: Dict[str, Any]) -> Dict[str, Any]:
    card = load_template()
    card["meta"]["version"] = "0.1.0"
    card["meta"]["revised_at"] = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    card["student"]["name"] = student_name
    card["student"]["student_id"] = ""
    card["student"]["group_serial"] = group_serial
    card["assumptions"] = [
        {
            "name": "grouping_xlsx_source_row",
            "value": source_note,
            "unit": "",
            "source": "分组表自动提取，需人工映射流量、钢材、水头等列",
            "confirmed": False,
        }
    ]
    return card


def safe_filename(name: str) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*／＼：＊？＂＜＞｜]+', "_", name.strip())
    cleaned = cleaned.rstrip(" .")
    return cleaned or "parameter_card"


def extract_card(
    xlsx_path: Path,
    student_name: str,
    sheet_name: Optional[str],
    map_path: Optional[Path],
) -> Dict[str, Any]:
    with zipfile.ZipFile(xlsx_path) as zf:
        shared_strings = read_shared_strings(zf)
        sheet_paths = read_sheet_paths(zf)
        if not sheet_paths:
            raise ValueError("no worksheets found")

        all_matches = []
        for name, path in sheet_paths:
            if sheet_name and name != sheet_name:
                continue
            rows = read_rows(zf, path, shared_strings)
            header = rows[0] if rows else []
            for row in find_student_rows(rows, student_name):
                all_matches.append((name, header, row))

    if sheet_name and not all_matches:
        raise ValueError(f"student {student_name!r} not found in sheet {sheet_name!r}")
    if not all_matches:
        raise ValueError(f"student {student_name!r} not found")
    if len(all_matches) > 1:
        sheets = ", ".join(f"{sheet}:{row}" for sheet, _header, row in all_matches[:5])
        raise ValueError(f"multiple matching rows found; use --sheet or refine name: {sheets}")

    sheet, header, row = all_matches[0]
    source_note = {"sheet": sheet, "row_values": row}
    card = blank_card(student_name, first_short_serial(row), source_note)
    apply_column_map(card, row, header, map_path)
    return card


def parse_args(argv: List[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Extract parameter-card skeleton from grouping XLSX.")
    parser.add_argument("xlsx", help="path to grouping XLSX")
    parser.add_argument("student_name", help="student name to search")
    parser.add_argument("--sheet", help="optional worksheet name")
    parser.add_argument("--out", help="output JSON path; default is <student_name>_parameter_card.json")
    parser.add_argument("--map", dest="map_path", help="JSON mapping from parameter-card field paths to columns")
    parser.add_argument("--stdout", action="store_true", help="print JSON to stdout instead of writing a file")
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    xlsx_path = Path(args.xlsx)
    try:
        map_path = Path(args.map_path) if args.map_path else None
        card = extract_card(xlsx_path, args.student_name, args.sheet, map_path)
    except (OSError, zipfile.BadZipFile, KeyError, ET.ParseError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    text = json.dumps(card, ensure_ascii=False, indent=2)
    if args.stdout:
        print(text)
        return 0

    out_path = Path(args.out) if args.out else Path(f"{safe_filename(args.student_name)}_parameter_card.json")
    try:
        out_path.write_text(text + "\n", encoding="utf-8")
    except OSError as exc:
        print(f"ERROR: cannot write {out_path}: {exc}", file=sys.stderr)
        return 1

    print(f"Wrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
