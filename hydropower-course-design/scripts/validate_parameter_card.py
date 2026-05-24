"""Validate hydropower pressure penstock course design parameter card.

Usage:
    python validate_parameter_card.py <parameter_card.json>
    python validate_parameter_card.py --json <parameter_card.json>
    python validate_parameter_card.py --lang en <parameter_card.json>

Exit codes:
    0 ok
    1 validation or read errors
    2 usage errors

Requires:
    Python >= 3.8, jsonschema.
"""

import argparse
import json
import math
import re
import sys
from datetime import datetime, timedelta, timezone
from json import JSONDecodeError
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    from jsonschema import Draft202012Validator
except ImportError:  # pragma: no cover - exercised only when dependency is absent
    Draft202012Validator = None


if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except (AttributeError, OSError):
        pass


REQUIRED_SEGMENTS = ["OA", "AB", "BC", "CD", "DE"]
REQUIRED_NODES = ["O", "A", "B", "C", "D", "E"]
KNOWN_STEEL_YIELD_MPA = {
    "Q235": 235.0,
    "Q345": 345.0,
    "Q390": 390.0,
    "Q420": 420.0,
    "Q460": 460.0,
}
FLOW_RATIO_TOL = 1e-6
EN_MESSAGES = {
    "文件不存在": "file not found",
    "顶层 JSON 必须是对象": "top-level JSON value must be an object",
    "缺少必填对象": "required object is missing",
    "缺少必填数组": "required array is missing",
    "缺少必填文本": "required text is missing",
    "缺少布尔值或布尔值无效": "required boolean is missing or invalid",
    "缺少数值或数值无效": "required number is missing or invalid",
    "必须大于 0": "must be > 0",
    "必须大于等于 0": "must be >= 0",
    "旧字段已废弃，应拆为 gross_head_m 与 rated_head_m": "deprecated; split into gross_head_m and rated_head_m",
    "旧字段已废弃，应使用 wave_speed_source": "deprecated; use wave_speed_source",
    "design_head_basis 为 other 时必须说明具体水头口径": "design_head_basis=other requires design_head_basis_note",
    "必须大于等于 unit_flow_m3s": "must be >= unit_flow_m3s",
    "total_flow_m3s / unit_flow_m3s 应为整数倍": "total_flow_m3s / unit_flow_m3s should be an integer",
    "总管流量等于单机流量，请确认是否为单机或支管计算范围": "total flow equals unit flow; confirm single-unit or branch scope",
    "采用波速不是 1000 m/s，请在说明中确认来源": "adopted wave speed is not 1000 m/s; confirm source in note",
    "计算波速必须记录公式或计算依据": "calculated wave speed must record formula or calculation basis",
    "尾水位通常应低于上游水位，请确认": "tailwater level should usually be lower than upstream water level",
    "与 upstream_water_level_m - tailwater_level_m 的差值超过 0.5 m，请确认毛水头口径": "gross_head_m differs from upstream_water_level_m - tailwater_level_m by more than 0.5 m",
    "旧字段语义不清，应使用 stress_analysis_section": "ambiguous legacy field; use stress_analysis_section",
    "全局外径字段语义不清，已废弃；请使用 pipeline.sections[].adopted_outer_diameter_m": "ambiguous global outer diameter is deprecated; use pipeline.sections[].adopted_outer_diameter_m",
    "伸缩节位置必须是数值": "expansion joint position must be a number",
    "伸缩节位置必须大于等于 0": "expansion joint position must be >= 0",
    "伸缩节位置应按桩号递增": "expansion joint positions should be sorted by chainage",
    "管段名称必须严格为：OA -> AB -> BC -> CD -> DE": "segment names must be exactly: OA -> AB -> BC -> CD -> DE",
    "管段必须是对象": "segment must be an object",
    "节点名称必须严格为：O -> A -> B -> C -> D -> E": "node names must be exactly: O -> A -> B -> C -> D -> E",
    "节点必须是对象": "node must be an object",
    "节点 chainage_m 必须按 O -> A -> B -> C -> D -> E 单调递增": "node chainage_m must be nondecreasing from O to E",
    "至少需要一个壁厚分段": "at least one thickness section is required",
    "壁厚分段必须是对象": "thickness section must be an object",
    "必须大于等于 thickness_calc_mm": "must be >= thickness_calc_mm",
    "必须大于 adopted_diameter_m": "must be greater than adopted_diameter_m",
    "与 adopted_diameter_m + 2 * thickness_adopted_mm / 1000 的差值超过 0.001 m": "outer diameter differs from adopted_diameter_m + 2 * thickness_adopted_mm / 1000 by more than 0.001 m",
    "不应超过 0.6 * yield_strength_mpa": "should not exceed 0.6 * yield_strength_mpa",
    "假设项必须是对象": "assumption must be an object",
    "缺少必填值": "required value is missing",
    "缺少 unit 字段": "required unit field is missing",
    "该经验假设尚未确认": "assumption is not confirmed",
}


