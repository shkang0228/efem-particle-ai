# -*- coding: utf-8 -*-
"""범용 EFEM AI PPT → docs/다른_EFEM에도_쓰는_AI.pptx   python src/deck_any.py"""
import glob
from deck_kit import *

def bars(s, x, y, w, h, cats, ser, cols, fmt, mx, legend=False):
    cd = CategoryChartData(); cd.categories = cats
    for nm, v in ser: cd.add_series(nm, v)
    ch = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, I(x), I(y), I(w), I(h), cd).chart; ch.has_title = False; ch.font.size = Pt(15); ch.font.name = "맑은 고딕"; ch.has_legend = legend
    if legend: from pptx.enum.chart import XL_LEGEND_POSITION as Q; ch.legend.position = Q.TOP; ch.legend.include_in_layout = False
    p = ch.plots[0]; p.gap_width = 70; p.overlap = -5; p.has_data_labels = True; d = p.data_labels; d.font.size = Pt(18); d.font.bold = True; d.number_format = fmt; d.number_format_is_linked = False; d.position = XL_LABEL_POSITION.OUTSIDE_END
    ch.value_axis.visible = False; ch.value_axis.has_major_gridlines = False; ch.value_axis.minimum_scale = 0; ch.value_axis.maximum_scale = mx; ch.category_axis.format.line.color.rgb = C(LINE)
    for i, q in enumerate(p.series):
        if len(ser) > 1: q.format.fill.solid(); q.format.fill.fore_color.rgb = C(cols[i])
        else:
            for k, col in enumerate(cols): f = q.points[k].format.fill; f.solid(); f.fore_color.rgb = C(col)

G = "A9B4C0"; K = [r for f in sorted(glob.glob(os.path.join(R, "results", "any_efem_check?.json"))) for r in json.load(open(f, encoding="utf-8"))]; E = ["2포트 소형", "3포트 깊은형", "4포트 대형"]
v = lambda e, w, k="GPU_배출": next(r[k] for r in K if r["EFEM"] == e and r["안"] == w)
dn = [round((1 - v(e, "추천 후") / v(e, "추천 전")) * 100) for e in E]

s = slide(None, "치수가 다른 EFEM에도 쓰는 바닥판 추천 AI"); s.shapes.title.top = I(2.3); s.shapes.title.height = I(1); s.shapes.title.text_frame.paragraphs[0].runs[0].font.size = Pt(40)
text(s, .7, 3.4, 11.5, .6, "가상 EFEM 1,000대를 GPU로 계산하고 배웠습니다", 24); text(s, .7, 6.5, 11, .4, "1차 프로젝트 · AI 기반 ATM Robot·LPM Unit 설계·해석 자동화 · 2조", 14, SUB); rect(s, .7, 2.1, 1.6, .07, TEAL)

s = slide(None, "200건 AI는 우리 EFEM만, 1,000건 AI는 다른 EFEM도 압니다")
T = [("", "처음 만든 AI (200건)", "이번에 만든 AI (1,000건)"), ("EFEM 모양", "우리 EFEM 1대, 실제 부품 7,520개 배치", "가상 EFEM 1,000대, 큰 상자 몇 개로 단순화"), ("바꾼 조건", "풍속·구멍·로봇 위치·높이·먼지 크기", "깊이·높이·로드포트 수까지 12가지"), ("계산 칸 크기", "2 cm", "4 cm (빠르게 많이 계산)"), ("잘하는 일", "우리 바닥판을 정밀하게 고르기", "새 EFEM의 첫 설계를 바로 잡기")]
t = s.shapes.add_table(5, 3, I(.7), I(1.7), I(11.95), I(4.6)).table
for j, w in enumerate((2.15, 4.6, 5.2)): t.columns[j].width = I(w)
for i, row in enumerate(T):
    for j, x in enumerate(row):
        c = t.cell(i, j); c.text = x; c.vertical_anchor = MSO_ANCHOR.MIDDLE; c.fill.solid(); c.fill.fore_color.rgb = C(NAVY if i == 0 else "E3F3F1" if j == 2 else "FFFFFF")
        for r in c.text_frame.paragraphs[0].runs: r.font.size = Pt(18); r.font.name = "맑은 고딕"; r.font.bold = i == 0 or j == 0; r.font.color.rgb = C("FFFFFF" if i == 0 else NAVY if j == 0 else INK)

