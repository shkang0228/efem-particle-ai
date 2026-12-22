# -*- coding: utf-8 -*-
"""PPT 두 개(deck_l0l4, deck_any)가 같이 쓰는 도구: 흰 바탕·남색 제목·청록 강조"""
import json, keyword, os, re
from PIL import Image
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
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

def code(s, x, y, w, h, fn, lines, size=14):
    """어두운 편집기 모양 상자에 fn 의 해당 줄을 줄 번호와 함께 그대로"""
    src = open(os.path.join(R, "learn", fn), encoding="utf-8").read().split("\n")
    rect(s, x, y, w, h, "1E1E1E"); text(s, x + .15, y + .04, w - .3, .3, f"learn/{fn}   직접 입력한 코드 중 핵심 줄", 12, "9CDCFE", True)
    f = s.shapes.add_textbox(I(x + .15), I(y + .32), I(w - .2), I(h - .35)).text_frame; f.margin_left = f.margin_top = f.margin_right = f.margin_bottom = 0
    cut = min(len(src[i - 1]) - len(src[i - 1].lstrip()) for i in lines)
    for k, i in enumerate(lines):
        p = f.paragraphs[0] if k == 0 else f.add_paragraph()
        for t in [f"{i:>3}  "] + re.findall(r'"[^"]*"|\w+|\s+|.', src[i - 1][cut:]):
            r = p.add_run(); r.text = t; r.font.size = Pt(size); r.font.name = "Consolas"
            r.font.color.rgb = C("858585" if t.endswith("  ") and t.strip().isdigit() else "CE9178" if t[0] == '"' else "C586C0" if keyword.iskeyword(t) else "B5CEA8" if t[0].isdigit() else "D4D4D4")

def result_slide(bare, rib, off, num=False, title="남는 먼지를 줄였고, SOLIDWORKS와 NFX로 검증했습니다"):
    """개선 효과 + SOLIDWORKS·NFX 검증 (조 PPT 와 엘리스 PPT 가 같이 씀)"""
    s = slide(None, title)
    if not num: s.shapes[-1].text_frame.clear()
    for x, img, crop, h, d in ((.7, None, None, "안 빠진 먼지 최악 54% 감소", "먼지 12만 개 중 21,672개 → 9,996개. 6조건 평균은 35% 감소(GPU 재계산). 팬 동력 추정값은 122 → 233 W로 증가"),
                               (4.85, "sw_compare.png", (.01, .155, .385, .02), "유동: 평균 속력 차이 1.6%", "왼쪽 GPU 계산, 오른쪽 SOLIDWORKS Flow. 먼저 나온 200건 AI 안의 판으로 비교"),
                               (9.0, None, None, f"강도: {bare[1]:.0f} → {max(rib[1], off[1]):.0f} MPa", "midas NFX 실제 화면. 위는 구멍만 뚫은 앞판, 아래는 보강 리브 추가(기준 205 MPa). 3 mm SUS304, 한 발 1,000 N 가정")):
        if img: pic(s, img, x, 1.45, 3.85, 3.1, crop)
        text(s, x, 4.75, 3.85, .4, h, 18, TEAL, True); text(s, x, 5.2, 3.85, 1.2, d, 14, SUB)
    pic(s, "nfx_hole.png", 9.0, 1.4, 3.85, 1.62, (.09, .055, 0, .075)); pic(s, "nfx_rib.png", 9.0, 3.08, 3.85, 1.62, (.09, .055, 0, .075))
    Q = json.load(open(os.path.join(R, "results", "ai_report.json"), encoding="utf-8"))["재확인"]; V = {k: [c["시뮬"]["안빠진먼지"] for c in Q[k]] for k in ("기준안", "추천안")}
    cd = CategoryChartData(); cd.categories = ["6조건 평균", "최악 조건"]
    for k, n_ in (("기준안", "기준안"), ("추천안", "AI 최종안")): cd.add_series(n_, (sum(V[k]) / 6, max(V[k])))
    ch = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, I(.7), I(1.4), I(3.85), I(3.2), cd).chart; ch.has_title = False; ch.has_legend = True; ch.legend.position = XL_LEGEND_POSITION.TOP; ch.legend.include_in_layout = False; ch.font.size = Pt(13); ch.font.name = "맑은 고딕"
    pl = ch.plots[0]; pl.gap_width = 60; pl.overlap = -5; pl.has_data_labels = True; pl.data_labels.font.size = Pt(15); pl.data_labels.font.bold = True; pl.data_labels.number_format = '0.0"%"'; pl.data_labels.number_format_is_linked = False; pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
    ch.value_axis.visible = False; ch.value_axis.has_major_gridlines = False; ch.value_axis.minimum_scale = 0; ch.value_axis.maximum_scale = 21; ch.category_axis.format.line.color.rgb = C(LINE)
    for q, c_ in zip(pl.series, ("A9B4C0", TEAL)): q.format.fill.solid(); q.format.fill.fore_color.rgb = C(c_)
    text(s, .7, 6.65, 12, .5, "최종 바닥판: FFU 0.42 m/s, Ø10 구멍, 간격 앞 13.5 / 뒤 30 mm, 보강 리브 6×40. 제작용 STEP까지 자동 생성", 15, INK, True)