def is_missing(value: Any) -> bool:
    return value is None or value == ""


def issue(level: str, path: str, message: str) -> Dict[str, str]:
    return {"level": level, "path": path, "message": message}


def add_error(issues: List[Dict[str, str]], path: str, message: str) -> None:
    issues.append(issue("error", path, message))


def add_warning(issues: List[Dict[str, str]], path: str, message: str) -> None:
    issues.append(issue("warning", path, message))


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


def load_schema(issues: List[Dict[str, str]]) -> Optional[Dict[str, Any]]:
    schema_path = Path(__file__).resolve().parents[1] / "schema" / "parameter_card.schema.json"
    return load_json(schema_path, issues)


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
    if error.validator in {"minimum", "exclusiveMinimum", "maximum", "exclusiveMaximum"}:
        return f"数值范围不符合 schema：{error.message}"
    return f"不符合 schema：{error.message}"


def translate_message(message: str, lang: str) -> str:
    if lang != "en":
        return message
    if message.startswith("JSON 格式错误："):
        return message.replace("JSON 格式错误：", "invalid JSON: ")
    if message.startswith("无法读取文件："):
        return message.replace("无法读取文件：", "cannot read file: ")
    if message.startswith("缺少必填字段："):
        return message.replace("缺少必填字段：", "required field is missing: ")
    if message.startswith("存在 schema 未允许的字段："):
        return message.replace("存在 schema 未允许的字段：", "schema disallows field: ")
    if message.startswith("存在 schema 未允许的额外字段"):
        return "schema disallows additional properties"
    if message.startswith("字段类型不符合 schema，要求 "):
        return message.replace("字段类型不符合 schema，要求 ", "schema type mismatch; expected ")
    if message.startswith("取值不在允许范围："):
        return message.replace("取值不在允许范围：", "value must be one of: ")
    if message.startswith("数值范围不符合 schema："):
        return message.replace("数值范围不符合 schema：", "schema numeric range error: ")
    if message.startswith("不符合 schema："):
        return message.replace("不符合 schema：", "schema validation error: ")
    if message.startswith("缺少依赖 jsonschema"):
        return "missing dependency jsonschema; run: python -m pip install jsonschema"
    if message.startswith("建议使用 ISO 8601 格式"):
        return "recommend ISO 8601 format, e.g. 2026-05-24T21:30:00+08:00"
    if message.startswith("修订时间不能晚于当前时间"):
        return "revised_at cannot be more than 1 day in the future"
    if message.startswith("看起来像分组序号占位"):
        return "student_id looks like a group serial placeholder, not a real student ID"
    if message.startswith("纯数字学号过长"):
        return "numeric student_id is too long; confirm it is not a phone number or other identifier"
    if message.startswith("取值必须为："):
        return message.replace("取值必须为：", "must be one of: ")
    if message.startswith("必须大于等于 "):
        return message.replace("必须大于等于 ", "must be >= ")
    if message.startswith("必须小于等于 "):
        return message.replace("必须小于等于 ", "must be <= ")
    if " 的屈服强度应约为 " in message:
        return message.replace(" 的屈服强度应约为 ", " yield strength should be about ")
    return EN_MESSAGES.get(message, message)


