"""Small regression tests for parameter-card business validation.

Usage:
    python tests/validator_unit_tests.py

Requires:
    Python >= 3.8, jsonschema.
"""

import copy
import importlib.util
import sys
from pathlib import Path
from typing import Dict, List


ROOT = Path(__file__).resolve().parents[1]
VALIDATOR_PATH = ROOT / "scripts" / "validate_parameter_card.py"


def load_validator():
    spec = importlib.util.spec_from_file_location("validate_parameter_card", VALIDATOR_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def valid_card() -> Dict:
    return {
        "_note": "unit test fixture",
        "meta": {"version": "0.2.0", "revised_at": "2026-05-24T21:30:00+08:00"},
        "student": {"name": "测试", "student_id": "2026123456", "group_serial": "12"},
        "hydraulic": {
            "unit_flow_m3s": 10.0,
            "total_flow_m3s": 20.0,
            "economic_diameter_m": 1.95,
            "gross_head_m": 110.0,
            "rated_head_m": 102.0,
            "design_head_basis": "gross",
            "design_head_basis_note": "经济管径用额定水头，壁厚用工作水头",
            "head_loss_m": 0.0,
            "water_flow_inertia_time_s": 1.2,
            "guide_vane_closing_time_s": 6.0,
            "water_hammer_wave_speed_ms": 1000.0,
            "wave_speed_source": "adopted",
            "wave_speed_note": "默认采用 1000 m/s",
        },
        "site": {
            "upstream_water_level_m": 500.0,
            "tailwater_level_m": 390.0,
            "powerhouse_floor_elevation_m": 392.0,
            "anchor_pier_foundation_elevation_m": 388.0,
            "foundation_allowable_bearing_mpa": 0.35,
            "foundation_friction_coefficient": 0.55,
        },
        "pipeline": {
            "adopted_diameter_m": 2.0,
            "stress_analysis_section": "D/E 段",
            "stress_analysis_section_note": "2# 镇墩附近控制断面",
            "anchor_pier_no": "2",
            "supports": {
                "anchor_pier_spacing_m": 30.0,
                "saddle_support_spacing_m": 6.0,
                "expansion_joint_positions": [12.0, 42.0],
            },
            "segments": [
                {"name": "OA", "length_m": 1.0, "angle_deg": 0.0},
                {"name": "AB", "length_m": 2.0, "angle_deg": 5.0},
                {"name": "BC", "length_m": 3.0, "angle_deg": -2.0},
                {"name": "CD", "length_m": 4.0, "angle_deg": 10.0},
                {"name": "DE", "length_m": 5.0, "angle_deg": 0.0},
            ],
            "nodes": [
                {"name": "O", "chainage_m": 0.0, "elevation_m": 400.0, "static_head_m": 100.0},
                {"name": "A", "chainage_m": 1.0, "elevation_m": 399.0, "static_head_m": 101.0},
                {"name": "B", "chainage_m": 2.0, "elevation_m": 398.0, "static_head_m": 102.0},
                {"name": "C", "chainage_m": 3.0, "elevation_m": 397.0, "static_head_m": 103.0},
                {"name": "D", "chainage_m": 4.0, "elevation_m": 396.0, "static_head_m": 104.0},
                {"name": "E", "chainage_m": 5.0, "elevation_m": 395.0, "static_head_m": 105.0},
            ],
            "sections": [
                {"name": "B", "thickness_calc_mm": 2.49, "thickness_adopted_mm": 6.0, "adopted_outer_diameter_m": 2.012},
                {"name": "C", "thickness_calc_mm": 4.2, "thickness_adopted_mm": 6.0, "adopted_outer_diameter_m": 2.012},
                {"name": "D/E", "thickness_calc_mm": 5.53, "thickness_adopted_mm": 8.0, "adopted_outer_diameter_m": 2.016},
            ],
        },
        "materials": {
            "steel_grade": "Q345",
            "yield_strength_mpa": 345.0,
            "allowable_stress_mpa": 200.0,
            "weld_efficiency": 0.9,
            "corrosion_allowance_mm": 2.0,
            "steel_unit_weight_kn_m3": 78.5,
            "water_unit_weight_kn_m3": 9.8,
            "concrete_unit_weight_kn_m3": 25.0,
            "elastic_modulus_mpa": 206000.0,
            "linear_expansion_per_c": 0.000012,
            "temperature_rise_c": 25.0,
            "temperature_drop_c": 15.0,
        },
        "assumptions": [
            {"name": "wave_speed", "value": 1000, "unit": "m/s", "source": "指导书默认", "confirmed": True}
        ],
    }


def collect_issues(card: Dict) -> List[Dict[str, str]]:
    validator = load_validator()
    issues: List[Dict[str, str]] = []
    validator.validate_json_schema(card, issues)
    issues.extend(validator.validate(card))
    return issues


def assert_no_errors(name: str, issues: List[Dict[str, str]]) -> None:
    errors = [item for item in issues if item["level"] == "error"]
    if errors:
        raise AssertionError(f"{name}: expected no errors, got {errors}")


def assert_issue(name: str, issues: List[Dict[str, str]], path: str, text: str) -> None:
    for item in issues:
        if item["path"] == path and text in item["message"]:
            return
    raise AssertionError(f"{name}: expected issue at {path!r} containing {text!r}, got {issues}")


def main() -> int:
    cases = []

    card = valid_card()
    cases.append(("valid card", card, None))

    card = copy.deepcopy(valid_card())
    card["hydraulic"]["total_flow_m3s"] = 21.0
    cases.append(("flow ratio", card, ("hydraulic.total_flow_m3s", "整数倍")))

    card = copy.deepcopy(valid_card())
    card["materials"]["yield_strength_mpa"] = 300.0
    cases.append(("steel yield", card, ("materials.yield_strength_mpa", "Q345")))

    card = copy.deepcopy(valid_card())
    card["pipeline"]["nodes"][3]["chainage_m"] = 1.5
    cases.append(("node chainage", card, ("pipeline.nodes", "单调递增")))

    card = copy.deepcopy(valid_card())
    card["pipeline"]["sections"][0]["adopted_outer_diameter_m"] = 2.02
    cases.append(("outer diameter", card, ("pipeline.sections[B].adopted_outer_diameter_m", "差值超过")))

    for name, card, expected in cases:
        issues = collect_issues(card)
        if expected is None:
            assert_no_errors(name, issues)
        else:
            assert_issue(name, issues, expected[0], expected[1])

    print("Validator unit tests passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
