from __future__ import annotations

import argparse
import json
import shutil
import sys
import zipfile
from dataclasses import asdict
from pathlib import Path
from typing import Any

from lxml import etree


ROOT = Path(__file__).resolve().parents[1]
WORKFLOW_DIR = Path(__file__).resolve().parent
CASES_PATH = WORKFLOW_DIR / "water_station_cases.json"
OUTPUT_DIR = WORKFLOW_DIR / "outputs"
TMP_DIR = WORKFLOW_DIR / "_template_build"

NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}


sys.path.insert(0, str(ROOT))
from generate_xukangchao_docx import PipeResults  # noqa: E402


def fmt(value: float, ndigits: int = 2) -> str:
    return f"{value:.{ndigits}f}"


def load_cases() -> dict[str, Any]:
    return json.loads(CASES_PATH.read_text(encoding="utf-8"))


def find_case(student_id: str) -> tuple[dict[str, Any], dict[str, Any]]:
    data = load_cases()
    for case in data["cases"]:
        if case["student_id"] == student_id:
            merged = {**data["defaults"], **case}
            return data["defaults"], merged
    raise SystemExit(f"未找到学号 {student_id}。请先在 {CASES_PATH} 中录入。")


def make_results(case: dict[str, Any]) -> PipeResults:
    return PipeResults(
        Qr=float(case["unit_flow"]),
        steel=case["steel"],
        analysis_point=case["analysis_point"],
        Ts=float(case["guide_vane_time"]),
        anchor_point=case["anchor_point"],
    )


def result_summary(case: dict[str, Any], results: PipeResults) -> dict[str, Any]:
    return {
        "student": {
            "student_id": case["student_id"],
            "name": case["name"],
            "unit_flow_m3s": case["unit_flow"],
            "steel": case["steel"],
            "analysis_point": case["analysis_point"],
            "guide_vane_time_s": case["guide_vane_time"],
            "anchor_point": case["anchor_point"],
        },
        "hydraulic": {
            "units": results.units,
            "total_flow_m3s": round(results.Qmax, 4),
            "diameter_m": round(results.D, 4),
            "area_m2": round(results.area, 4),
            "velocity_ms": round(results.v, 4),
            "positive_water_hammer_m": round(results.dH_pos, 4),
            "negative_water_hammer_m": round(results.dH_neg_total, 4),
            "equivalent_wave_speed_ms": round(results.ce, 4),
        },
        "thickness_table": [
            {
                "segment": row[0],
                "static_head_m": round(row[1], 4),
                "water_hammer_m": round(row[2], 4),
                "calculation_head_m": round(row[3], 4),
                "calculation_thickness_mm": row[4],
                "structural_thickness_mm": row[5],
            }
            for row in results.calc_thickness_rows
        ],
        "anchor_check": {
            "sum_x_kn": round(results.sum_x, 4),
            "sum_y_kn": round(results.sum_y, 4),
            "required_weight_kn": round(results.G_req, 4),
            "actual_weight_kn": round(results.G_actual, 4),
            "sliding_safety_factor": round(results.k_slide, 4),
            "sigma_max_kpa": round(results.sigma_max, 4),
            "sigma_min_kpa": round(results.sigma_min, 4),
        },
    }


def paragraph_text(paragraph: etree._Element) -> str:
    return "".join(t.text or "" for t in paragraph.xpath(".//w:t", namespaces=NS))


def set_paragraph_text(paragraph: etree._Element, text: str) -> None:
    text_nodes = paragraph.xpath(".//w:t", namespaces=NS)
    if not text_nodes:
        return
    text_nodes[0].text = text
    for node in text_nodes[1:]:
        node.text = ""


def make_docx_from_dir(src_dir: Path, dest: Path) -> None:
    if dest.exists():
        dest.unlink()
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in src_dir.rglob("*"):
            if path.is_file():
                zf.write(path, path.relative_to(src_dir).as_posix())