def validate_json_schema(data: Dict[str, Any], issues: List[Dict[str, str]]) -> None:
    if Draft202012Validator is None:
        add_error(issues, "jsonschema", "缺少依赖 jsonschema，请先运行：python -m pip install jsonschema")
        return
    schema_issues: List[Dict[str, str]] = []
    schema = load_schema(schema_issues)
    if schema is None:
        issues.extend(schema_issues)
        return
    validator = Draft202012Validator(schema)
    for error in sorted(validator.iter_errors(data), key=lambda item: list(item.absolute_path)):
        add_error(issues, format_schema_path(error), schema_message(error))


def get_object(data: Dict[str, Any], key: str, issues: List[Dict[str, str]]) -> Dict[str, Any]:
    value = data.get(key)
    if not isinstance(value, dict):
        return {}
    return value


def get_list(data: Dict[str, Any], key: str, path: str, issues: List[Dict[str, str]]) -> List[Any]:
    value = data.get(key)
    if not isinstance(value, list):
        return []
    return value


def require_text(obj: Dict[str, Any], key: str, path: str, issues: List[Dict[str, str]]) -> str:
    value = obj.get(key)
    if is_missing(value):
        return ""
    return str(value).strip()


def require_bool(obj: Dict[str, Any], key: str, path: str, issues: List[Dict[str, str]]) -> Optional[bool]:
    value = obj.get(key)
    if isinstance(value, bool):
        return value
    return None


def require_number(
    obj: Dict[str, Any],
    key: str,
    path: str,
    issues: List[Dict[str, str]],
) -> Optional[float]:
    value = obj.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
        return None

    number = float(value)
    return number


def require_choice(
    obj: Dict[str, Any],
    key: str,
    path: str,
    choices: List[str],
    issues: List[Dict[str, str]],
) -> str:
    value = str(obj.get(key, "")).strip()
    if value not in choices:
        return ""
    return value


def validate_meta(data: Dict[str, Any], issues: List[Dict[str, str]]) -> None:
    meta = get_object(data, "meta", issues)
    require_text(meta, "version", "meta.version", issues)
    revised_at = require_text(meta, "revised_at", "meta.revised_at", issues)
    if revised_at:
        try:
            revised_dt = datetime.fromisoformat(revised_at.replace("Z", "+00:00"))
        except ValueError:
            add_warning(issues, "meta.revised_at", "建议使用 ISO 8601 格式，例如 2026-05-24T21:30:00+08:00")
        else:
            if revised_dt.tzinfo is None:
                revised_dt = revised_dt.replace(tzinfo=timezone.utc)
            if revised_dt > datetime.now(timezone.utc) + timedelta(days=1):
                add_error(issues, "meta.revised_at", "修订时间不能晚于当前时间 1 天以上")


def validate_student(data: Dict[str, Any], issues: List[Dict[str, str]]) -> None:
    student = get_object(data, "student", issues)
    require_text(student, "name", "student.name", issues)
    sid = require_text(student, "student_id", "student.student_id", issues)
    if sid.isdigit() and len(sid) <= 4:
        add_warning(issues, "student.student_id", "看起来像分组序号占位，不像正式学号")
    if sid.isdigit() and len(sid) >= 12:
        add_warning(issues, "student.student_id", "纯数字学号过长，请确认没有误填手机号或其他编号")
    require_text(student, "group_serial", "student.group_serial", issues)


