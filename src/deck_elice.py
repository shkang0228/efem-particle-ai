# -*- coding: utf-8 -*-
"""엘리스 제출용 10장 → docs/엘리스_제출용_EFEM_먼지AI.pptx   python src/deck_elice.py
코드 줄은 learn/my_*.py 에서 그대로 읽어 옴 (직접 입력한 파일, 1~4단계)"""
from deck_kit import *
import keyword, re
Q = json.load(open(os.path.join(R, "results", "ai_report.json"), encoding="utf-8")); OLD = Q["이전_추천안_200건"]["재확인"]
def six(rows):
    v = [r["시뮬"] for r in rows]; a = [x["안빠진먼지"] for x in v]
    return max(a), sum(a) / len(a), sum(x["위험도"] for x in v) / len(v)
B, M, N = six(Q["재확인"]["기준안"]), six(OLD), six(Q["재확인"]["추천안"])
bare, rib, off = nfx("k_hole"), nfx("k_rib"), nfx("k_riboff")

def code(s, x, y, w, h, fn, lines):
    """어두운 편집기 모양 상자에 fn 의 해당 줄을 줄 번호와 함께 그대로"""
    src = open(os.path.join(R, "learn", fn), encoding="utf-8").read().split("\n")
    rect(s, x, y, w, h, "1E1E1E"); text(s, x + .2, y + .1, w - .4, .3, f"learn/{fn}   직접 입력한 코드 중 핵심 줄", 12, "9CDCFE", True)
    f = s.shapes.add_textbox(I(x + .15), I(y + .45), I(w - .2), I(h - .5)).text_frame; f.margin_left = f.margin_top = f.margin_right = f.margin_bottom = 0
    cut = min(len(src[i - 1]) - len(src[i - 1].lstrip()) for i in lines)
    for k, i in enumerate(lines):
        p = f.paragraphs[0] if k == 0 else f.add_paragraph()
        for t in [f"{i:>3}  "] + re.findall(r'"[^"]*"|\w+|\s+|.', src[i - 1][cut:]):
            r = p.add_run(); r.text = t; r.font.size = Pt(14); r.font.name = "Consolas"
            r.font.color.rgb = C("858585" if t.endswith("  ") and t.strip().isdigit() else "CE9178" if t[0] == '"' else "C586C0" if keyword.iskeyword(t) else "B5CEA8" if t[0].isdigit() else "D4D4D4")

def step(no, title, img, crop, fn, lines, mean, out):
    s = slide(f"코드 {no}", title); b = s.shapes[1].text_frame; b.word_wrap = False; b.paragraphs[0].runs[0].font.size = Pt(18); pic(s, img, .5, 1.35, 12.3, 3.15, crop)
    code(s, .7, 4.65, 8.6, 2.3, fn, lines)
    text(s, 9.6, 4.68, 3.2, .3, "이 코드가 하는 일", 13, SUB, True); text(s, 9.6, 5.0, 3.2, 1.0, mean, 15)
    text(s, 9.6, 6.0, 3.2, .3, "실행 결과", 13, SUB, True); text(s, 9.6, 6.28, 3.2, .7, out, 17, TEAL, True)

SC = (.008, .01, .008, .215)                                          # drain_view.png 에서 카드 3장 부분
s = slide(None, "EFEM 속 먼지를 AI로 줄이기"); t = s.shapes.title; t.top = I(.7); t.height = I(1); t.text_frame.paragraphs[0].runs[0].font.size = Pt(44)
text(s, .7, 1.75, 11.9, .5, "직접 입력한 파이썬 코드에서 시작해, 바닥판 추천과 검증까지", 22); pic(s, "drain_view.png", .7, 2.35, 11.95, 4.1, SC)
text(s, .7, 6.75, 11, .4, "1차 프로젝트 · AI 기반 ATM Robot·LPM Unit 설계·해석 자동화 · 2조", 14, SUB)