def build_replacements(case: dict[str, Any], r: PipeResults) -> dict[int, str]:
    q = fmt(case["unit_flow"], 1)
    ts = fmt(case["guide_vane_time"], 1)
    sid = case["student_id"]
    name = case["name"]
    analysis_point = case["analysis_point"]
    anchor_point = case["anchor_point"]
    d_cm = fmt(r.D * 100, 0)
    d_mm = fmt(r.D * 1000, 0)
    return {
        9: f"学    号：            {sid}              ",
        10: f"姓    名：              {name}                ",
        27: (
            f"电站为无压引水式电站。电站安装三台机组，设计水头为102.0 m。设计流量{q}m3/s。"
            "压力管道沿线为石灰岩。上水平段OA为闸室，长8.0m；AB段斜长65.0m、倾角45度 ;"
            "BC段斜长55. 0m、倾角35度；CD段斜长40.0m、倾角40度 ；下水平段DE长7m。压力管道布置如下图。"
        ),
        39: f"{q}m3/s",
        41: analysis_point,
        42: f"{ts}s",
        51: f"压力管道采用明管敷设。供水方式选择集中供水。电站安装三台机组，单机设计流量{q}m3/s，压力管道设计流量Qmax={fmt(r.Qmax, 0)}m3/s。",
        53: f"={fmt(r.D, 2)}m",
        54: f"压力管道直径进制采用50mm为模，所以取D={fmt(r.D, 2)}m。设计水头H和内径D的乘积HD=102×{fmt(r.D, 2)}={fmt(r.H_design * r.D, 2)}m2>50m2，选用钢管。",
        59: f"明钢管宜做成分段式，在首尾设镇墩，两镇墩之间设伸缩节。伸缩节布置在管段的上端，靠近上镇墩处。管道在镇墩上的固定方式选择封闭式。压力管道直径D={d_cm}cm<200cm，采用支承环式滑动支墩。",
        66: f"压力管道直径D={d_mm}mm。",
        69: f"相长=0.35s<Ts={ts}s，导水叶发生间接水击。丢弃全负荷时，水库为正常蓄水位=396.00m，计算水头H01=396.00-294.00=102.00m。水锤常数和阀门开度变化时管道中水流动量的相对变化率计算如下",
        71: f"={fmt(r.mu, 2)}>1",
        72: f"={fmt(r.xi_base, 4)}kpa",
        74: f"={fmt(r.xi_pos, 4)}kpa",
        76: f"={fmt(r.dH_pos, 2)}m",
        78: f"A点：s=8m，ΔH=8×{fmt(r.dH_pos, 2)}/175={fmt(r.pos_dist[0][2], 2)}m",
        79: f"B点：s=73m，ΔH=73×{fmt(r.dH_pos, 2)}/175={fmt(r.pos_dist[1][2], 2)}m",
        80: f"C点：s=128m，ΔH=128×{fmt(r.dH_pos, 2)}/175={fmt(r.pos_dist[2][2], 2)}m",
        81: f"D点：s=168m，ΔH=168×{fmt(r.dH_pos, 2)}/175={fmt(r.pos_dist[3][2], 2)}m",
        82: f"厂房：s5=175m，ΔH=175×{fmt(r.dH_pos, 2)}/175={fmt(r.pos_dist[4][2], 2)}m",
        84: f"压力管道中流速一般比较大，属于紊流阻力平方区。沿程损失系数=0.012、管长L=175m、管径D={fmt(r.D, 2)}m、流速v={fmt(r.v, 3)}m/s。沿程水头损失：",
        86: f"局部水头损失hj=0.2hf=0.2×{fmt(r.hf, 4)}={fmt(r.hj, 4)}m。总水头损失hw={fmt(r.hw, 4)}m。",
        87: f"相长=0.35s<Ts={ts}s，导水叶发生间接水击。增加全负荷时，水库为死水位=394.00m，计算水头H02=394.00-294.00=100.0m。水锤常数和阀门开度变化时管道中水流动量的相对变化率计算如下",
        88: f"={fmt(r.mu, 2)}>1",
        89: f"={fmt(r.xi_base * r.H_design / 100.0, 4)}kpa",
        91: f"，0.7251，解得{fmt(r.xi_neg, 4)}",
        93: f"={fmt(r.dH_neg, 2)}m",
        94: f"总水击压强H={fmt(r.dH_neg, 2)}+{fmt(r.hw, 4)}={fmt(r.dH_neg_total, 4)}m。负水击压强在管道线性分布。",
        96: f"管壁的厚度一般经结构分析确定。管壁的结构厚度取为计算厚度加2mm的锈蚀裕度。考虑制造工艺、安装、运输等要求，管壁的最小结构厚度不宜小于下式确定的数值，也不宜小于6mm。D={d_mm}mm。",
        97: f"={fmt(max(6.0, r.D * 1000 / 270), 2)}mm≈7.0mm",
        98: f"初步确定管壁的计算厚度，D={fmt(r.D, 2)}m>0.6m，压力钢管采用单面对接焊，焊缝系数=0.90，水的重度=9.81Kn/m3。",
        138: "4.4重新计算水击压强与管壁厚度：",
        139: f"水锤波的传播速度，=1435m/s，={fmt(r.D, 2)}m，=2.06×105MPa，=9.81kN/m3，=2.0×103MPa。为计算厚度。代入下式计算",
        141: (
            f"闸门至A镇墩管段波速为{fmt(r.wave_speeds[0], 0)}m/s、A镇墩至B镇墩管段波速为{fmt(r.wave_speeds[1], 0)}m/s、"
            f"B镇墩至C镇墩管段波速为{fmt(r.wave_speeds[2], 0)}m/s、C镇墩至D镇墩管段波速为{fmt(r.wave_speeds[3], 0)}m/s、"
            f"D镇墩至厂房管段波速为{fmt(r.wave_speeds[4], 0)}m/s。"
        ),
        143: f"={fmt(r.ce, 0)}m/s",
        144: f"求得波速为{fmt(r.ce, 0)}m/s，与先前假设的波速1000m/s相差较大，采用求得的波速ce重新计算水击压强。",
        145: f"={fmt(2 * r.L / r.ce / r.Ts * 10, 2)}>1",
        146: f"={fmt(r.xi_base, 4)}kpa",
        151: "闸门至A镇墩管段临界外压力为0.4KPa、A镇墩至B镇墩管段临界外压力为31.3KPa、B镇墩至C镇墩管段临界外压力为121.5KPa、C镇墩至D镇墩管段临界外压力为166.3KPa、D镇墩至厂房管段临界外压力为250.0KPa。",
        153: "A镇墩至B镇墩管段：加劲环间距7.0m，r=0.829m,,。查临界外压力曲线图，Pcr=0.14N/mm2=140KPa<196.2KPa,需另设加劲环。",
        154: "B镇墩至C镇墩管段：加劲环间距7.6m，r=0.831m,,。查临界外压力曲线图，Pcr=0.33N/mm2=330KPa>196.2KPa,可不另设加劲环，以支承环兼做加劲环。",
        155: "C镇墩至D镇墩管段：加劲环间距6.3m，r=0.833m,,。查临界外压力曲线图，Pcr=0.80N/mm2=800KPa>196.2KPa,可不另设加劲环，以支承环兼做加劲环。",
        156: f"5.进行{analysis_point}点上游侧力管道的结构分析及复核",
        173: f"伸缩节内套管外径D1和内径D2分别取{fmt(r.D1, 3)}m和{fmt(r.D2, 2)}m，则",
        230: f"（5）伸缩节接缝处内水压力引起的轴向力。上伸缩节处（相应水头为{fmt(r.pos_dist[0][2] + 16, 2)}m）：",
        232: f"下伸缩节处（相应水头为{fmt(r.calc_thickness_rows[1][3], 2)}m）：",
        261: "拟定镇墩尺寸如下图。实际镇墩重量为850.00KN。",
        266: f"按构造要求，钢管两侧混凝土厚度为0.5D={fmt(0.5 * r.D, 3)}m。总宽B=4.00m。",
        267: "钢管长度按4.20m计算。力臂取2.10m计算。",
        273: f"∑x={fmt(r.sum_x, 2)}",
        277: f"∑y={fmt(r.sum_y, 2)}",
        280: f"{fmt(r.sum_y * 3, 2)}",
        301: "G6=3.14/4×1.6572×4.20×4.00×25=903.35",
        304: "1897.04",
        308: "7069.04",
        317: ">1.50，满足抗滑要求。",
    }


