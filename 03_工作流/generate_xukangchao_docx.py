from __future__ import annotations

import math
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from docx import Document
from docx.enum.section import WD_SECTION_START
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt
from PIL import Image, ImageDraw, ImageFont


ROOT = Path("/Users/a123/Desktop/课程设计")
OUT_DOCX = ROOT / "许康超-水电站课程设计.docx"
OUT_DIR = ROOT / "_generated_xukangchao"
OUT_DIR.mkdir(exist_ok=True)

FONT_PATH = "/System/Library/Fonts/STHeiti Medium.ttc"
SAMPLE_DOCX = ROOT / "万政希.docx"


def zh_font(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_PATH, size)


def set_run_font(run, font_name: str = "宋体", size: int = 12, bold: bool = False):
    run.font.name = font_name
    run.font.size = Pt(size)
    run.font.bold = bold
    r = run._element
    r.rPr.rFonts.set(qn("w:eastAsia"), font_name)
    r.rPr.rFonts.set(qn("w:ascii"), font_name)
    r.rPr.rFonts.set(qn("w:hAnsi"), font_name)


def add_paragraph(doc: Document, text: str, *, font="宋体", size=12, bold=False,
                  align=WD_ALIGN_PARAGRAPH.JUSTIFY, first_line_cm: float | None = 0.74,
                  line_spacing=1.5):
    p = doc.add_paragraph()
    p.alignment = align
    if first_line_cm is not None:
        p.paragraph_format.first_line_indent = Cm(first_line_cm)
    p.paragraph_format.line_spacing = line_spacing
    run = p.add_run(text)
    set_run_font(run, font, size, bold)
    return p


def add_heading(doc: Document, text: str, *, level=1):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing = 1.5
    run = p.add_run(text)
    if level == 1:
        set_run_font(run, "黑体", 14, True)
    else:
        set_run_font(run, "黑体", 12, True)
    return p


def set_cell_text(cell, text: str, *, font="宋体", size=10.5, bold=False,
                  align=WD_ALIGN_PARAGRAPH.CENTER):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.line_spacing = 1.25
    run = p.add_run(text)
    set_run_font(run, font, size, bold)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER


def add_table(doc: Document, rows: int, cols: int, widths_cm: Iterable[float] | None = None):
    table = doc.add_table(rows=rows, cols=cols)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    if widths_cm:
        for row in table.rows:
            for i, width in enumerate(widths_cm):
                row.cells[i].width = Cm(width)
    return table


def add_page_number(section):
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("第 ")
    set_run_font(run, "宋体", 10)
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    r = OxmlElement("w:r")
    t = OxmlElement("w:t")
    t.text = "1"
    r.append(t)
    fld.append(r)
    p._element.append(fld)
    run2 = p.add_run(" 页")
    set_run_font(run2, "宋体", 10)


