from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

from lxml import etree

from generate_xukangchao_docx import PipeResults


ROOT = Path("/Users/a123/Desktop/课程设计")
TEMPLATE = ROOT / "万政希.docx"
OUTPUT = ROOT / "许康超-水电站课程设计-模板版.docx"
TMP = ROOT / "_template_build_xukangchao"

NS = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
}


def fmt(x: float, n: int = 2) -> str:
    return f"{x:.{n}f}"


def paragraph_text(paragraph) -> str:
    return "".join(t.text or "" for t in paragraph.xpath(".//w:t", namespaces=NS))


def set_paragraph_text(paragraph, text: str) -> None:
    """Replace visible paragraph text while preserving runs, OLE objects and drawings."""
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


def inspect_docx(path: Path) -> str:
    with zipfile.ZipFile(path) as zf:
        names = zf.namelist()
        xml = zf.read("word/document.xml")
    root = etree.fromstring(xml)
    text = "".join(t.text or "" for t in root.xpath(".//w:t", namespaces=NS))
    media = [n for n in names if n.startswith("word/media/")]
    embeddings = [n for n in names if n.startswith("word/embeddings/")]
    ole_in_xml = len(root.xpath(".//w:object", namespaces=NS))
    drawings = len(root.xpath(".//w:drawing", namespaces=NS))

    checks = {
        "包含许康超": "许康超" in text,
        "包含2023b01091": "2023b01091" in text,
        "无万政希": "万政希" not in text,
        "无2023b01082": "2023b01082" not in text,
        "单机流量3.0": "设计流量3.0m3/s" in text or "单机设计流量3.0m3/s" in text,
        "结构分析点D": "D点上游侧" in text,
        "镇墩B": "作用在B镇墩上的力" in text,
        "无明显旧管径": all(old not in text for old in ["1.922m", "1.9m", "1900mm", "190cm"]),
        "无明显旧水击值": all(old not in text for old in ["45.41", "33.21", "80.90", "879.07", "1139.72", "1773.00"]),
    }
    lines = [
        f"输出文件：{path.name}",
        f"媒体文件数量：{len(media)}",
        f"嵌入OLE文件数量：{len(embeddings)}",
        f"正文OLE对象数量：{ole_in_xml}",
        f"正文drawing数量：{drawings}",
        "关键文本检查：",
    ]
    lines += [f"- {name}：{'通过' if ok else '未通过'}" for name, ok in checks.items()]
    return "\n".join(lines)