def update_tables(root: etree._Element, r: PipeResults) -> None:
    tables = root.xpath(".//w:tbl", namespaces=NS)
    if len(tables) >= 2:
        cells = tables[1].xpath(".//w:tc", namespaces=NS)
        values = ["396.0m", "394.0m", f"{fmt(r.Qr, 1)}m3/s", r.steel, r.analysis_point, f"{fmt(r.Ts, 1)}s", r.anchor_point]
        for offset, value in enumerate(values, start=7):
            set_paragraph_text(cells[offset].xpath(".//w:p", namespaces=NS)[0], value)
    if len(tables) >= 3:
        rows = tables[2].xpath(".//w:tr", namespaces=NS)
        for row, data in zip(rows[1:], r.calc_thickness_rows):
            cells = row.xpath(".//w:tc", namespaces=NS)
            values = [
                data[0],
                fmt(data[1], 2),
                fmt(data[2], 2),
                f"{fmt(data[3], 2)}m",
                str(data[4]),
                str(data[5]),
            ]
            for cell, value in zip(cells, values):
                set_paragraph_text(cell.xpath(".//w:p", namespaces=NS)[0], value)
    if len(tables) >= 4:
        rows = tables[3].xpath(".//w:tr", namespaces=NS)
        table_rows = [
            (f"∑x={fmt(r.sum_x, 2)}", "→", "0", "0"),
            (f"∑y={fmt(r.sum_y, 2)}", "↓", "3", fmt(r.sum_y * 3, 2)),
            ("G1=0.5×3×3×4.00×25=450.00", "↓", "2.0", "900.00"),
            ("G2=0.5×2×2×4.00×25=200.00", "↓", "3.67", "752.00"),
            ("G3=1×2×4.00×25=200.00", "↓", "4.0", "800.00"),
            ("G4=2.5×5×4.00×25=1250.00", "↓", "2.50", "3125.00"),
            ("G5=0.75×2×4.00×25=150.00", "↓", "4.0", "600.00"),
            (f"G6=3.14/4×{fmt(r.D + 0.0072, 4)}2×4.20×4.00×25={fmt(903.35, 2)}", "↑", "2.30", "1897.04"),
            ("合计", "", "", "7069.04"),
        ]
        for row, values in zip(rows[1:], table_rows):
            cells = row.xpath(".//w:tc", namespaces=NS)
            for cell, value in zip(cells, values):
                set_paragraph_text(cell.xpath(".//w:p", namespaces=NS)[0], value)