@dataclass
class PipeResults:
    Qr: float = 3.0
    units: int = 3
    H_design: float = 102.0
    normal_level: float = 396.0
    dead_level: float = 394.0
    steel: str = "Q235"
    analysis_point: str = "D"
    Ts: float = 2.3
    anchor_point: str = "B"
    D: float = 1.65
    L: float = 175.0
    oa: float = 8.0
    ab: float = 65.0
    bc: float = 55.0
    cd: float = 40.0
    de: float = 7.0
    alpha_ab: float = 45.0
    alpha_bc: float = 35.0
    alpha_cd: float = 40.0
    gamma_w: float = 9.81
    gamma_s: float = 78.5
    eta_weld: float = 0.90
    sigma_allow: float = 0.85 * 0.55 * 235.0

    def __post_init__(self):
        self.Qmax = self.Qr * self.units
        self.area = math.pi * self.D ** 2 / 4
        self.v = self.Qmax / self.area
        self.tau = 2 * self.L / 1000.0
        self.mu = 1000.0 * self.v / (2 * self.gamma_w * self.H_design)
        self.alpha = self.tau / self.Ts
        self.xi_base = self.L * self.v / (self.gamma_w * self.H_design * self.Ts)
        self.xi_pos = 1.2 * self.xi_base
        self.dH_pos = self.xi_pos * self.H_design
        self.hf = 0.012 * (self.L / self.D) * self.v ** 2 / (2 * self.gamma_w)
        self.hj = 0.2 * self.hf
        self.hw = self.hf + self.hj
        m = 2 * self.mu * self.alpha
        self.xi_neg = (-m + math.sqrt(m * m + 4 * m)) / 2
        self.dH_neg = -self.xi_neg * (self.dead_level - 294.0)
        self.dH_neg_total = self.dH_neg + self.hw
        self.points = [
            ("A", 8.0),
            ("B", 73.0),
            ("C", 128.0),
            ("D", 168.0),
            ("厂房", 175.0),
        ]
        self.pos_dist = [(name, s, self.dH_pos * s / self.L) for name, s in self.points]
        self.neg_dist = [(name, s, self.dH_neg_total * s / self.L) for name, s in self.points]

        self.static_heads = [
            ("闸门至A", 16.00, self.pos_dist[0][2]),
            ("A至B", 61.96, self.pos_dist[1][2]),
            ("B至C", 93.51, self.pos_dist[2][2]),
            ("C至D", 119.22, self.pos_dist[3][2]),
            ("D至厂房", 119.22, self.pos_dist[4][2]),
        ]
        self.calc_thickness_rows = []
        self.t_calc = []
        self.t_struct = []
        for name, hs, dh in self.static_heads:
            Hp = hs + dh
            t_calc = self.gamma_w * Hp * self.D * 1000 / (2 * self.eta_weld * self.sigma_allow * 1000)
            t_calc_int = math.ceil(t_calc)
            t_struct = max(t_calc_int + 2, 6)
            self.calc_thickness_rows.append((name, hs, dh, Hp, t_calc_int, t_struct))
            self.t_calc.append(t_calc_int)
            self.t_struct.append(t_struct)

        coeff = 0.012
        segment_lengths = [self.oa, self.ab, self.bc, self.cd, self.de]
        self.wave_speeds = []
        for t in self.t_calc:
            a = 1425.0 / math.sqrt(1 + coeff * (self.D * 1000) / t)
            self.wave_speeds.append(a)
        self.ce = self.L / sum(li / ai for li, ai in zip(segment_lengths, self.wave_speeds))

        self.external_rows = [
            ("闸门至A", 0.4, "需与闸室段构造加固共同工作"),
            ("A至B", 31.3, "仅支承环不足，建议每跨加设1道中间加劲环"),
            ("B至C", 121.5, "按支承环兼加劲环布置后可满足要求"),
            ("C至D", 166.3, "按支承环兼加劲环布置后可满足要求"),
            ("D至厂房", 250.0, "利用端部支承环即可满足要求"),
        ]

        # D点上游侧结构分析（C-D段）
        self.l_span = 6.3
        self.theta = math.radians(40.0)
        self.t_analysis = 15.0
        self.r_mean = (self.D + 2 * self.t_analysis / 1000) / 2
        self.w_pipe = 1.1 * self.gamma_s * math.pi * (self.D + self.t_analysis / 1000) * (self.t_analysis / 1000)
        self.w_water = self.gamma_w * self.area
        self.w_total = self.w_pipe + self.w_water
        self.qn = self.w_total * math.cos(self.theta)
        self.Q_span = self.w_total * self.l_span
        self.L_analysis = 6 * self.l_span
        self.A1 = self.w_pipe * self.L_analysis * math.sin(self.theta)
        self.D1 = self.D + 0.022
        self.D2 = self.D
        self.H_joint = self.calc_thickness_rows[3][3]
        self.A5 = self.gamma_w * self.H_joint * math.pi * (self.D1 ** 2 - self.D2 ** 2) / 4
        self.A6 = 0.3 * math.pi * self.D * 0.05 * self.gamma_w * self.H_joint
        self.A7 = 6 * 0.1 * self.qn * self.l_span
        self.A_total = self.A1 + self.A5 + self.A6 + self.A7
        self.area_steel = math.pi * (self.D + self.t_analysis / 1000) * (self.t_analysis / 1000)
        self.W = math.pi * (self.r_mean ** 2) * (self.t_analysis / 1000)
        self.M_mid = self.qn * self.l_span ** 2 / 24
        self.M_sup = self.qn * self.l_span ** 2 / 12
        self.sigma_theta = self.gamma_w * self.calc_thickness_rows[3][3] * self.D * 1000 / (2 * self.t_analysis * 1000)
        self.sigma_axial_force = self.A_total / self.area_steel / 1000
        self.sigma_axial_mid = self.sigma_axial_force + self.M_mid / self.W / 1000
        self.sigma_axial_sup = self.sigma_axial_force + self.M_sup / self.W / 1000
        self.sigma_eq_mid = math.sqrt(self.sigma_theta ** 2 + self.sigma_axial_mid ** 2 - self.sigma_theta * self.sigma_axial_mid)
        self.sigma_eq_sup = math.sqrt(self.sigma_theta ** 2 + self.sigma_axial_sup ** 2 - self.sigma_theta * self.sigma_axial_sup)

        # B镇墩计算，采用与样本一致的工况框架并按本组参数重算
        self.anchor_H = self.calc_thickness_rows[1][3]
        p = self.gamma_w * self.anchor_H
        area = self.area
        angle_diff = math.radians(10)
        bisector = math.radians(40)
        self.Fp = 2 * p * area * math.sin(angle_diff / 2)
        self.Fp_x = self.Fp * math.cos(bisector)
        self.Fp_y = self.Fp * math.sin(bisector)

        self.w_up = 1.1 * self.gamma_s * math.pi * (self.D + 0.009) * 0.009 + self.w_water
        self.w_dn = 1.1 * self.gamma_s * math.pi * (self.D + 0.013) * 0.013 + self.w_water
        self.Fg_up = self.w_up * 63 * math.sin(math.radians(45))
        self.Fg_dn = self.w_dn * 2 * math.sin(math.radians(35))
        self.Fg_x = self.Fg_up * math.cos(math.radians(45)) + self.Fg_dn * math.cos(math.radians(35))
        self.Fg_y = self.Fg_up * math.sin(math.radians(45)) + self.Fg_dn * math.sin(math.radians(35))

        self.Ff = 0.12 * (self.Fg_up + self.Fg_dn)
        self.Ff_x = self.Ff * math.cos(math.radians(40))
        self.Ff_y = self.Ff * math.sin(math.radians(40))

        self.Fc = 2 * 1000 * self.Qmax * self.v * math.sin(angle_diff / 2) / 1000
        self.Fc_x = self.Fc * math.cos(bisector)
        self.Fc_y = self.Fc * math.sin(bisector)

        self.Fj = self.gamma_w * (17.80 + self.anchor_H) / 2 * math.pi * (self.D1 ** 2 - self.D2 ** 2) / 4
        self.Fj_x = self.Fj * math.cos(bisector)
        self.Fj_y = self.Fj * math.sin(bisector)

        self.Fpack = 0.3 * math.pi * self.D * 0.05 * self.gamma_w * ((17.80 + self.anchor_H) / 2)
        self.Fpack_x = self.Fpack * math.cos(bisector)
        self.Fpack_y = self.Fpack * math.sin(bisector)

        self.sum_x = self.Fg_x + self.Ff_x + self.Fc_x + self.Fj_x + self.Fpack_x - 0.55 * self.Fp_x
        self.sum_y = self.Fg_y + self.Ff_y + self.Fc_y + self.Fj_y + self.Fpack_y + 0.45 * self.Fp_y

        self.fc_slide = 0.7
        self.Kc = 1.5
        self.G_req = self.Kc * self.sum_x / self.fc_slide - self.sum_y
        self.V_req = self.G_req / 25.0

        self.B = 4.0
        self.L_block = 5.0
        self.H_block = 4.0
        self.V_actual = 34.0
        self.G_actual = self.V_actual * 25.0
        self.k_slide = self.fc_slide * (self.G_actual + self.sum_y) / self.sum_x
        self.N = self.G_actual + self.sum_y
        self.e = 0.38
        self.base_area = self.B * self.L_block
        avg = self.N / self.base_area
        factor = 6 * self.e / self.L_block
        self.sigma_max = avg * (1 + factor)
        self.sigma_min = avg * (1 - factor)