def main() -> None:
    r = PipeResults()

    if TMP.exists():
        shutil.rmtree(TMP)
    TMP.mkdir(parents=True)

    with zipfile.ZipFile(TEMPLATE) as zf:
        zf.extractall(TMP)

    document_xml = TMP / "word" / "document.xml"
    root = etree.fromstring(document_xml.read_bytes())
    paragraphs = root.xpath(".//w:p", namespaces=NS)

    # Cover and basic data
    replacements = {
        9: "学    号：            2023b01091              ",
        10: "姓    名：              许康超                ",
        27: "电站为无压引水式电站。电站安装三台机组，设计水头为102.0 m。设计流量3.0m3/s。压力管道沿线为石灰岩。上水平段OA为闸室，长8.0m；AB段斜长65.0m、倾角45度 ;BC段斜长55. 0m、倾角35度；CD段斜长40.0m、倾角40度 ；下水平段DE长7m。压力管道布置如下图。",
        39: "3.0m3/s",
        41: "D",
        42: "2.3s",
        51: "压力管道采用明管敷设。供水方式选择集中供水。电站安装三台机组，单机设计流量3.0m3/s，压力管道设计流量Qmax=9m3/s。",
        53: "=1.65m",
        54: "压力管道直径进制采用50mm为模，所以取D=1.65m。设计水头H和内径D的乘积HD=102×1.65=168.30m2>50m2，选用钢管。",
        59: "明钢管宜做成分段式，在首尾设镇墩，两镇墩之间设伸缩节。伸缩节布置在管段的上端，靠近上镇墩处。管道在镇墩上的固定方式选择封闭式。压力管道直径D=165cm<200cm，采用支承环式滑动支墩。",
        66: "压力管道直径D=1650mm。",
        69: "相长=0.35s<Ts=2.3s，导水叶发生间接水击。丢弃全负荷时，水库为正常蓄水位=396.00m，计算水头H01=396.00-294.00=102.00m。水锤常数和阀门开度变化时管道中水流动量的相对变化率计算如下",
        71: "=2.10>1",
        72: "=0.3201kpa",
        74: "=0.3841kpa",
        76: f"={fmt(r.dH_pos, 2)}m",
        78: f"A点：s=8m，ΔH=8×{fmt(r.dH_pos,2)}/175={fmt(r.pos_dist[0][2],2)}m",
        79: f"B点：s=73m，ΔH=73×{fmt(r.dH_pos,2)}/175={fmt(r.pos_dist[1][2],2)}m",
        80: f"C点：s=128m，ΔH=128×{fmt(r.dH_pos,2)}/175={fmt(r.pos_dist[2][2],2)}m",
        81: f"D点：s=168m，ΔH=168×{fmt(r.dH_pos,2)}/175={fmt(r.pos_dist[3][2],2)}m",
        82: f"厂房：s5=175m，ΔH=175×{fmt(r.dH_pos,2)}/175={fmt(r.pos_dist[4][2],2)}m",
        84: "压力管道中流速一般比较大，属于紊流阻力平方区。沿程损失系数=0.012、管长L=175m、管径D=1.65m、流速v=4.209m/s。沿程水头损失：",
        86: f"局部水头损失hj=0.2hf=0.2×{fmt(r.hf,4)}={fmt(r.hj,4)}m。总水头损失hw={fmt(r.hw,4)}m。",
        87: "相长=0.35s<Ts=2.3s，导水叶发生间接水击。增加全负荷时，水库为死水位=394.00m，计算水头H02=394.00-294.00=100.0m。水锤常数和阀门开度变化时管道中水流动量的相对变化率计算如下",
        88: "=2.10>1",
        89: "=0.3330kpa",
        91: f"，0.7251，解得{fmt(r.xi_neg,4)}",
        93: f"={fmt(r.dH_neg,2)}m",
        94: f"总水击压强H={fmt(r.dH_neg,2)}+{fmt(r.hw,4)}={fmt(r.dH_neg_total,4)}m。负水击压强在管道线性分布。",
        96: "管壁的厚度一般经结构分析确定。管壁的结构厚度取为计算厚度加2mm的锈蚀裕度。考虑制造工艺、安装、运输等要求，管壁的最小结构厚度不宜小于下式确定的数值，也不宜小于6mm。D=1650mm。",
        97: "=6.08mm≈7.0mm",
        98: "初步确定管壁的计算厚度，D=1.65m>0.6m，压力钢管采用单面对接焊，焊缝系数=0.90，水的重度=9.81Kn/m3。",
        138: "4.4重新计算水击压强与管壁厚度：",
        139: "水锤波的传播速度，=1435m/s，=1.65m，=2.06×105MPa，=9.81kN/m3，=2.0×103MPa。为计算厚度。代入下式计算",
        141: "闸门至A镇墩管段波速为432m/s、A镇墩至B镇墩管段波速为728m/s、B镇墩至C镇墩管段波速为825m/s、C镇墩至D镇墩管段波速为897m/s、D镇墩至厂房管段波速为897m/s。",
        143: "=772m/s",
        144: "求得波速为772m/s，与先前假设的波速1000m/s相差较大，采用求得的波速ce重新计算水击压强。",
        145: "=1.62>1",
        146: "=0.3201kpa",
        151: "闸门至A镇墩管段临界外压力为0.4KPa、A镇墩至B镇墩管段临界外压力为31.3KPa、B镇墩至C镇墩管段临界外压力为121.5KPa、C镇墩至D镇墩管段临界外压力为166.3KPa、D镇墩至厂房管段临界外压力为250.0KPa。",
        153: "A镇墩至B镇墩管段：加劲环间距7.0m，r=0.829m,,。查临界外压力曲线图，Pcr=0.14N/mm2=140KPa<196.2KPa,需另设加劲环。",
        154: "B镇墩至C镇墩管段：加劲环间距7.6m，r=0.831m,,。查临界外压力曲线图，Pcr=0.33N/mm2=330KPa>196.2KPa,可不另设加劲环，以支承环兼做加劲环。",
        155: "C镇墩至D镇墩管段：加劲环间距6.3m，r=0.833m,,。查临界外压力曲线图，Pcr=0.80N/mm2=800KPa>196.2KPa,可不另设加劲环，以支承环兼做加劲环。",
        156: "5.进行D点上游侧力管道的结构分析及复核",
        162: "1）每米长钢管重。初估支承环、伸缩节等附属部件约为钢管自身重量的10%，钢材容重，钢管平均直径，则",
        173: "伸缩节内套管外径D1和内径D2分别取1.672m和1.65m，则",
        190: "从伸缩节到此跨，间隔6跨，故按两端固结计算：",
        230: f"（5）伸缩节接缝处内水压力引起的轴向力。上伸缩节处（相应水头为{fmt(r.pos_dist[0][2]+16,2)}m）：",
        232: f"下伸缩节处（相应水头为{fmt(r.calc_thickness_rows[1][3],2)}m）：",
        261: "拟定镇墩尺寸如下图。实际镇墩重量为850.00KN。",
        266: "按构造要求，钢管两侧混凝土厚度为0.5D=0.825m。总宽B=4.00m。",
        267: "钢管长度按4.20m计算。力臂取2.10m计算。",
        273: f"∑x={fmt(r.sum_x,2)}",
        277: f"∑y={fmt(r.sum_y,2)}",
        280: f"{fmt(r.sum_y * 3,2)}",
        301: "G6=3.14/4×1.6572×4.20×4.00×25=903.35",
        304: "1897.04",
        308: "7069.04",
        317: ">1.50，满足抗滑要求。",
    }

    # Thickness table values occupy individual paragraph nodes in the template.
    table_values = {
        110: fmt(r.calc_thickness_rows[0][2], 2),
        111: f"{fmt(r.calc_thickness_rows[0][3], 2)}m",
        112: str(r.calc_thickness_rows[0][4]),
        113: str(r.calc_thickness_rows[0][5]),
        116: fmt(r.calc_thickness_rows[1][2], 2),
        117: f"{fmt(r.calc_thickness_rows[1][3], 2)}m",
        118: str(r.calc_thickness_rows[1][4]),
        119: str(r.calc_thickness_rows[1][5]),
        122: fmt(r.calc_thickness_rows[2][2], 2),
        123: f"{fmt(r.calc_thickness_rows[2][3], 2)}m",
        124: str(r.calc_thickness_rows[2][4]),
        125: str(r.calc_thickness_rows[2][5]),
        128: fmt(r.calc_thickness_rows[3][2], 2),
        129: f"{fmt(r.calc_thickness_rows[3][3], 2)}m",
        130: str(r.calc_thickness_rows[3][4]),
        131: str(r.calc_thickness_rows[3][5]),
        134: fmt(r.calc_thickness_rows[4][2], 2),
        135: f"{fmt(r.calc_thickness_rows[4][3], 2)}m",
        136: str(r.calc_thickness_rows[4][4]),
        137: str(r.calc_thickness_rows[4][5]),
    }
    replacements.update(table_values)

    for index, value in replacements.items():
        set_paragraph_text(paragraphs[index], value)

    # Broad exact-text replacements catch split runs in places paragraph numbering can drift after WPS edits.
    for node in root.xpath(".//w:t", namespaces=NS):
        if node.text:
            node.text = node.text.replace("万政希", "许康超").replace("2023b01082", "2023b01091")

    document_xml.write_bytes(
        etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
    )
    make_docx_from_dir(TMP, OUTPUT)

    report = inspect_docx(OUTPUT)
    (ROOT / "_generated_xukangchao" / "模板版自检报告.txt").write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