def validate_hydraulic(data: Dict[str, Any], issues: List[Dict[str, str]]) -> None:
    hydraulic = get_object(data, "hydraulic", issues)
    if "design_head_m" in hydraulic:
        add_error(issues, "hydraulic.design_head_m", "旧字段已废弃，应拆为 gross_head_m 与 rated_head_m")
    if "water_hammer_wave_speed_basis" in hydraulic:
        add_error(issues, "hydraulic.water_hammer_wave_speed_basis", "旧字段已废弃，应使用 wave_speed_source")

    unit_flow = require_number(hydraulic, "unit_flow_m3s", "hydraulic.unit_flow_m3s", issues)
    total_flow = require_number(hydraulic, "total_flow_m3s", "hydraulic.total_flow_m3s", issues)
    require_number(hydraulic, "economic_diameter_m", "hydraulic.economic_diameter_m", issues)
    require_number(hydraulic, "gross_head_m", "hydraulic.gross_head_m", issues)
    require_number(hydraulic, "rated_head_m", "hydraulic.rated_head_m", issues)
    design_head_basis = require_choice(hydraulic, "design_head_basis", "hydraulic.design_head_basis", ["gross", "rated", "other"], issues)
    design_head_note = str(hydraulic.get("design_head_basis_note", "")).strip()
    require_number(hydraulic, "head_loss_m", "hydraulic.head_loss_m", issues)
    require_number(hydraulic, "water_flow_inertia_time_s", "hydraulic.water_flow_inertia_time_s", issues)
    require_number(hydraulic, "guide_vane_closing_time_s", "hydraulic.guide_vane_closing_time_s", issues)
    wave_speed = require_number(
        hydraulic,
        "water_hammer_wave_speed_ms",
        "hydraulic.water_hammer_wave_speed_ms",
        issues,
    )
    wave_source = require_choice(
        hydraulic,
        "wave_speed_source",
        "hydraulic.wave_speed_source",
        ["adopted", "calculated"],
        issues,
    )
    wave_note = require_text(hydraulic, "wave_speed_note", "hydraulic.wave_speed_note", issues)

    if design_head_basis == "other" and not design_head_note:
        add_error(issues, "hydraulic.design_head_basis_note", "design_head_basis 为 other 时必须说明具体水头口径")

    if unit_flow is not None and total_flow is not None:
        if total_flow + FLOW_RATIO_TOL < unit_flow:
            add_error(issues, "hydraulic.total_flow_m3s", "必须大于等于 unit_flow_m3s")
        ratio = total_flow / unit_flow
        nearest = round(ratio)
        if abs(ratio - nearest) > FLOW_RATIO_TOL:
            add_error(issues, "hydraulic.total_flow_m3s", "total_flow_m3s / unit_flow_m3s 应为整数倍")
        elif nearest == 1:
            add_warning(issues, "hydraulic.total_flow_m3s", "总管流量等于单机流量，请确认是否为单机或支管计算范围")

    if wave_speed is not None and wave_source == "adopted" and abs(wave_speed - 1000.0) > 1e-9:
        add_warning(issues, "hydraulic.water_hammer_wave_speed_ms", "采用波速不是 1000 m/s，请在说明中确认来源")
    if wave_source == "calculated" and not wave_note:
        add_error(issues, "hydraulic.wave_speed_note", "计算波速必须记录公式或计算依据")