s = slide(None, "치수를 바꿔 가며 가상 EFEM을 자동으로 만들었습니다")
pic(s, "any_mosaic.png", .6, 1.4, 12.1, 5.1); text(s, .7, 6.6, 11.3, .5, "학습에 쓴 EFEM 중 60대를 위에서 본 모습입니다. 네모 = 로봇, 아래 = 로드포트, 색이 진할수록 먼지가 늦게 빠집니다.", 14, SUB)

s = slide(None, "파이썬이 조건을 뽑고, 계산하고, 한 줄씩 저장합니다")
def code(x, y, w, h, L, size):
    b = rect(s, x, y, w, h, "1B2430"); f = b.text_frame; f.word_wrap = False; f.margin_left = f.margin_top = I(.18); f.vertical_anchor = MSO_ANCHOR.TOP
    for k, l in enumerate(L):
        p = f.paragraphs[0] if k == 0 else f.add_paragraph(); p.alignment = PP_ALIGN.LEFT; r = p.add_run(); r.text = l; r.font.size = Pt(size); r.font.name = "Consolas"; r.font.color.rgb = C("8FA3B8" if l.strip().startswith("#") else "E6EDF3")
        r._r.get_or_add_rPr().append(r._r.makeelement("{http://schemas.openxmlformats.org/drawingml/2006/main}ea", {"typeface": "맑은 고딕"}))
src = open(os.path.join(R, "src", "gen_efem.py"), encoding="utf-8").read().split("\n"); a = next(i for i, l in enumerate(src) if l.startswith("def lhs"))
text(s, .7, 1.45, 8, .4, "조건 뽑기: src/gen_efem.py 의 실제 코드", 15, NAVY, True); code(.7, 1.9, 11.9, 2.35, src[a:a + 9], 14)
log = [l.rstrip() for l in open(os.path.join(R, "results", "run_log_1000.txt"), encoding="utf-8", errors="replace") if "배기" in l][:5]
text(s, .7, 4.45, 8, .4, "실행 기록: 한 줄이 EFEM 1대", 15, NAVY, True); code(.7, 4.9, 11.9, 1.6, log, 13); text(s, .7, 6.62, 11.9, .4, "코드는 AI와 함께 작성했습니다. 엘리스 클라우드 GPU와 내 PC GPU가 나눠 계산했습니다.", 13, SUB)

s = slide(None, "1,000건 중 믿을 수 있는 847건만 가르쳤습니다")
for k, (a_, b_, c_, col) in enumerate((("1,000건", "계산 완료", "성립하지 않거나 계산이 터진 58건은 새 조건으로 대체", NAVY), ("−105건", "공기량이 안 맞음", "들어간 바람과 나간 바람이 5% 넘게 차이", "7A8794"), ("−48건", "바람이 안정되지 않음", "계산이 끝날 때까지 흐름이 계속 흔들림", "7A8794"), ("847건", "AI 학습에 사용", "나머지는 버림", TEAL))):
    x = .7 + k * 3.05; rect(s, x, 2.1, 2.75, .06, col); text(s, x, 2.4, 2.8, .9, a_, 38, col, True); text(s, x, 3.35, 2.75, .5, b_, 18, INK, True); text(s, x, 3.9, 2.7, 1.5, c_, 16, SUB)
text(s, .7, 5.9, 11.9, .6, "버린 이유를 기준으로 정해 두었기 때문에, 나중에 데이터를 더 쌓아도 같은 기준으로 거를 수 있습니다.", 16)

s = slide(None, "처음 보는 EFEM의 배출시간을 평균 0.7초 차이로 맞힙니다")
pic(s, "any_scatter.png", .7, 1.45, 6.3, 5.4); stats(s, 7.7, 1.6, 4.9, [("R² 0.81", "평균 배출시간: 1이면 완벽"), ("R² 0.72", "안 빠진 먼지: 로그값 기준, 순서를 볼 때만 참고"), ("위험도는 뺌", "우리 EFEM 시험에서 순서도 맞지 않아 프로그램에 넣지 않음")])
text(s, 7.7, 6.3, 4.9, .6, "5겹 교차검증: 한 점이 EFEM 1대이고, 그 EFEM을 빼고 배운 AI로 예측", 13, SUB)

