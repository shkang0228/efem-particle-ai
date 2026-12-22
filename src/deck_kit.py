# -*- coding: utf-8 -*-
"""PPT 두 개(deck_l0l4, deck_any)가 같이 쓰는 도구: 흰 바탕·남색 제목·청록 강조"""
import json, os
from PIL import Image
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches as I, Pt
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = os.path.join(R, "docs"); C = lambda h: RGBColor.from_string(h)
NAVY, TEAL, INK, SUB, PALE, LINE = "14305A", "0E8A7D", "1F2933", "5F6B76", "EEF3F8", "C9D3DE"
P = Presentation(); P.slide_width, P.slide_height = I(13.333), I(7.5); n = 0

def nfx(case):
    """NFX 결과 로그에서 (최대 처짐 mm, 최대 응력 MPa)"""
    import re; t = open(os.path.join(R, "nfx_check", "plate", f"PLT_{case}_{case}.log"), encoding="utf-8", errors="ignore").read()
    return abs(float(re.search(r"TRANSLATION\s*:\s*(\S+?)\(", t)[1])), float(re.search(r"(\S+)\(2D:", t)[1])

def text(s, x, y, w, h, t, size=18, color=INK, bold=False, align=None, anchor=None):
    f = s.shapes.add_textbox(I(x), I(y), I(w), I(h)).text_frame; f.word_wrap = True; f.margin_left = f.margin_right = f.margin_top = f.margin_bottom = 0
    if anchor: f.vertical_anchor = anchor
    for k, l in enumerate(t if isinstance(t, list) else [t]):
        p = f.paragraphs[0] if k == 0 else f.add_paragraph(); p.space_after = Pt(size * .45)
        if align: p.alignment = align
        for j, q in enumerate(l.split("**")):                       # **굵게**
            r = p.add_run(); r.text = q; r.font.size = Pt(size); r.font.bold = bold or j % 2 == 1; r.font.color.rgb = C(color); r.font.name = "맑은 고딕"
            r._r.get_or_add_rPr().append(r._r.makeelement("{http://schemas.openxmlformats.org/drawingml/2006/main}ea", {"typeface": "맑은 고딕"}))

def rect(s, x, y, w, h, fill):
    b = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, I(x), I(y), I(w), I(h)); b.fill.solid(); b.fill.fore_color.rgb = C(fill); b.line.fill.background(); b.shadow.inherit = False; return b

def pic(s, name, x, y, w, h, crop=None):
    p = os.path.join(D, name); iw, ih = Image.open(p).size
    if crop: iw, ih = iw * (1 - crop[0] - crop[2]), ih * (1 - crop[1] - crop[3])
    k = min(w / iw, h / ih); q = s.shapes.add_picture(p, I(x + (w - iw * k) / 2), I(y + (h - ih * k) / 2), I(iw * k), I(ih * k))
    if crop: q.crop_left, q.crop_top, q.crop_right, q.crop_bottom = crop

def slide(level, title):
    global n; n += 1; s = P.slides.add_slide(P.slide_layouts[5]); t = s.shapes.title
    x = .7
    if level: b = rect(s, .7, .55, .95, .62, TEAL); f = b.text_frame; f.text = level; f.paragraphs[0].alignment = PP_ALIGN.CENTER; f.paragraphs[0].runs[0].font.size = Pt(22); f.paragraphs[0].runs[0].font.bold = True; f.paragraphs[0].runs[0].font.name = "맑은 고딕"; x = 1.9
    t.left, t.top, t.width, t.height = I(x), I(.45), I(12.6 - x), I(.82); f = t.text_frame; f.text = title; f.vertical_anchor = MSO_ANCHOR.MIDDLE; f.margin_left = 0; p = f.paragraphs[0]; p.alignment = PP_ALIGN.LEFT
    r = p.runs[0]; r.font.size = Pt(28); r.font.bold = True; r.font.color.rgb = C(NAVY); r.font.name = "맑은 고딕"
    r._r.get_or_add_rPr().append(r._r.makeelement("{http://schemas.openxmlformats.org/drawingml/2006/main}ea", {"typeface": "맑은 고딕"}))
    text(s, 12.1, 7.02, .6, .3, str(n), 11, SUB, align=PP_ALIGN.RIGHT); return s

def stats(s, x, y, w, items, gap=1.55):
    for k, (v, l) in enumerate(items): text(s, x, y + k * gap, w, .7, v, 32, TEAL, True); text(s, x, y + k * gap + .66, w, .7, l, 15, SUB)