def validate_site(data: Dict[str, Any], issues: List[Dict[str, str]]) -> None:
    hydraulic = data.get("hydraulic", {}) if isinstance(data.get("hydraulic"), dict) else {}
    site = get_object(data, "site", issues)
    upstream = require_number(site, "upstream_water_level_m", "site.upstream_water_level_m", issues)
    tailwater = require_number(site, "tailwater_level_m", "site.tailwater_level_m", issues)
    require_number(site, "powerhouse_floor_elevation_m", "site.powerhouse_floor_elevation_m", issues)
    require_number(site, "anchor_pier_foundation_elevation_m", "site.anchor_pier_foundation_elevation_m", issues)
    require_number(site, "foundation_allowable_bearing_mpa", "site.foundation_allowable_bearing_mpa", issues)
    require_number(
        site,
        "foundation_friction_coefficient",
        "site.foundation_friction_coefficient",
        issues,
    )
    gross_head = hydraulic.get("gross_head_m")
    if upstream is not None and tailwater is not None:
        if upstream <= tailwater:
            add_warning(issues, "site.tailwater_level_m", "尾水位通常应低于上游水位，请确认")
        if isinstance(gross_head, (int, float)) and not isinstance(gross_head, bool):
            computed = upstream - tailwater
            if abs(computed - float(gross_head)) > 0.5:
                add_warning(
                    issues,
                    "hydraulic.gross_head_m",
                    "与 upstream_water_level_m - tailwater_level_m 的差值超过 0.5 m，请确认毛水头口径",
                )


def validate_pipeline(data: Dict[str, Any], issues: List[Dict[str, str]]) -> None:
    pipeline = get_object(data, "pipeline", issues)
    if "analysis_point" in pipeline:
        add_warning(issues, "pipeline.analysis_point", "旧字段语义不清，应使用 stress_analysis_section")
    if "adopted_outer_diameter_m" in pipeline:
        add_error(
            issues,
            "pipeline.adopted_outer_diameter_m",
            "全局外径字段语义不清，已废弃；请使用 pipeline.sections[].adopted_outer_diameter_m",
        )

    adopted_diameter = require_number(
        pipeline,
        "adopted_diameter_m",
        "pipeline.adopted_diameter_m",
        issues,
    )

    require_text(pipeline, "stress_analysis_section", "pipeline.stress_analysis_section", issues)
    require_text(pipeline, "stress_analysis_section_note", "pipeline.stress_analysis_section_note", issues)
    require_text(pipeline, "anchor_pier_no", "pipeline.anchor_pier_no", issues)

    supports = get_object(pipeline, "supports", issues)
    require_number(supports, "anchor_pier_spacing_m", "pipeline.supports.anchor_pier_spacing_m", issues)
    require_number(supports, "saddle_support_spacing_m", "pipeline.supports.saddle_support_spacing_m", issues)
    expansion_positions = get_list(
        supports,
        "expansion_joint_positions",
        "pipeline.supports.expansion_joint_positions",
        issues,
    )
    last_position = -math.inf
    for index, position in enumerate(expansion_positions):
        if isinstance(position, bool) or not isinstance(position, (int, float)) or not math.isfinite(float(position)):
            add_error(issues, f"pipeline.supports.expansion_joint_positions[{index}]", "伸缩节位置必须是数值")
            continue
        if float(position) < 0:
            add_error(issues, f"pipeline.supports.expansion_joint_positions[{index}]", "伸缩节位置必须大于等于 0")
        if float(position) < last_position:
            add_error(issues, "pipeline.supports.expansion_joint_positions", "伸缩节位置应按桩号递增")
        last_position = float(position)

    segments = get_list(pipeline, "segments", "pipeline.segments", issues)
    segment_names = [str(seg.get("name", "")).strip() if isinstance(seg, dict) else "" for seg in segments]
    if segment_names != REQUIRED_SEGMENTS:
        add_error(issues, "pipeline.segments", "管段名称必须严格为：" + " -> ".join(REQUIRED_SEGMENTS))
    for index, seg in enumerate(segments):
        if not isinstance(seg, dict):
            add_error(issues, f"pipeline.segments[{index}]", "管段必须是对象")
            continue
        name = str(seg.get("name", f"#{index}")).strip()
        require_number(seg, "length_m", f"pipeline.segments[{name}].length_m", issues)
        require_number(seg, "angle_deg", f"pipeline.segments[{name}].angle_deg", issues)

    nodes = get_list(pipeline, "nodes", "pipeline.nodes", issues)
    node_names = [str(node.get("name", "")).strip() if isinstance(node, dict) else "" for node in nodes]
    if node_names != REQUIRED_NODES:
        add_error(issues, "pipeline.nodes", "节点名称必须严格为：" + " -> ".join(REQUIRED_NODES))
    last_chainage = -math.inf
    for index, node in enumerate(nodes):
        if not isinstance(node, dict):
            add_error(issues, f"pipeline.nodes[{index}]", "节点必须是对象")
            continue
        name = str(node.get("name", f"#{index}")).strip()
        chainage = require_number(node, "chainage_m", f"pipeline.nodes[{name}].chainage_m", issues)
        require_number(node, "elevation_m", f"pipeline.nodes[{name}].elevation_m", issues)
        require_number(node, "static_head_m", f"pipeline.nodes[{name}].static_head_m", issues)
        if chainage is not None:
            if chainage < last_chainage:
                add_error(issues, "pipeline.nodes", "节点 chainage_m 必须按 O -> A -> B -> C -> D -> E 单调递增")
            last_chainage = chainage

    sections = get_list(pipeline, "sections", "pipeline.sections", issues)
    if not sections:
        add_error(issues, "pipeline.sections", "至少需要一个壁厚分段")
    for index, section in enumerate(sections):
        if not isinstance(section, dict):
            add_error(issues, f"pipeline.sections[{index}]", "壁厚分段必须是对象")
            continue
        name = str(section.get("name", f"#{index}")).strip()
        require_text(section, "name", f"pipeline.sections[{index}].name", issues)
        calc = require_number(section, "thickness_calc_mm", f"pipeline.sections[{name}].thickness_calc_mm", issues)
        adopted = require_number(
            section,
            "thickness_adopted_mm",
            f"pipeline.sections[{name}].thickness_adopted_mm",
            issues,
        )
        outer = require_number(
            section,
            "adopted_outer_diameter_m",
            f"pipeline.sections[{name}].adopted_outer_diameter_m",
            issues,
        )
        if calc is not None and adopted is not None and adopted + 1e-9 < calc:
            add_error(issues, f"pipeline.sections[{name}].thickness_adopted_mm", "必须大于等于 thickness_calc_mm")
        if adopted_diameter is not None and outer is not None:
            if outer <= adopted_diameter:
                add_error(
                    issues,
                    f"pipeline.sections[{name}].adopted_outer_diameter_m",
                    "必须大于 adopted_diameter_m",
                )
            if adopted is not None:
                expected_outer = adopted_diameter + 2 * adopted / 1000.0
                if abs(outer - expected_outer) > 0.001:
                    add_warning(
                        issues,
                        f"pipeline.sections[{name}].adopted_outer_diameter_m",
                        "与 adopted_diameter_m + 2 * thickness_adopted_mm / 1000 的差值超过 0.001 m",
                    )


