#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build reports/thesis_argon.docx from reports/thesis_argon.html (and thesis_argon.md).
1. Renders the 2 inline SVG diagrams from reports/thesis_argon.html into high-resolution
   300-DPI PNG files:
   - reports/figures/argon_svg_1_architecture.png
   - reports/figures/argon_svg_2_mechanism.png
2. Parses reports/thesis_argon.html and generates a Kyung Hee University graduation thesis
   Word document (reports/thesis_argon.docx) with A4 layout, Apple SD Gothic Neo / Malgun Gothic
   East-Asian typography, shaded/bordered tables with right-aligned numeric columns, and all
   10 figures (5 experiment PNGs + 3 official demo JPGs + 2 rendered SVG diagram PNGs).
"""

import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from bs4 import BeautifulSoup, NavigableString, Tag
from PIL import Image, ImageDraw, ImageFont

import docx
from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Mm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
MD_PATH = ROOT / "reports" / "thesis_argon.md"
HTML_PATH = ROOT / "reports" / "thesis_argon.html"
DOCX_PATH = ROOT / "reports" / "thesis_argon.docx"
FIG_DIR = ROOT / "reports" / "figures"

FONT_TTC = "/System/Library/Fonts/AppleSDGothicNeo.ttc"


def get_pil_font(size_px: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(FONT_TTC, size_px, index=6 if bold else 0)
    except Exception:
        return ImageFont.load_default()


def hex_to_rgba(color_str: str, opacity: float = 1.0):
    if not color_str or color_str == "none":
        return None
    c = color_str.strip().lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    r, g, b = int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)
    return (r, g, b, int(255 * opacity))


def draw_dashed_line(draw: ImageDraw.ImageDraw, p1, p2, fill, width: int, dash_len=12, gap_len=8):
    x1, y1 = p1
    x2, y2 = p2
    dx, dy = x2 - x1, y2 - y1
    dist = math.hypot(dx, dy)
    if dist == 0:
        return
    ux, uy = dx / dist, dy / dist
    pos = 0.0
    while pos < dist:
        end = min(pos + dash_len, dist)
        sx, sy = x1 + ux * pos, y1 + uy * pos
        ex, ey = x1 + ux * end, y1 + uy * end
        draw.line([(sx, sy), (ex, ey)], fill=fill, width=width)
        pos += dash_len + gap_len


def draw_dashed_rect(draw: ImageDraw.ImageDraw, bbox, rx, fill, outline, width: int, dash_str: str):
    x1, y1, x2, y2 = bbox
    if fill:
        draw.rounded_rectangle(bbox, radius=rx, fill=fill, outline=None)
    if outline and width > 0:
        if not dash_str:
            draw.rounded_rectangle(bbox, radius=rx, fill=None, outline=outline, width=width)
        else:
            parts = [float(x) for x in dash_str.split(",")]
            d_len = int(parts[0] * 2) if parts else 12
            g_len = int(parts[1] * 2) if len(parts) > 1 else 8
            draw_dashed_line(draw, (x1 + rx, y1), (x2 - rx, y1), outline, width, d_len, g_len)
            draw_dashed_line(draw, (x2, y1 + rx), (x2, y2 - rx), outline, width, d_len, g_len)
            draw_dashed_line(draw, (x2 - rx, y2), (x1 + rx, y2), outline, width, d_len, g_len)
            draw_dashed_line(draw, (x1, y2 - rx), (x1, y1 + rx), outline, width, d_len, g_len)


def draw_arrowhead(draw: ImageDraw.ImageDraw, p_from, p_to, color, size=14):
    x1, y1 = p_from
    x2, y2 = p_to
    angle = math.atan2(y2 - y1, x2 - x1)
    a1 = angle + math.pi - 0.48
    a2 = angle + math.pi + 0.48
    p_left = (x2 + size * math.cos(a1), y2 + size * math.sin(a1))
    p_right = (x2 + size * math.cos(a2), y2 + size * math.sin(a2))
    draw.polygon([(x2, y2), p_left, p_right], fill=color)


def render_svg_to_png(svg_xml: str, out_path: Path, scale: float = 2.0):
    """Render our inline SVG diagram to a crisp 2x RGBA PNG using PIL."""
    root = ET.fromstring(svg_xml)
    vb_str = root.attrib.get("viewBox") or root.attrib.get("viewbox") or "0 0 1060 470"
    vb = vb_str.split()
    vw, vh = int(float(vb[2]) * scale), int(float(vb[3]) * scale)

    img = Image.new("RGBA", (vw, vh), (255, 255, 255, 255))
    draw = ImageDraw.Draw(img, "RGBA")

    # Map marker id -> fill color
    marker_colors = {}
    for elem in root.iter():
        tag = elem.tag.split("}")[-1]
        if tag == "marker":
            mid = elem.attrib.get("id", "")
            for child in elem:
                if child.attrib.get("fill"):
                    marker_colors[mid] = hex_to_rgba(child.attrib["fill"])

    for elem in root.iter():
        tag = elem.tag.split("}")[-1]
        attr = elem.attrib

        if tag == "rect":
            x = float(attr.get("x", 0)) * scale
            y = float(attr.get("y", 0)) * scale
            w = float(attr.get("width", 0)) * scale
            h = float(attr.get("height", 0)) * scale
            rx = float(attr.get("rx", 0)) * scale
            fill_op = float(attr.get("fill-opacity", 1.0))
            fill = hex_to_rgba(attr.get("fill"), fill_op)
            stroke = hex_to_rgba(attr.get("stroke"))
            sw = int(round(float(attr.get("stroke-width", 1)) * scale))
            dash = attr.get("stroke-dasharray", "")
            draw_dashed_rect(draw, (x, y, x + w, y + h), rx, fill, stroke, sw, dash)

        elif tag == "circle":
            cx = float(attr.get("cx", 0)) * scale
            cy = float(attr.get("cy", 0)) * scale
            r = float(attr.get("r", 0)) * scale
            fill_op = float(attr.get("fill-opacity", 1.0))
            fill = hex_to_rgba(attr.get("fill"), fill_op)
            stroke = hex_to_rgba(attr.get("stroke"))
            sw = int(round(float(attr.get("stroke-width", 1)) * scale))
            dash = attr.get("stroke-dasharray", "")
            bbox = (cx - r, cy - r, cx + r, cy + r)
            if fill:
                draw.ellipse(bbox, fill=fill)
            if stroke and sw > 0:
                if not dash:
                    draw.ellipse(bbox, outline=stroke, width=sw)
                else:
                    steps = 72
                    for k in range(0, steps, 2):
                        a_start = k * 360.0 / steps
                        a_end = (k + 1.2) * 360.0 / steps
                        draw.arc(bbox, start=a_start, end=a_end, fill=stroke, width=sw)

        elif tag == "line":
            x1 = float(attr.get("x1", 0)) * scale
            y1 = float(attr.get("y1", 0)) * scale
            x2 = float(attr.get("x2", 0)) * scale
            y2 = float(attr.get("y2", 0)) * scale
            stroke = hex_to_rgba(attr.get("stroke", "#000000"))
            sw = int(round(float(attr.get("stroke-width", 1)) * scale))
            dash = attr.get("stroke-dasharray", "")
            if dash:
                parts = [float(v) for v in dash.split(",")]
                draw_dashed_line(
                    draw,
                    (x1, y1),
                    (x2, y2),
                    stroke,
                    sw,
                    int(parts[0] * scale),
                    int((parts[1] if len(parts) > 1 else parts[0]) * scale),
                )
            else:
                draw.line([(x1, y1), (x2, y2)], fill=stroke, width=sw)
            mend = attr.get("marker-end", "")
            if mend.startswith("url(#"):
                mid = mend[5:-1]
                mcol = marker_colors.get(mid, stroke)
                draw_arrowhead(draw, (x1, y1), (x2, y2), mcol, size=int(7.5 * scale))

        elif tag == "path":
            # Skip marker definition paths inside <defs>
            d_str = attr.get("d", "").strip()
            if d_str.startswith("M 0 1 L 10 5"):
                continue
            stroke = hex_to_rgba(attr.get("stroke", "#000000"))
            sw = int(round(float(attr.get("stroke-width", 2)) * scale))
            dash = attr.get("stroke-dasharray", "")
            tokens = d_str.split()
            pts = []
            idx = 0
            while idx < len(tokens):
                cmd = tokens[idx]
                if cmd in ("M", "L"):
                    px = float(tokens[idx + 1]) * scale
                    py = float(tokens[idx + 2]) * scale
                    pts.append((px, py))
                    idx += 3
                elif cmd == "Q":
                    x0, y0 = pts[-1]
                    cx = float(tokens[idx + 1]) * scale
                    cy = float(tokens[idx + 2]) * scale
                    x1 = float(tokens[idx + 3]) * scale
                    y1 = float(tokens[idx + 4]) * scale
                    for step_i in range(1, 21):
                        t = step_i / 20.0
                        qx = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t**2 * x1
                        qy = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t**2 * y1
                        pts.append((qx, qy))
                    idx += 5
                else:
                    idx += 1
            if len(pts) >= 2:
                for p_i in range(len(pts) - 1):
                    if dash and p_i % 2 == 1:
                        continue
                    draw.line([pts[p_i], pts[p_i + 1]], fill=stroke, width=sw)
                mend = attr.get("marker-end", "")
                if mend.startswith("url(#"):
                    mid = mend[5:-1]
                    mcol = marker_colors.get(mid, stroke)
                    draw_arrowhead(draw, pts[-2], pts[-1], mcol, size=int(7.5 * scale))

        elif tag == "text":
            tx = float(attr.get("x", 0)) * scale
            ty = float(attr.get("y", 0)) * scale
            fsize = int(round(float(attr.get("font-size", 12)) * scale))
            fweight = attr.get("font-weight", "400")
            is_bold = fweight in ("700", "800", "bold")
            fill = hex_to_rgba(attr.get("fill", "#0f172a"))
            anchor = attr.get("text-anchor", "start")
            font = get_pil_font(fsize, bold=is_bold)
            txt = "".join(elem.itertext()).strip()
            if not txt:
                continue
            bbox = draw.textbbox((0, 0), txt, font=font)
            tw = bbox[2] - bbox[0]
            th = bbox[3] - bbox[1]
            if anchor == "middle":
                tx -= tw / 2.0
            elif anchor == "end":
                tx -= tw
            # SVG y is baseline; offset by ~0.82 * fsize
            draw.text((tx, ty - fsize * 0.85), txt, font=font, fill=fill)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(out_path, "PNG", optimize=True)
    print(f"[OK] Rendered SVG -> {out_path} ({img.width}x{img.height}, {out_path.stat().st_size:,} bytes)")


def set_east_asian_font(run, font_name="Apple SD Gothic Neo", size_pt=None, bold=None, italic=None, color_rgb=None):
    run.font.name = font_name
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:ascii"), font_name)
    rFonts.set(qn("w:hAnsi"), font_name)
    rFonts.set(qn("w:eastAsia"), font_name)
    rFonts.set(qn("w:cs"), font_name)
    if size_pt is not None:
        run.font.size = Pt(size_pt)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color_rgb is not None:
        run.font.color.rgb = RGBColor(*color_rgb)


def set_cell_background(cell, hex_color: str):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    tcPr.append(shd)


def set_cell_margins(cell, top=90, bottom=90, left=120, right=120):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_table_borders(table, border_color="CBD5E1", header_border="1E3A8A"):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'  <w:top w:val="single" w:sz="8" w:space="0" w:color="{header_border}"/>'
        f'  <w:left w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
        f'  <w:bottom w:val="single" w:sz="8" w:space="0" w:color="{header_border}"/>'
        f'  <w:right w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
        f'  <w:insideH w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
        f'  <w:insideV w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
        f"</w:tblBorders>"
    )
    tblPr.append(borders)


def add_rich_nodes_to_paragraph(
    p,
    node,
    base_font="Apple SD Gothic Neo",
    base_size=10.2,
    base_bold=False,
    base_italic=False,
    base_color=(15, 23, 42),
    sub=False,
    sup=False,
):
    """Recursively convert BeautifulSoup inline HTML nodes into formatted docx runs."""
    for child in node.children:
        if isinstance(child, NavigableString):
            txt = str(child)
            if not txt:
                continue
            run = p.add_run(txt)
            set_east_asian_font(
                run,
                font_name=base_font,
                size_pt=base_size,
                bold=base_bold,
                italic=base_italic,
                color_rgb=base_color,
            )
            if sub:
                run.font.subscript = True
            if sup:
                run.font.superscript = True
        elif isinstance(child, Tag):
            tname = child.name.lower()
            if tname == "br":
                p.add_run().add_break()
            elif tname in ("strong", "b"):
                add_rich_nodes_to_paragraph(
                    p, child, base_font, base_size, True, base_italic, base_color, sub, sup
                )
            elif tname in ("em", "i"):
                add_rich_nodes_to_paragraph(
                    p, child, base_font, base_size, base_bold, True, base_color, sub, sup
                )
            elif tname == "sub":
                add_rich_nodes_to_paragraph(
                    p, child, base_font, base_size, base_bold, base_italic, base_color, True, False
                )
            elif tname == "sup":
                add_rich_nodes_to_paragraph(
                    p, child, base_font, base_size, base_bold, base_italic, base_color, False, True
                )
            elif tname == "code":
                add_rich_nodes_to_paragraph(
                    p,
                    child,
                    "Apple SD Gothic Neo",
                    base_size - 0.3,
                    True if base_bold else False,
                    base_italic,
                    (30, 58, 138) if base_color == (15, 23, 42) else base_color,
                    sub,
                    sup,
                )
            elif tname == "span":
                add_rich_nodes_to_paragraph(
                    p, child, base_font, base_size, base_bold, base_italic, base_color, sub, sup
                )
            else:
                add_rich_nodes_to_paragraph(
                    p, child, base_font, base_size, base_bold, base_italic, base_color, sub, sup
                )


def is_numeric_cell(text: str) -> bool:
    """Return True if a table cell is primarily a numeric value/metric for right alignment."""
    t = text.strip()
    if not t:
        return False
    if t in ("1위", "2위", "3위", "공동 2위") or ("승 " in t and "패" in t):
        return False
    # Check if starts with digit, +, -, [, or p =
    if re.match(r"^(\+|-|\[|\d|p\s*[=<])", t) and any(
        u in t for u in ("%", "%p", "개", "초", "배", "step", "0.", "1.", "35.49", "1.7502")
    ):
        # Avoid right-aligning long prose sentences in tables
        if len(t) < 44:
            return True
    return False


def is_center_cell(text: str) -> bool:
    t = text.strip()
    if t in ("1위", "2위", "3위", "공동 2위"):
        return True
    if ("승 " in t and "패" in t) and len(t) < 42:
        return True
    return False


def resolve_image_Order():
    """Return ordered list of image file paths matching the 8 <img> tags in thesis_argon.html."""
    md_text = MD_PATH.read_text(encoding="utf-8")
    paths = []
    for line in md_text.splitlines():
        m = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)\s*$", line.strip())
        if m:
            rel = m.group(2)
            p = (ROOT / "reports" / rel).resolve()
            if not p.exists():
                p = (ROOT / rel).resolve()
            paths.append(p)
    return paths


def build_docx():
    html_text = HTML_PATH.read_text(encoding="utf-8")
    soup = BeautifulSoup(html_text, "html.parser")

    # 1. Extract and render the 2 inline SVGs to PNG files
    svg_figures = soup.find_all("figure", class_="svg-figure")
    assert len(svg_figures) == 2, f"Expected 2 inline SVG figures, got {len(svg_figures)}"
    svg_png_paths = [
        FIG_DIR / "argon_svg_1_architecture.png",
        FIG_DIR / "argon_svg_2_mechanism.png",
    ]
    for idx, fig in enumerate(svg_figures):
        svg_tag = fig.find("svg")
        render_svg_to_png(str(svg_tag), svg_png_paths[idx], scale=2.0)

    img_paths = resolve_image_Order()
    assert len(img_paths) == 8, f"Expected 8 Markdown image paths, got {len(img_paths)}"

    # 2. Initialize Word Document (A4 layout)
    doc = Document()
    for section in doc.sections:
        section.page_width = Mm(210)
        section.page_height = Mm(297)
        section.top_margin = Mm(20)
        section.bottom_margin = Mm(20)
        section.left_margin = Mm(18)
        section.right_margin = Mm(18)

    # Configure Normal style
    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Apple SD Gothic Neo"
    normal_style.font.size = Pt(10.2)
    normal_style.font.color.rgb = RGBColor(15, 23, 42)
    rPr = normal_style.element.get_or_add_rPr()
    rFonts = parse_xml(
        f'<w:rFonts {nsdecls("w")} w:ascii="Apple SD Gothic Neo" w:hAnsi="Apple SD Gothic Neo" '
        f'w:eastAsia="Apple SD Gothic Neo" w:cs="Apple SD Gothic Neo"/>'
    )
    rPr.append(rFonts)

    main = soup.find("main", class_="paper-container")
    img_counter = 0
    svg_counter = 0

    for elem in main.children:
        if not isinstance(elem, Tag):
            continue

        cls = elem.get("class", [])
        tname = elem.name.lower()

        # Header banner
        if tname == "div" and "khu-header-banner" in cls:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(10)
            spans = elem.find_all("span")
            banner_txt = "  |  ".join(s.get_text(strip=True) for s in spans)
            run = p.add_run(banner_txt)
            set_east_asian_font(run, size_pt=9.5, bold=True, color_rgb=(30, 58, 138))
            pBdr = parse_xml(
                f'<w:pBdr {nsdecls("w")}><w:bottom w:val="double" w:sz="12" w:space="4" w:color="1E3A8A"/></w:pBdr>'
            )
            p._p.get_or_add_pPr().append(pBdr)

        # Thesis Title (H1)
        elif tname == "h1":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(8)
            p.paragraph_format.line_spacing = 1.3
            add_rich_nodes_to_paragraph(p, elem, base_size=17.5, base_bold=True, base_color=(15, 23, 42))

        # Section Heading (H2)
        elif tname == "h2":
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(18)
            p.paragraph_format.space_after = Pt(8)
            p.paragraph_format.keep_with_next = True
            add_rich_nodes_to_paragraph(p, elem, base_size=13.8, base_bold=True, base_color=(30, 58, 138))
            pBdr = parse_xml(
                f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="12" w:space="3" w:color="1E3A8A"/></w:pBdr>'
            )
            p._p.get_or_add_pPr().append(pBdr)

        # Subsection Heading (H3)
        elif tname == "h3":
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(14)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.keep_with_next = True
            add_rich_nodes_to_paragraph(p, elem, base_size=11.8, base_bold=True, base_color=(15, 23, 42))

        # Subsubsection Heading (H4)
        elif tname == "h4":
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_with_next = True
            add_rich_nodes_to_paragraph(p, elem, base_size=10.8, base_bold=True, base_color=(30, 64, 175))

        # Blockquote (Affiliation box)
        elif tname == "blockquote":
            tbl = doc.add_table(rows=1, cols=1)
            tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
            cell = tbl.cell(0, 0)
            set_cell_background(cell, "EFF6FF")
            set_cell_margins(cell, top=120, bottom=120, left=160, right=160)
            set_table_borders(tbl, border_color="93C5FD", header_border="1D4ED8")
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.4
            add_rich_nodes_to_paragraph(p, elem, base_size=9.8, base_color=(30, 41, 59))
            spacer = doc.add_paragraph()
            spacer.paragraph_format.space_before = Pt(0)
            spacer.paragraph_format.space_after = Pt(4)

        # Display Math Box
        elif tname == "div" and "math-display" in cls:
            tbl = doc.add_table(rows=1, cols=1)
            tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
            cell = tbl.cell(0, 0)
            set_cell_background(cell, "F8FAFC")
            set_cell_margins(cell, top=100, bottom=100, left=140, right=140)
            set_table_borders(tbl, border_color="CBD5E1", header_border="2563EB")
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            add_rich_nodes_to_paragraph(p, elem, base_size=10.5, base_bold=True, base_color=(15, 23, 42))
            spacer = doc.add_paragraph()
            spacer.paragraph_format.space_before = Pt(0)
            spacer.paragraph_format.space_after = Pt(4)

        # Tables
        elif tname == "div" and "table-wrap" in cls:
            html_table = elem.find("table")
            if not html_table:
                continue
            rows = html_table.find_all("tr")
            if not rows:
                continue
            n_cols = max(len(r.find_all(["th", "td"])) for r in rows)
            tbl = doc.add_table(rows=len(rows), cols=n_cols)
            tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
            tbl.autofit = True
            set_table_borders(tbl, border_color="CBD5E1", header_border="1E3A8A")

            for r_idx, r in enumerate(rows):
                cells = r.find_all(["th", "td"])
                is_header = r_idx == 0 or (cells and cells[0].name == "th")
                is_highlight = "highlight-row" in (r.get("class") or [])
                for c_idx, c in enumerate(cells):
                    if c_idx >= n_cols:
                        break
                    dcell = tbl.cell(r_idx, c_idx)
                    dcell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                    set_cell_margins(dcell, top=75, bottom=75, left=95, right=95)
                    if is_header:
                        set_cell_background(dcell, "1E3A8A")
                    elif is_highlight:
                        set_cell_background(dcell, "EFF6FF")
                    elif r_idx % 2 == 0:
                        set_cell_background(dcell, "F8FAFC")

                    cp = dcell.paragraphs[0]
                    cp.paragraph_format.space_before = Pt(1)
                    cp.paragraph_format.space_after = Pt(1)
                    cp.paragraph_format.line_spacing = 1.22

                    raw_txt = c.get_text(strip=True)
                    if not is_header and is_center_cell(raw_txt):
                        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    elif not is_header and is_numeric_cell(raw_txt):
                        cp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                    else:
                        cp.alignment = WD_ALIGN_PARAGRAPH.LEFT

                    add_rich_nodes_to_paragraph(
                        cp,
                        c,
                        base_size=8.6 if n_cols >= 7 else 9.0,
                        base_bold=True if (is_header or is_highlight) else False,
                        base_color=(255, 255, 255) if is_header else (15, 23, 42),
                    )
            spacer = doc.add_paragraph()
            spacer.paragraph_format.space_before = Pt(0)
            spacer.paragraph_format.space_after = Pt(6)

        # Figures (both regular PNG/JPG and rendered SVG diagrams)
        elif tname == "figure":
            is_svg_fig = "svg-figure" in cls
            is_demo_fig = "demo-figure" in cls

            if is_svg_fig:
                top_cap = elem.find("div", class_="svg-caption-top")
                if top_cap:
                    p_top = doc.add_paragraph()
                    p_top.paragraph_format.space_before = Pt(8)
                    p_top.paragraph_format.space_after = Pt(4)
                    p_top.paragraph_format.keep_with_next = True
                    add_rich_nodes_to_paragraph(p_top, top_cap, base_size=9.3, base_color=(30, 58, 138))
                img_file = svg_png_paths[svg_counter]
                svg_counter += 1
                width_in = Inches(6.5)
            else:
                img_file = img_paths[img_counter]
                img_counter += 1
                width_in = Inches(5.0) if is_demo_fig else Inches(6.5)

            p_img = doc.add_paragraph()
            p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_img.paragraph_format.space_before = Pt(6)
            p_img.paragraph_format.space_after = Pt(4)
            p_img.paragraph_format.keep_with_next = True
            run_img = p_img.add_run()
            run_img.add_picture(str(img_file), width=width_in)

            figcap = elem.find("figcaption")
            if figcap:
                p_cap = doc.add_paragraph()
                p_cap.paragraph_format.space_before = Pt(2)
                p_cap.paragraph_format.space_after = Pt(12)
                p_cap.paragraph_format.line_spacing = 1.32
                add_rich_nodes_to_paragraph(p_cap, figcap, base_size=9.1, base_color=(51, 65, 85))

        # Lists
        elif tname in ("ul", "ol"):
            is_ordered = tname == "ol"
            for l_idx, li in enumerate(elem.find_all("li", recursive=False), start=1):
                p = doc.add_paragraph()
                p.paragraph_format.left_indent = Mm(6)
                p.paragraph_format.space_before = Pt(2)
                p.paragraph_format.space_after = Pt(4)
                p.paragraph_format.line_spacing = 1.42
                prefix = f"{l_idx}. " if is_ordered else "• "
                r_pre = p.add_run(prefix)
                set_east_asian_font(r_pre, size_pt=10.2, bold=True, color_rgb=(30, 58, 138))
                add_rich_nodes_to_paragraph(p, li, base_size=10.2, base_color=(15, 23, 42))

        # Normal paragraph / table title
        elif tname == "p":
            is_tbl_title = "table-title" in cls
            p = doc.add_paragraph()
            if is_tbl_title:
                p.paragraph_format.space_before = Pt(12)
                p.paragraph_format.space_after = Pt(4)
                p.paragraph_format.keep_with_next = True
                add_rich_nodes_to_paragraph(p, elem, base_size=10.4, base_bold=True, base_color=(30, 58, 138))
            else:
                p.paragraph_format.space_before = Pt(2)
                p.paragraph_format.space_after = Pt(7)
                p.paragraph_format.line_spacing = 1.48
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                add_rich_nodes_to_paragraph(p, elem, base_size=10.2, base_color=(15, 23, 42))

    doc.save(str(DOCX_PATH))
    print(f"[OK] Saved Word document -> {DOCX_PATH} ({DOCX_PATH.stat().st_size:,} bytes)")
    print(f"     Embedded regular images: {img_counter}/8 | Rendered SVG images: {svg_counter}/2")


if __name__ == "__main__":
    build_docx()