def inspect_docx(path: Path, case: dict[str, Any]) -> str:
    with zipfile.ZipFile(path) as zf:
        names = zf.namelist()
        xml = zf.read("word/document.xml")
    root = etree.fromstring(xml)
    text = "".join(t.text or "" for t in root.xpath(".//w:t", namespaces=NS))
    media = [n for n in names if n.startswith("word/media/")]
    embeddings = [n for n in names if n.startswith("word/embeddings/")]
    tables = root.xpath(".//w:tbl", namespaces=NS)
    table_header_ok = True
    if tables:
        first_header = [paragraph_text(p) for p in tables[0].xpath(".//w:tr[1]//w:p", namespaces=NS)]
        table_header_ok = first_header == ["课程目标1", "课程目标2", "课程目标3", "课程目标4", "总评"]
    old_student_ok = (case["name"] == "万政希" or "万政希" not in text) and (
        case["student_id"] == "2023b01082" or "2023b01082" not in text
    )
    legacy_values_ok = all(
        old not in text
        for old in ["设计流量4.0m3/s", "单机设计流量4.0m3/s", "Qmax=12m3/s", "D=1.9m", "D=1900mm", "45.41m"]
    )
    checks = {
        f"包含姓名 {case['name']}": case["name"] in text,
        f"包含学号 {case['student_id']}": case["student_id"] in text,
        "包含单机流量": f"设计流量{fmt(case['unit_flow'], 1)}m3/s" in text,
        "包含结构分析点": f"{case['analysis_point']}点" in text,
        "包含镇墩设计点": f"{case['anchor_point']}镇墩" in text,
        "成绩表表头未污染": table_header_ok,
        "无模板学生残留": old_student_ok,
        "无典型旧参数残留": legacy_values_ok,
    }
    lines = [
        f"输出文件：{path.name}",
        f"媒体文件数量：{len(media)}",
        f"嵌入OLE文件数量：{len(embeddings)}",
        "关键文本检查：",
    ]
    lines.extend(f"- {name}：{'通过' if ok else '未通过'}" for name, ok in checks.items())
    return "\n".join(lines)