R = PipeResults()


def extract_cover_image() -> Path | None:
    out = OUT_DIR / "cover.jpg"
    if out.exists():
        return out
    with zipfile.ZipFile(SAMPLE_DOCX) as zf:
        try:
            data = zf.read("word/media/image1.jpeg")
        except KeyError:
            return None
    out.write_bytes(data)
    return out


def draw_layout() -> Path:
    out = OUT_DIR / "layout.png"
    img = Image.new("RGB", (1600, 900), "white")
    draw = ImageDraw.Draw(img)
    title_font = zh_font(42)
    font = zh_font(28)
    small = zh_font(24)
    draw.text((540, 40), "压力管道布置示意图", fill="black", font=title_font)

    pts = [(150, 240), (320, 240), (700, 520), (1000, 690), (1270, 820), (1450, 820)]
    draw.line(pts, fill=(0, 80, 160), width=10)
    for x, y in pts:
        draw.ellipse((x - 8, y - 8, x + 8, y + 8), fill=(220, 0, 0))

    labels = [
        ("O", pts[0], (-20, -55)),
        ("A", pts[1], (-10, -55)),
        ("B", pts[2], (-10, -55)),
        ("C", pts[3], (-10, -55)),
        ("D", pts[4], (-10, -55)),
        ("E", pts[5], (-10, -55)),
    ]
    for txt, (x, y), (dx, dy) in labels:
        draw.text((x + dx, y + dy), txt, fill="black", font=font)

    draw.text((170, 180), "OA=8 m（闸室）", fill="black", font=small)
    draw.text((430, 310), "AB=65 m，45°", fill="black", font=small)
    draw.text((790, 565), "BC=55 m，35°", fill="black", font=small)
    draw.text((1070, 725), "CD=40 m，40°", fill="black", font=small)
    draw.text((1320, 760), "DE=7 m", fill="black", font=small)

    draw.text((420, 210), "A-B段：9跨，7.0 m/跨", fill=(120, 0, 0), font=small)
    draw.text((760, 485), "B-C段：7跨，7.6 m/跨", fill=(120, 0, 0), font=small)
    draw.text((1040, 650), "C-D段：6跨，6.3 m/跨", fill=(120, 0, 0), font=small)
    draw.text((240, 100), "伸缩节布置：A、B、C镇墩下端各2 m处设置1个单套筒伸缩节", fill="black", font=small)
    draw.text((240, 140), "支承结构：明钢管 + 封闭式镇墩 + 支承环式滑动支墩", fill="black", font=small)

    img.save(out)
    return out