def validate_materials(data: Dict[str, Any], issues: List[Dict[str, str]]) -> None:
    materials = get_object(data, "materials", issues)
    steel_grade = require_text(materials, "steel_grade", "materials.steel_grade", issues).upper()
    yield_strength = require_number(materials, "yield_strength_mpa", "materials.yield_strength_mpa", issues)
    allowable = require_number(materials, "allowable_stress_mpa", "materials.allowable_stress_mpa", issues)
    require_number(materials, "weld_efficiency", "materials.weld_efficiency", issues)
    require_number(materials, "corrosion_allowance_mm", "materials.corrosion_allowance_mm", issues)
    for key in ["steel_unit_weight_kn_m3", "water_unit_weight_kn_m3", "concrete_unit_weight_kn_m3"]:
        require_number(materials, key, f"materials.{key}", issues)
    require_number(materials, "elastic_modulus_mpa", "materials.elastic_modulus_mpa", issues)
    require_number(materials, "linear_expansion_per_c", "materials.linear_expansion_per_c", issues)
    require_number(materials, "temperature_rise_c", "materials.temperature_rise_c", issues)
    require_number(materials, "temperature_drop_c", "materials.temperature_drop_c", issues)

    if yield_strength is not None:
        for grade, expected in KNOWN_STEEL_YIELD_MPA.items():
            if grade in steel_grade and abs(yield_strength - expected) > 2:
                add_error(issues, "materials.yield_strength_mpa", f"{grade} 的屈服强度应约为 {expected:g} MPa")
                break
    if yield_strength is not None and allowable is not None and allowable > 0.6 * yield_strength + 1e-9:
        add_error(issues, "materials.allowable_stress_mpa", "不应超过 0.6 * yield_strength_mpa")