s = slide(None, "엘리스 GPU로 20시간 걸릴 해석을 약 2시간으로 줄였습니다")
cd = CategoryChartData(); cd.categories = ["CPU 16스레드", "학원 PC RTX 3060", "엘리스 A100"]; cd.add_series("해석 200건 시간", (20.2, 3.1, 1.8))
text(s, .7, 1.5, 6.6, .4, "바람 + 먼지 해석 200건에 걸리는 시간", 16, INK, True)
ch = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, I(.7), I(1.9), I(6.6), I(3.7), cd).chart; ch.has_legend = False; ch.has_title = False; ch.font.size = Pt(15); ch.font.name = "맑은 고딕"
pl = ch.plots[0]; pl.gap_width = 70; pl.has_data_labels = True; pl.data_labels.font.size = Pt(20); pl.data_labels.font.bold = True; pl.data_labels.number_format = '0.0"시간"'; pl.data_labels.number_format_is_linked = False; pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
ch.value_axis.visible = False; ch.value_axis.has_major_gridlines = False; ch.value_axis.minimum_scale = 0; ch.value_axis.maximum_scale = 23; ch.category_axis.format.line.color.rgb = C(LINE)
for k, col in enumerate(("A9B4C0", "A9B4C0", TEAL)): q = pl.series[0].points[k].format.fill; q.solid(); q.fore_color.rgb = C(col)
stats(s, 7.9, 1.5, 4.9, [("344 MB → 약 1 MB", "CAD 대신 부품 위치와 크기만 서버에 올림"), ("200건 + 1,000건", "우리 EFEM + 가상 EFEM. 학원 PC와 나눠 계산"), ("10.5배", "해석 1건 실측: CPU 364초, A100 34.5초")], 1.4)
for k, h in enumerate(("CAD 형상", "GPU 해석", "AI 학습", "바닥판 추천", "GPU 재계산·검증")):
    b = rect(s, .7 + k * 2.42, 5.95, 2.2, .62, TEAL if k in (1, 4) else PALE); f = b.text_frame; f.text = h; q = f.paragraphs[0]; q.alignment = PP_ALIGN.CENTER; q.runs[0].font.size = Pt(16); q.runs[0].font.bold = True; q.runs[0].font.name = "맑은 고딕"; q.runs[0].font.color.rgb = C("FFFFFF" if k in (1, 4) else NAVY)
text(s, .7, 6.72, 11.2, .4, "초록색이 GPU를 쓴 단계입니다. AI 학습은 약 1초라 CPU로도 충분했습니다. 막대는 1건 평균 시간을 200건으로 환산한 값입니다.", 13, SUB)

step(1, "실제 EFEM 부품을 2 cm 칸으로 바꿨습니다", "practice/viz1.png", (0, .08, 0, 0), "my_01.py", [13, 14, 15, 16, 17, 18, 21], "부품이 차지한 칸을 '막힘'으로 칠합니다. 속이 빈 큰 틀은 건너뜁니다.", "막힌 칸 84.9% → 27.2%")
step(2, "먼지는 혼자서는 거의 떨어지지 않습니다", "practice/viz2.png", (0, .08, 0, 0), "my_01.py", [48, 49, 52, 53, 54, 55], "0.5 µm 먼지 1,000개를 0.01초씩 10초 동안 움직입니다.", "10초에 0.074 mm 낙하")
step(3, "바람을 넣으면 먼지가 바닥 구멍으로 빠집니다", "practice/viz3.png", (0, .083, 0, .478), "my_03.py", [11, 12, 13, 14, 15, 16], "바람으로 내려보내고, 구멍에 닿은 먼지를 셉니다. 주황 띠는 로봇 뒤 소용돌이입니다.", "0.3 m/s, 40초 뒤 5.2% 남음")
step(4, "조건을 바꿔 가며 알아서 계산하고 저장합니다", "practice/viz4.png", (0, .08, 0, 0), "my_04.py", [17, 18, 19, 20, 22, 24], "풍속을 바꿔 10번 계산합니다. 끊겨도 끝난 것은 건너뜁니다.", "10건 저장, 이어하기 확인")