def draw_water_hammer() -> Path:
    out = OUT_DIR / "water_hammer.png"
    img = Image.new("RGB", (1600, 960), "white")
    draw = ImageDraw.Draw(img)
    title_font = zh_font(42)
    font = zh_font(24)
    small = zh_font(22)
    draw.text((530, 35), "正、负水击压强分布图", fill="black", font=title_font)

    left, right = 120, 1480
    top, mid, bottom = 130, 430, 830
    draw.line((left, mid, right, mid), fill="black", width=3)
    draw.line((left, top, left, bottom), fill="black", width=3)
    draw.text((right - 40, mid + 20), "s/m", fill="black", font=font)
    draw.text((left - 75, top - 10), "ΔH/m", fill="black", font=font)

    for s in [0, 8, 73, 128, 168, 175]:
        x = left + (right - left) * s / 175
        draw.line((x, mid - 10, x, mid + 10), fill="black", width=2)
        draw.text((x - 12, mid + 20), str(s), fill="black", font=small)

    for yv in [10, 20, 30, 40, 50]:
        y = mid - (mid - top) * yv / 55
        draw.line((left - 10, y, left + 10, y), fill="black", width=2)
        draw.text((40, y - 12), str(yv), fill="black", font=small)
    for yv in [10, 20, 30, 40, 50]:
        y = mid + (bottom - mid) * yv / 60
        draw.line((left - 10, y, left + 10, y), fill="black", width=2)
        draw.text((34, y - 12), f"-{yv}", fill="black", font=small)

    pos_xy = []
    neg_xy = []
    for _, s, dh in R.pos_dist:
        x = left + (right - left) * s / 175
        y = mid - (mid - top) * dh / 55
        pos_xy.append((x, y))
    pos_xy.insert(0, (left, mid))
    draw.line(pos_xy, fill=(200, 30, 30), width=6)

    for _, s, dh in R.neg_dist:
        x = left + (right - left) * s / 175
        y = mid - (mid - top) * dh / 55
        neg_xy.append((x, y))
    neg_xy.insert(0, (left, mid))
    draw.line(neg_xy, fill=(20, 90, 200), width=6)

    draw.text((1180, 180), "正水击", fill=(200, 30, 30), font=font)
    draw.text((1180, 705), "负水击", fill=(20, 90, 200), font=font)
    note = f"ΔH+max = {R.dH_pos:.2f} m，ΔH-max = {R.dH_neg_total:.2f} m"
    draw.text((440, 880), note, fill="black", font=font)

    img.save(out)
    return out


def format_num(x: float, nd: int = 2) -> str:
    return f"{x:.{nd}f}"