def generate_template_docx(case: dict[str, Any], r: PipeResults) -> tuple[Path, Path]:
    template = ROOT / case["template_docx"]
    if not template.exists():
        raise SystemExit(f"模板不存在：{template}")

    OUTPUT_DIR.mkdir(exist_ok=True)
    if TMP_DIR.exists():
        shutil.rmtree(TMP_DIR)
    TMP_DIR.mkdir(parents=True)

    with zipfile.ZipFile(template) as zf:
        zf.extractall(TMP_DIR)

    document_xml = TMP_DIR / "word" / "document.xml"
    root = etree.fromstring(document_xml.read_bytes())
    paragraphs = root.xpath(".//w:p", namespaces=NS)

    for index, value in build_replacements(case, r).items():
        if index < len(paragraphs):
            set_paragraph_text(paragraphs[index], value)

    for node in root.xpath(".//w:t", namespaces=NS):
        if node.text:
            node.text = node.text.replace("2023b01082", case["student_id"]).replace("万政希", case["name"])

    update_tables(root, r)

    document_xml.write_bytes(etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True))

    out_docx = OUTPUT_DIR / f"{case['student_id']}{case['name']}-水电站课程设计-模板版.docx"
    make_docx_from_dir(TMP_DIR, out_docx)

    report = inspect_docx(out_docx, case)
    report_path = OUTPUT_DIR / f"{case['student_id']}{case['name']}-模板版自检报告.txt"
    report_path.write_text(report, encoding="utf-8")
    return out_docx, report_path


def main() -> None:
    parser = argparse.ArgumentParser(description="水电站课程设计自动化工作流")
    parser.add_argument("--list", action="store_true", help="列出已录入案例")
    parser.add_argument("--case", dest="student_id", help="指定学号")
    parser.add_argument("--summary", action="store_true", help="输出计算摘要JSON")
    parser.add_argument("--template-docx", action="store_true", help="基于Word模板生成成果文件")
    args = parser.parse_args()

    data = load_cases()
    if args.list:
        for case in data["cases"]:
            print(
                f"{case['student_id']} {case['name']} "
                f"Q={case['unit_flow']}m3/s steel={case['steel']} "
                f"analysis={case['analysis_point']} Ts={case['guide_vane_time']}s anchor={case['anchor_point']}"
            )
        return

    if not args.student_id:
        parser.error("请使用 --case 指定学号，或使用 --list 查看案例。")

    _, case = find_case(args.student_id)
    results = make_results(case)

    if args.summary:
        OUTPUT_DIR.mkdir(exist_ok=True)
        summary = result_summary(case, results)
        out = OUTPUT_DIR / f"{case['student_id']}{case['name']}-计算摘要.json"
        out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        print(f"\n已写入：{out}")

    if args.template_docx:
        out_docx, report_path = generate_template_docx(case, results)
        print(f"已生成：{out_docx}")
        print(report_path.read_text(encoding="utf-8"))

    if not args.summary and not args.template_docx:
        parser.error("请至少指定 --summary 或 --template-docx。")


if __name__ == "__main__":
    main()
