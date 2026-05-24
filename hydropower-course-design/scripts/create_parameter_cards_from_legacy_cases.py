"""Create parameter cards from the older 03_工作流/water_station_cases.json format.

This is a bridge script. It does not replace a real grouping sheet parser and it
does not certify the engineering assumptions. Its job is to move known case data
into the newer parameter-card contract so the validator and future calculation
engine can become the project source of truth.
"""

from __future__ import annotations

import argparse
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_LEGACY_CASES = PROJECT_ROOT / "03_工作流" / "water_station_cases.json"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "02_分组数据"

SEGMENTS = [
    ("OA", 8.0, 0.0),
    ("AB", 65.0, 45.0),
    ("BC", 55.0, 35.0),
    ("CD", 40.0, 40.0),
    ("DE", 7.0, 0.0),
]
NODE_CHAINAGES = [
    ("O", 0.0, 0.0),
    ("A", 8.0, 16.00),
    ("B", 73.0, 61.96),
    ("C", 128.0, 93.51),
    ("D", 168.0, 119.22),
    ("E", 175.0, 119.22),
]
STEEL_YIELD_MPA = {"Q235": 235.0, "Q345": 345.0, "16MN": 345.0}


def round_to_50mm(value_m: float) -> float:
    return round(value_m / 0.05) * 0.05


def water_hammer_and_thickness(unit_flow: float, guide_vane_time: float, steel: str) -> dict[str, Any]:
    units = 3
    total_flow = unit_flow * units
    design_head = 102.0
    length = 175.0
    gamma_w = 9.81
    weld_efficiency = 0.90
    yield_strength = STEEL_YIELD_MPA.get(steel.upper(), 235.0)
    allowable = 0.85 * 0.55 * yield_strength

    economic_diameter = math.sqrt(4 * total_flow / (math.pi * 4.2))
    diameter = round_to_50mm(economic_diameter)
    area = math.pi * diameter**2 / 4
    velocity = total_flow / area
    xi_base = length * velocity / (gamma_w * design_head * guide_vane_time)
    xi_pos = 1.2 * xi_base
    positive_hammer = xi_pos * design_head
    hf = 0.012 * (length / diameter) * velocity**2 / (2 * gamma_w)
    hj = 0.2 * hf
    head_loss = hf + hj

    rows = []
    for segment, static_head, chainage in [
        ("闸门至A", 16.00, 8.0),
        ("A至B", 61.96, 73.0),
        ("B至C", 93.51, 128.0),
        ("C至D", 119.22, 168.0),
        ("D至厂房", 119.22, 175.0),
    ]:
        water_hammer = positive_hammer * chainage / length
        control_head = static_head + water_hammer
        thickness = gamma_w * control_head * diameter * 1000 / (2 * weld_efficiency * allowable * 1000)
        thickness_calc = math.ceil(thickness)
        thickness_adopted = max(thickness_calc + 2, 6)
        rows.append(
            {
                "name": segment,
                "thickness_calc_mm": float(thickness_calc),
                "thickness_adopted_mm": float(thickness_adopted),
                "adopted_outer_diameter_m": round(diameter + 2 * thickness_adopted / 1000, 3),
            }
        )

    return {
        "total_flow": total_flow,
        "economic_diameter": economic_diameter,
        "adopted_diameter": diameter,
        "velocity": velocity,
        "water_flow_inertia_time": length * velocity / (gamma_w * design_head),
        "head_loss": head_loss,
        "yield_strength": yield_strength,
        "allowable_stress": allowable,
        "sections": rows,
    }