s = slide(None, "같은 구조를 GPU로 키워 1,000대를 계산하고 AI가 배웠습니다")
pic(s, "any_mosaic.png", .6, 1.45, 7.3, 4.6); text(s, .7, 6.2, 7.1, .7, "가상 EFEM 1,000대 중 60대를 위에서 본 모습. 색이 진할수록 먼지가 늦게 빠집니다.", 15, SUB)
pic(s, "any_scatter.png", 8.2, 1.45, 4.6, 4.3); text(s, 8.2, 5.85, 4.6, .4, "배출시간 R² 0.81, 평균 오차 0.70초", 19, TEAL, True); text(s, 8.2, 6.3, 4.6, .7, "점이 선에 가까울수록 정확합니다. 품질 기준을 통과한 847대로 학습했습니다.", 14, SUB)

s = slide(None, "먼지가 99% 빠지는 시간이 164초에서 81초로 줄었습니다")
pic(s, "drain.gif", .5, 1.4, 9.2, 5.1)                                 # 슬라이드 쇼에서 움직임
for k, (h, a, v, col) in enumerate((("기준안", "164초", B, SUB), ("AI 200건 학습", "86초", M, "2A5FA8"), ("AI 1,000건 최종", "81초", N, TEAL))):
    y = 1.45 + k * 1.72; text(s, 9.95, y, 3.1, .35, h, 16, col, True); text(s, 9.95, y + .33, 3.1, .5, a, 28, col, True)
    text(s, 9.95, y + .86, 3.1, .6, [f"안 빠진 먼지 최악 {v[0]:.1f}%", f"웨이퍼 위 위험도 {v[2]:.1f}"], 13)
text(s, .7, 6.55, 11.3, .7, "큰 숫자는 한 번 뿌린 먼지 2,400개가 99% 빠지는 시간(5번 계산한 평균, 영상은 그중 1번. 로봇 오른쪽 끝, 0.5 µm). 아래 두 값은 GPU 6조건 결과이며 낮을수록 좋습니다. 최종안의 위험도는 200건 안보다 높습니다.", 13, SUB)

s = slide(None, "개선 전과 후: 로드포트 쪽 먼지가 바닥으로 곧게 빠집니다")
pic(s, "3d_before.png", .5, 1.9, 3.7, 4.3); pic(s, "3d_after.png", 4.3, 1.9, 3.7, 4.3); text(s, .7, 1.45, 3.5, .4, "개선 전", 20, SUB, True); text(s, 4.5, 1.45, 3.5, .4, "AI 추천안", 20, TEAL, True); pic(s, "before_after.png", 8.1, 1.6, 4.9, 3.0)
text(s, 8.3, 4.8, 4.5, 1.6, ["평균 11,404 → 7,368개 (**35% 감소**)", "최악 21,672 → 9,996개 (**54% 감소**)", f"팬 동력 추정값은 122 → {Q['추천안']['동력_W']:.0f} W로 증가"], 17)
text(s, .7, 6.5, 11.2, .5, "왼쪽 그림의 자홍색 선이 먼지 경로입니다. 오른쪽 그래프: 먼지 120,000개 중 40초 뒤 안 빠진 개수, 6조건 GPU 계산.", 13, SUB)

s = slide(None, "다른 프로그램 두 개로 다시 확인했습니다")
pic(s, "sw_compare.png", .5, 1.35, 6.1, 4.0, (.01, .155, .385, .02)); pic(s, "plate_nfx.png", 6.8, 1.35, 6.1, 4.0, (.53, .17, .01, .01))
text(s, .7, 5.45, 5.8, .4, "SOLIDWORKS Flow: 평균 속력 차이 1.6%", 19, TEAL, True); text(s, 6.95, 5.45, 5.8, .4, f"NFX: 리브를 넣어 {bare[1]:.0f} → {max(rib[1], off[1]):.0f} MPa", 19, TEAL, True)
text(s, .7, 5.95, 5.8, 1, "하강 속도 상관 0.93. 비교한 판은 AI 200건 안이며, 최종판으로는 아직 비교하지 않았습니다.", 14, SUB); text(s, 6.95, 5.95, 5.8, 1, "막대는 최대 처짐, 응력은 최종 앞판 값(항복 205 MPa). 3 mm SUS304에 한 발 1,000 N을 가정했습니다. 실제 장비 측정과의 비교는 아직 없습니다.", 14, SUB)
o = os.path.join(D, "엘리스_제출용_EFEM_먼지AI.pptx"); P.save(o); print(o, len(P.slides), "장", B, M, N)