s = slide(None, "실제 EFEM에는 5~10건만 계산해 맞춰 쓰면 됩니다")
text(s, .7, 1.45, 7.6, .4, "우리 EFEM 배출시간 예측 R² (학습에 안 쓴 데이터)", 16, INK, True); bars(s, .7, 1.9, 7.6, 4.8, ["그대로 사용", "5건으로 보정", "10건으로 보정", "이 AI 없이\n10건만 사용"], [("R²", (.18, .68, .74, .55))], (G, TEAL, TEAL, G), "0.00", .9)
text(s, 8.8, 2.0, 3.9, 4.5, ["**가상 EFEM은 실제보다 단순합니다**", "그대로 쓰면 값은 어긋나도 좋은 순서는 맞습니다(순위 상관 0.88).", "실제 부품 배치로 5~10건만 계산하면 값도 맞출 수 있습니다.", "이 시험은 우리 EFEM 1대로만 했습니다."], 17)

s = slide(None, "치수를 넣으면 바로 예측하고 구멍을 추천합니다")
pic(s, "any_efem.png", .6, 1.4, 8.4, 5.5); text(s, 9.3, 1.7, 3.4, 5, ["**① 치수 입력**", "로드포트 수, 깊이, 높이, 로봇 위치", "**② 구멍 추천**", "압력손실 한도 안에서 가장 빨리 빠지는 구멍을 고름", "**③ GPU로 확인**", "버튼을 누르면 약 1분 안에 다시 계산해 AI 값과 비교"], 17)

s = slide(None, f"추천대로 바꾸니 세 EFEM 모두 {min(dn)}~{max(dn)}% 빨리 빠졌습니다")
text(s, .7, 1.45, 8, .4, "평균 배출시간 [초], GPU로 다시 계산한 값", 16, INK, True); bars(s, .7, 1.85, 7.9, 4.9, E, [("추천 전 (앞뒤 구멍 22%)", [v(e, "추천 전") for e in E]), ("추천 후 (앞 50%, 뒤 10%)", [v(e, "추천 후") for e in E])], (G, TEAL), "0.0", 7, True)
er = [v(e, w, "AI_배출") - v(e, w) for e in E for w in ("추천 전", "추천 후")]
text(s, 9.0, 1.9, 3.7, 4.8, ["**로드포트 쪽은 크게, 안쪽은 작게**", "세 EFEM 모두 같은 방향이 나왔고, 우리 EFEM 추천안과도 같습니다.", f"AI는 {min(er):.1f}~{max(er):.1f}초 느리게 예측했지만 어느 쪽이 나은지는 모두 맞혔습니다.", "조건: 풍속 0.36 m/s, 먼지 0.5 µm, 로봇 가운데"], 17)

s = slide(None, "쓸 수 있는 범위를 정해 두었습니다")
for k, (h, L) in enumerate((("써도 되는 곳", ["새 EFEM의 첫 바닥판 구멍 잡기", "여러 설계 중 나은 것 고르기", "로드포트 2~4대, 깊이 0.6~1.0 m, 높이 1.5~2.0 m"]), ("꼭 확인할 것", ["최종안은 실제 부품 배치로 GPU 재계산", f"앞판에는 보강 리브가 필수: NFX로 {nfx('k_hole')[1]:.0f} → {max(nfx('k_rib')[1], nfx('k_riboff')[1]):.0f} MPa (항복 205)", "바람이 바뀌면 팬 여유도 확인"]), ("다음에 할 일", ["실제 EFEM을 1~2대 더 시험", "로봇과 벽이 걸리는 배치를 계산 전에 걸러 내기"]))):
    x = .7 + k * 4.1; rect(s, x, 1.7, 3.75, .06, (TEAL, NAVY, G)[k]); text(s, x, 1.95, 3.75, .5, h, 22, NAVY, True); text(s, x, 2.75, 3.75, 4, L, 19)
o = os.path.join(D, "다른_EFEM에도_쓰는_AI.pptx"); P.save(o); print(o)