def build_card(case: dict[str, Any], group_serial: str) -> dict[str, Any]:
    steel = str(case["steel"])
    unit_flow = float(case["unit_flow"])
    guide_vane_time = float(case["guide_vane_time"])
    derived = water_hammer_and_thickness(unit_flow, guide_vane_time, steel)
    upstream_level = 396.0
    tailwater_level = 294.0

    return {
        "meta": {
            "version": "0.1.0-legacy-bridge",
            "revised_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        },
        "student": {
            "name": case["name"],
            "student_id": case["student_id"],
            "group_serial": group_serial,
        },
        "hydraulic": {
            "unit_flow_m3s": unit_flow,
            "total_flow_m3s": derived["total_flow"],
            "economic_diameter_m": round(derived["economic_diameter"], 4),
            "gross_head_m": 102.0,
            "rated_head_m": 102.0,
            "design_head_basis": "gross",
            "design_head_basis_note": "任务书给定设计水头 102.0 m；本桥接卡暂按毛水头和额定水头相同处理，后续以指导书核对。",
            "head_loss_m": round(derived["head_loss"], 4),
            "water_flow_inertia_time_s": round(derived["water_flow_inertia_time"], 4),
            "guide_vane_closing_time_s": guide_vane_time,
            "water_hammer_wave_speed_ms": 1000.0,
            "wave_speed_source": "adopted",
            "wave_speed_note": "指导书简化水击计算阶段采用 1000 m/s；后续复算波速应写入计算结果 JSON。",
        },
        "site": {
            "upstream_water_level_m": upstream_level,
            "tailwater_level_m": tailwater_level,
            "powerhouse_floor_elevation_m": tailwater_level,
            "anchor_pier_foundation_elevation_m": tailwater_level,
            "foundation_allowable_bearing_mpa": 0.2,
            "foundation_friction_coefficient": 0.7,
        },
        "pipeline": {
            "adopted_diameter_m": round(derived["adopted_diameter"], 3),
            "stress_analysis_section": f"{case['analysis_point']}点上游侧",
            "stress_analysis_section_note": "由旧分组字段 analysis_point 迁移，需结合任务书确认具体控制管段。",
            "anchor_pier_no": str(case["anchor_point"]),
            "supports": {
                "anchor_pier_spacing_m": 65.0,
                "saddle_support_spacing_m": {"B": 7.0, "C": 7.6, "D": 6.3}.get(str(case["analysis_point"]), 6.3),
                "expansion_joint_positions": [10.0, 75.0, 130.0],
            },
            "segments": [
                {"name": name, "length_m": length, "angle_deg": angle}
                for name, length, angle in SEGMENTS
            ],
            "nodes": [
                {
                    "name": name,
                    "chainage_m": chainage,
                    "elevation_m": round(upstream_level - static_head, 3),
                    "static_head_m": static_head,
                }
                for name, chainage, static_head in NODE_CHAINAGES
            ],
            "sections": derived["sections"],
        },
        "materials": {
            "steel_grade": steel,
            "yield_strength_mpa": derived["yield_strength"],
            "allowable_stress_mpa": round(derived["allowable_stress"], 2),
            "weld_efficiency": 0.9,
            "corrosion_allowance_mm": 2.0,
            "steel_unit_weight_kn_m3": 78.5,
            "water_unit_weight_kn_m3": 9.81,
            "concrete_unit_weight_kn_m3": 25.0,
            "elastic_modulus_mpa": 206000.0,
            "linear_expansion_per_c": 0.000012,
            "temperature_rise_c": 25.0,
            "temperature_drop_c": 15.0,
        },
        "assumptions": [
            {
                "name": "legacy_bridge_card",
                "value": "从 03_工作流/water_station_cases.json 自动迁移生成，部分工程参数需继续核对。",
                "unit": "",
                "source": "旧工作流 + 当前指导书摘要",
                "confirmed": False,
            },
            {
                "name": "foundation_allowable_bearing_mpa",
                "value": 0.2,
                "unit": "MPa",
                "source": "桥接脚本临时取值，需由任务书、地基资料或老师要求确认",
                "confirmed": False,
            },
        ],
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create new parameter cards from legacy water_station_cases.json.")
    parser.add_argument("--legacy", type=Path, default=DEFAULT_LEGACY_CASES, help="legacy cases JSON path")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUTPUT_DIR, help="output directory for parameter cards")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    data = json.loads(args.legacy.read_text(encoding="utf-8"))
    args.out.mkdir(parents=True, exist_ok=True)

    for index, case in enumerate(data.get("cases", []), start=1):
        card = build_card(case, str(index))
        out_path = args.out / f"{case['student_id']}{case['name']}_parameter_card.json"
        out_path.write_text(json.dumps(card, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(out_path)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