def validate_assumptions(data: Dict[str, Any], issues: List[Dict[str, str]]) -> None:
    assumptions = data.get("assumptions")
    if not isinstance(assumptions, list):
        add_error(issues, "assumptions", "缺少必填数组")
        return
    for index, item in enumerate(assumptions):
        if not isinstance(item, dict):
            add_error(issues, f"assumptions[{index}]", "假设项必须是对象")
            continue
        require_text(item, "name", f"assumptions[{index}].name", issues)
        if "value" not in item:
            add_error(issues, f"assumptions[{index}].value", "缺少必填值")
        if "unit" not in item:
            add_error(issues, f"assumptions[{index}].unit", "缺少 unit 字段")
        require_text(item, "source", f"assumptions[{index}].source", issues)
        confirmed = require_bool(item, "confirmed", f"assumptions[{index}].confirmed", issues)
        if confirmed is False:
            add_warning(issues, f"assumptions[{index}].confirmed", "该经验假设尚未确认")


def validate(data: Dict[str, Any]) -> List[Dict[str, str]]:
    # JSON Schema validates required fields, types, ranges, enums, and extra fields.
    # This layer only checks cross-field engineering consistency and legacy traps.
    issues: List[Dict[str, str]] = []
    validate_meta(data, issues)
    validate_student(data, issues)
    validate_hydraulic(data, issues)
    validate_site(data, issues)
    validate_pipeline(data, issues)
    validate_materials(data, issues)
    validate_assumptions(data, issues)
    return issues


def emit_text(path: Path, issues: List[Dict[str, str]], lang: str) -> None:
    for item in issues:
        if lang == "en":
            label = "ERROR" if item["level"] == "error" else "WARNING"
        else:
            label = "错误" if item["level"] == "error" else "警告"
        print(f"{label}: {item['path']}: {translate_message(item['message'], lang)}")
    if not any(item["level"] == "error" for item in issues):
        if lang == "en":
            print(f"Parameter card validation passed: {path}")
        else:
            print(f"参数卡校验通过：{path}")


def emit_json(path: Path, issues: List[Dict[str, str]]) -> None:
    errors = [item for item in issues if item["level"] == "error"]
    warnings = [item for item in issues if item["level"] == "warning"]
    payload = {
        "ok": not errors,
        "path": str(path),
        "error_count": len(errors),
        "warning_count": len(warnings),
        "issues": issues,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def parse_args(argv: List[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate pressure penstock course design parameter card.")
    parser.add_argument("parameter_card", help="path to parameter_card.json")
    parser.add_argument("--json", action="store_true", dest="json_output", help="emit structured JSON output")
    parser.add_argument("--lang", choices=["zh", "en"], default="zh", help="text output language; default zh")
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    path = Path(args.parameter_card)
    issues: List[Dict[str, str]] = []
    data = load_json(path, issues)
    if data is not None:
        validate_json_schema(data, issues)
        issues.extend(validate(data))

    if args.json_output:
        emit_json(path, issues)
    else:
        emit_text(path, issues, args.lang)

    return 1 if any(item["level"] == "error" for item in issues) else 0


if __name__ == "__main__":
    raise SystemExit(main())