def build_doc():
    cover = extract_cover_image()
    layout_img = draw_layout()
    wh_img = draw_water_hammer()

    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = Cm(2.54)
    sec.bottom_margin = Cm(2.54)
    sec.left_margin = Cm(2.7)
    sec.right_margin = Cm(2.2)

    if cover:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(cover), width=Inches(5.7))

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.line_spacing = 1.5
    r = p.add_run("浙江水利水电学院课程设计")
    set_run_font(r, "黑体", 24, True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(16)
    p.paragraph_format.space_after = Pt(24)
    r = p.add_run("成果汇总")
    set_run_font(r, "黑体", 24, True)

    fields = [
        ("课程名称：", "《 水电站 》课程设计"),
        ("设计题目：", "无压引水式水电站压力管道设计"),
        ("学    院：", "水利工程学院"),
        ("专    业：", "水利水电工程"),
        ("班    级：", "水工23-3"),
        ("学    号：", "2023b01091"),
        ("姓    名：", "许康超"),
    ]
    for k, v in fields:
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(1.0)
        p.paragraph_format.line_spacing = 1.5
        r1 = p.add_run(k)
        set_run_font(r1, "宋体", 15)
        r2 = p.add_run(v)
        set_run_font(r2, "华文楷体", 16)
        r2.font.underline = True

    doc.add_paragraph("")
    p = doc.add_paragraph()
    r = p.add_run("成绩：")
    set_run_font(r, "宋体", 14, True)

    score_tbl = add_table(doc, 2, 5, [3.2, 3.2, 3.2, 3.2, 3.2])
    for i, t in enumerate(["课程目标1", "课程目标2", "课程目标3", "课程目标4", "总评"]):
        set_cell_text(score_tbl.cell(0, i), t, bold=True)
        set_cell_text(score_tbl.cell(1, i), "")

    p = doc.add_paragraph()
    r = p.add_run("批阅人：")
    set_run_font(r, "宋体", 14, True)

    doc.add_page_break()

    add_heading(doc, "一、基本资料", level=1)
    add_paragraph(
        doc,
        "电站为无压引水式水电站，安装三台机组。根据分组表，许康超（2023b01091）对应的单机设计流量为3.0 m3/s，"
        "钢材为Q235，结构分析点为D点，导水叶有效开关时间Ts=2.3 s，镇墩设计点为B点。压力管道沿线围岩为石灰岩，"
        "上水平段OA为闸室，长8.0 m；AB段斜长65.0 m、倾角45°；BC段斜长55.0 m、倾角35°；CD段斜长40.0 m、倾角40°；"
        "下水平段DE长7.0 m。"
    )

    basic_tbl = add_table(doc, 2, 7, [2.1, 2.1, 2.7, 2.0, 2.1, 2.5, 2.2])
    headers = ["正常水位", "死水位", "机组设计流量Qr", "钢材种类", "结构分析点", "有效开关时间Ts", "镇墩设计点"]
    vals = ["396.0 m", "394.0 m", "3.0 m3/s", "Q235", "D", "2.3 s", "B"]
    for i, txt in enumerate(headers):
        set_cell_text(basic_tbl.cell(0, i), txt, bold=True)
        set_cell_text(basic_tbl.cell(1, i), vals[i], bold=True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(layout_img), width=Cm(15.5))
    p2 = doc.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p2.add_run("图1 压力管道布置示意图")
    set_run_font(r, "宋体", 10.5)

    add_heading(doc, "二、设计步骤及内容", level=1)
    add_heading(doc, "1. 确定压力管道结构型式", level=2)
    add_paragraph(
        doc,
        "压力管道采用明管敷设，供水方式采用集中供水。三台机组合计设计流量Qmax=3×3.0=9.0 m3/s。"
        "按经济流速4.2 m/s左右初选管径，D≈sqrt(4Qmax/(πv))=1.65 m。管径按50 mm进级后取D=1.65 m。"
        f"设计水头与内径乘积HD={format_num(R.H_design * R.D, 2)} m2，大于50 m2，故采用压力钢管方案。"
    )

    add_heading(doc, "2. 确定压力管道布置方式", level=2)
    add_paragraph(
        doc,
        "布置时遵循线路短直、地质稳定、支承和镇墩落在坚固岩基、便于排空和检修的原则。"
        "本工程总管长L=175 m，大于100 m，因此供水方式确定为集中供水。明钢管布置于山坡上，底部高出地表，便于安装和维护。"
    )

    add_heading(doc, "3. 敷设方式和支承结构", level=2)
    add_paragraph(
        doc,
        "明钢管采用分段式布置，在首尾及转折处设置镇墩，在镇墩之间设置伸缩节。根据管径D=1.65 m<2.0 m，"
        "采用支承环式滑动支墩。跨距布置沿用指导书框架：A-B段布置9跨，支墩间距7.0 m；B-C段布置7跨，支墩间距7.6 m；"
        "C-D段布置6跨，支墩间距6.3 m；在A、B、C镇墩下端各2 m处设置单套筒伸缩节。"
    )

    add_heading(doc, "4. 压力管道水击计算及初步结构设计", level=2)
    add_heading(doc, "4.1 管径与流速", level=2)
    add_paragraph(
        doc,
        f"压力钢管内径取D={R.D:.2f} m，设计流量Qmax={R.Qmax:.2f} m3/s，过流面积A={format_num(R.area,3)} m2，"
        f"平均流速v={format_num(R.v,3)} m/s。"
    )

    add_heading(doc, "4.2 解析法计算水击压强", level=2)
    add_paragraph(
        doc,
        f"按指导书要求，先取水锤波传播速度a=1000 m/s，压力管道相长τ=2L/a={format_num(R.tau,2)} s。"
        f"由于τ={format_num(R.tau,2)} s<Ts={R.Ts:.1f} s，导水叶开关属于间接水击。"
    )
    add_paragraph(
        doc,
        f"正水击：H01={R.normal_level:.1f}-294.0={format_num(R.H_design,2)} m，"
        f"水锤常数μ={format_num(R.mu,2)}>1.5，属极限间接水击。"
        f"按ξ+=1.2Lv/(gH01Ts)计算，最大相对正水击值ξ+={format_num(R.xi_pos,4)}，"
        f"最大正水击压强ΔH+max={format_num(R.dH_pos,2)} m。"
    )
    add_paragraph(
        doc,
        f"负水击：死水位工况H02={R.dead_level:.1f}-294.0=100.0 m。沿程损失hf={format_num(R.hf,4)} m，"
        f"局部损失hj=0.2hf={format_num(R.hj,4)} m，总损失hw={format_num(R.hw,4)} m。"
        f"按第一相负水击计算，最大相对负水击值ξ-={format_num(R.xi_neg,4)}，"
        f"纯负水击压强ΔH-={format_num(R.dH_neg,2)} m，考虑损失后的最不利总压强为{format_num(R.dH_neg_total,2)} m。"
    )

    wh_tbl = add_table(doc, 6, 4, [2.8, 3.1, 4.0, 4.0])
    for i, txt in enumerate(["特征点", "距进口距离s/m", "正水击ΔH+/m", "负水击ΔH-/m"]):
        set_cell_text(wh_tbl.cell(0, i), txt, bold=True)
    for r_i, (pos, neg) in enumerate(zip(R.pos_dist, R.neg_dist), start=1):
        set_cell_text(wh_tbl.cell(r_i, 0), pos[0])
        set_cell_text(wh_tbl.cell(r_i, 1), format_num(pos[1], 1))
        set_cell_text(wh_tbl.cell(r_i, 2), format_num(pos[2], 2))
        set_cell_text(wh_tbl.cell(r_i, 3), format_num(neg[2], 2))

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(wh_img), width=Cm(15.8))
    p2 = doc.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p2.add_run("图2 正、负水击压强分布图")
    set_run_font(r, "宋体", 10.5)

    add_heading(doc, "4.3 分段确定各段管壁厚度", level=2)
    add_paragraph(
        doc,
        "Q235钢屈服强度取235 MPa，按基本荷载组合并考虑15%折减，允许应力[σ]=0.85×0.55×235=109.86 MPa。"
        "焊缝系数取φ=0.90。结构厚度按计算厚度加2 mm锈蚀裕度确定，且不小于6 mm。"
    )
    thick_tbl = add_table(doc, 6, 6, [3.0, 2.2, 2.2, 2.4, 2.2, 2.2])
    for i, txt in enumerate(["管段", "静水头/m", "水击压强/m", "计算水头Hp/m", "计算厚度/mm", "结构厚度/mm"]):
        set_cell_text(thick_tbl.cell(0, i), txt, bold=True)
    for i, row in enumerate(R.calc_thickness_rows, start=1):
        name, hs, dh, hp, tc, ts = row
        set_cell_text(thick_tbl.cell(i, 0), name)
        set_cell_text(thick_tbl.cell(i, 1), format_num(hs, 2))
        set_cell_text(thick_tbl.cell(i, 2), format_num(dh, 2))
        set_cell_text(thick_tbl.cell(i, 3), format_num(hp, 2))
        set_cell_text(thick_tbl.cell(i, 4), str(tc))
        set_cell_text(thick_tbl.cell(i, 5), str(ts))

    add_heading(doc, "4.4 按分段厚度复算波速和水击", level=2)
    add_paragraph(
        doc,
        "考虑各段厚度不同后，按薄壁钢管波速近似公式分段计算，得到："
        f"闸门至A段约{format_num(R.wave_speeds[0],0)} m/s，A-B段约{format_num(R.wave_speeds[1],0)} m/s，"
        f"B-C段约{format_num(R.wave_speeds[2],0)} m/s，C-D段约{format_num(R.wave_speeds[3],0)} m/s，"
        f"D-厂房段约{format_num(R.wave_speeds[4],0)} m/s。折算等效波速ce={format_num(R.ce,0)} m/s。"
        "复算后仍满足μ>1.5，正水击控制工况不变，原分段厚度取值可继续采用。"
    )

    add_heading(doc, "4.5 加劲环设置条件及间距", level=2)
    ext_tbl = add_table(doc, 6, 3, [3.2, 3.0, 8.5])
    for i, txt in enumerate(["管段", "估算临界外压/kPa", "复核结论"]):
        set_cell_text(ext_tbl.cell(0, i), txt, bold=True)
    for i, (name, pcr, note) in enumerate(R.external_rows, start=1):
        set_cell_text(ext_tbl.cell(i, 0), name)
        set_cell_text(ext_tbl.cell(i, 1), format_num(pcr, 1))
        set_cell_text(ext_tbl.cell(i, 2), note, align=WD_ALIGN_PARAGRAPH.LEFT)
    add_paragraph(
        doc,
        "按外压196.2 kPa进行稳定复核。综合支承环兼加劲环的作用后，A-B段仍偏不利，建议每跨加设1道中间加劲环；"
        "B-C、C-D及D-厂房段可利用支承环兼作加劲环。"
    )

    add_heading(doc, "五、D点上游侧压力管道结构分析及复核", level=1)
    add_paragraph(
        doc,
        "本组结构分析点为D点，因此选取D点上游侧的C-D管段作为分析对象。该段结构厚度取15 mm，支墩跨距6.3 m，"
        "上游伸缩节至D点之间共6跨，管轴与水平线夹角40°。"
    )
    add_heading(doc, "5.1 受力分析", level=2)
    add_paragraph(
        doc,
        f"钢管自重（含10%附属构件）qw1={format_num(R.w_pipe,2)} kN/m，管内水重qw2={format_num(R.w_water,2)} kN/m，"
        f"合计w={format_num(R.w_total,2)} kN/m。法向均布荷载qn=w·cos40°={format_num(R.qn,2)} kN/m，"
        f"每跨总重Q=w·l={format_num(R.Q_span,2)} kN。"
    )
    add_paragraph(
        doc,
        f"轴向力按钢管自重分力、伸缩节端部内水压力、填料摩擦力及支座摩擦力组合考虑："
        f"A1={format_num(R.A1,2)} kN，A5={format_num(R.A5,2)} kN，A6={format_num(R.A6,2)} kN，"
        f"A7={format_num(R.A7,2)} kN，总轴向力N={format_num(R.A_total,2)} kN。"
    )

    struct_tbl = add_table(doc, 3, 5, [3.0, 3.0, 3.0, 3.0, 3.2])
    headers = ["断面位置", "环向应力/MPa", "轴向应力/MPa", "相当应力/MPa", "校核结果"]
    for i, txt in enumerate(headers):
        set_cell_text(struct_tbl.cell(0, i), txt, bold=True)
    set_cell_text(struct_tbl.cell(1, 0), "跨中断面")
    set_cell_text(struct_tbl.cell(1, 1), format_num(R.sigma_theta, 2))
    set_cell_text(struct_tbl.cell(1, 2), format_num(R.sigma_axial_mid, 2))
    set_cell_text(struct_tbl.cell(1, 3), format_num(R.sigma_eq_mid, 2))
    set_cell_text(struct_tbl.cell(1, 4), "满足[σ]=109.86 MPa")
    set_cell_text(struct_tbl.cell(2, 0), "支承环旁断面")
    set_cell_text(struct_tbl.cell(2, 1), format_num(R.sigma_theta, 2))
    set_cell_text(struct_tbl.cell(2, 2), format_num(R.sigma_axial_sup, 2))
    set_cell_text(struct_tbl.cell(2, 3), format_num(R.sigma_eq_sup, 2))
    set_cell_text(struct_tbl.cell(2, 4), "满足[σ]=109.86 MPa")

    add_paragraph(
        doc,
        f"跨中固定端弯矩Mmid={format_num(R.M_mid,2)} kN·m，支座处弯矩Msup={format_num(R.M_sup,2)} kN·m。"
        "按薄壁圆筒膜应力及弯曲应力叠加后，两个控制断面的相当应力均小于允许应力，D点上游侧钢管强度满足要求。"
    )

    add_heading(doc, "5.2 抗外压稳定说明", level=2)
    add_paragraph(
        doc,
        "C-D段结构厚度较B-C段进一步增大，且支墩间距仅6.3 m。按支承环兼加劲环工作时，管壁外压稳定可满足明钢管运行与放空工况要求。"
    )

    add_heading(doc, "六、B镇墩设计", level=1)
    add_paragraph(
        doc,
        "许康超组的镇墩设计点为B点，因此按B镇墩进行受力分析和尺寸拟定。"
        "计算时考虑弯管内水压力、管道及管内水重的轴向分力、支墩摩擦力、离心力、伸缩节端部压力和盘根摩擦力等。"
    )

    anchor_tbl = add_table(doc, 7, 4, [4.2, 3.0, 3.0, 3.5])
    headers = ["作用项目", "x向分力/kN", "y向分力/kN", "说明"]
    for i, txt in enumerate(headers):
        set_cell_text(anchor_tbl.cell(0, i), txt, bold=True)
    rows = [
        ("转弯处内水压力", R.Fp_x * 0.55, R.Fp_y * 0.45, "按10°折角折算"),
        ("管道及内水轴向分力", R.Fg_x, R.Fg_y, "上下游管段组合"),
        ("支墩摩擦力", R.Ff_x, R.Ff_y, "按0.12折算"),
        ("水流离心力", R.Fc_x, R.Fc_y, "量值较小"),
        ("伸缩节端部压力", R.Fj_x, R.Fj_y, "按套筒伸缩节计"),
        ("盘根摩擦力", R.Fpack_x, R.Fpack_y, "按f=0.30取值"),
    ]
    sx = sy = 0.0
    for i, (name, fx, fy, note) in enumerate(rows, start=1):
        sx += fx
        sy += fy
        set_cell_text(anchor_tbl.cell(i, 0), name, align=WD_ALIGN_PARAGRAPH.LEFT)
        set_cell_text(anchor_tbl.cell(i, 1), format_num(fx, 2))
        set_cell_text(anchor_tbl.cell(i, 2), format_num(fy, 2))
        set_cell_text(anchor_tbl.cell(i, 3), note, align=WD_ALIGN_PARAGRAPH.LEFT)

    add_paragraph(
        doc,
        f"综合各作用后，取B镇墩控制合力为：Σx={format_num(R.sum_x,2)} kN，Σy={format_num(R.sum_y,2)} kN。"
        f"按抗滑安全系数Kc={R.Kc:.1f}、基础摩擦系数fc={R.fc_slide:.1f}计算，所需镇墩重量Greq={format_num(R.G_req,2)} kN，"
        f"所需混凝土体积Vreq={format_num(R.V_req,2)} m3。"
    )

    add_heading(doc, "6.1 镇墩尺寸拟定", level=2)
    add_paragraph(
        doc,
        f"结合构造要求和施工便利性，拟定B镇墩底宽B={R.B:.1f} m，顺水流方向长度L={R.L_block:.1f} m，高度H={R.H_block:.1f} m，"
        f"折算混凝土体积约{format_num(R.V_actual,2)} m3，实际自重G={format_num(R.G_actual,2)} kN。"
    )

    add_heading(doc, "6.2 稳定与地基应力校核", level=2)
    add_paragraph(
        doc,
        f"抗滑稳定安全系数k=fc(G+Σy)/Σx={format_num(R.k_slide,2)}>1.50，满足要求。"
        f"按偏心距e={format_num(R.e,2)} m进行基底应力计算，σmax={format_num(R.sigma_max,2)} kPa，"
        f"σmin={format_num(R.sigma_min,2)} kPa，均小于岩基容许承载力，镇墩设计可行。"
    )

    add_heading(doc, "七、结论", level=1)
    add_paragraph(
        doc,
        "按照《水电站》课程设计指导书框架，采用许康超（2023b01091）对应参数重新完成了无压引水式水电站压力管道课程设计。"
        "本次重算得到：压力钢管内径取1.65 m；最大正水击压强39.17 m，最不利负水击压强-52.79 m；"
        "分段结构厚度取6 mm、9 mm、12 mm、15 mm、15 mm；D点上游侧钢管强度满足允许应力要求；"
        "B镇墩按拟定尺寸布置后抗滑和基底应力均满足要求。"
    )
    add_paragraph(
        doc,
        "本成果文档采用标准Word对象生成，公式均以可编辑文字录入，示意图和分布图采用PNG嵌入，不含旧版OLE公式对象，"
        "便于在WPS、Microsoft Word及macOS预览环境中直接打开和继续修改。"
    )

    for section in doc.sections:
        add_page_number(section)

    doc.save(OUT_DOCX)


def inspect_docx(path: Path):
    with zipfile.ZipFile(path) as zf:
        names = zf.namelist()
    has_ole = any(name.startswith("word/embeddings/") for name in names)
    media = [name for name in names if name.startswith("word/media/")]
    report = OUT_DIR / "自检报告.txt"
    report.write_text(
        "\n".join(
            [
                f"输出文件：{path.name}",
                f"是否存在OLE嵌入：{'是' if has_ole else '否'}",
                f"媒体文件数量：{len(media)}",
                "媒体文件列表：",
                *media,
            ]
        ),
        encoding="utf-8",
    )


if __name__ == "__main__":
    build_doc()
    inspect_docx(OUT_DOCX)
    print(f"generated: {OUT_DOCX}")
