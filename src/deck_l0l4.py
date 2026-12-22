# -*- coding: utf-8 -*-
"""L0~L4 요약 PPT → docs/L0-L4_AI자동화_요약.pptx   python src/deck_l0l4.py"""
from deck_kit import *
Q = json.load(open(os.path.join(R, "results", "ai_report.json"), encoding="utf-8")); worst = lambda k: max(c["시뮬"]["안빠진먼지"] for c in Q["재확인"][k]); W = [worst(k) for k in ("기준안", "추천풍속_균일판", "추천안")]; A = Q["추천안"]
bare, rib, off = nfx("k_hole"), nfx("k_rib"), nfx("k_riboff"); PY = json.load(open(os.path.join(R, "nfx_check", "plate", "NFX_파이썬_비교.json"), encoding="utf-8")); dv = [abs(v["차이_퍼센트"]) for v in PY.values()]; OK = max(rib[1], off[1])

s = slide(None, "AI가 EFEM 바닥판을 추천하기까지"); s.shapes.title.top = I(2.3); s.shapes.title.height = I(1); s.shapes.title.text_frame.paragraphs[0].runs[0].font.size = Pt(44)
text(s, .7, 3.4, 11.5, .6, "평가 4번 AI·자동화 적용 수준: L0에서 L4까지", 24, INK); text(s, .7, 6.5, 11, .4, "1차 프로젝트 · AI 기반 ATM Robot·LPM Unit 설계·해석 자동화 · 2조", 14, SUB); rect(s, .7, 2.1, 1.6, .07, TEAL)

s = slide(None, "다섯 단계를 모두 거쳐 L4까지 왔습니다")
T = [("단계", "평가 기준", "우리가 한 일", "보여 줄 증거"), ("L0", "자동화 없음", "조건을 하나씩 손으로 바꿔 계산", "출발점"), ("L1", "생성형 AI 보조 + 사람 검증", "AI와 코드를 만들고 결과를 확인", "직접 찾은 형상 오류 2건"),
     ("L2", "파이썬 반복 자동화", "1,000가지 EFEM을 코드가 알아서 계산", "실행 기록, 입력한 코드"), ("L3", "데이터셋·GPU 학습·정확도", "GPU 해석 1,000건으로 AI 학습", "배출시간 R² 0.81"),
     ("L4", "설계→해석→AI→최적화 + 검증", "추천안을 재계산하고 다른 해석기로 확인", "SOLIDWORKS·NFX 비교")]
g = s.shapes.add_table(6, 4, I(.7), I(1.6), I(11.95), I(5)).table
for j, w in enumerate((1.0, 3.55, 4.4, 3.0)): g.columns[j].width = I(w)
for i, row in enumerate(T):
    for j, v in enumerate(row):
        c = g.cell(i, j); c.text = v; c.vertical_anchor = MSO_ANCHOR.MIDDLE; c.fill.solid(); c.fill.fore_color.rgb = C(NAVY if i == 0 else "E3F3F1" if i == 5 else "FFFFFF"); r = c.text_frame.paragraphs[0].runs[0]
        r.font.size = Pt(16); r.font.name = "맑은 고딕"; r.font.bold = i == 0 or j == 0; r.font.color.rgb = C("FFFFFF" if i == 0 else TEAL if j == 0 else INK)

s = slide("L1", "AI가 짠 코드를 그대로 믿지 않고 확인했습니다")
text(s, .7, 1.6, 5.6, 5, ["**CATIA 실제 형상과 비교해 직접 찾은 것**", "얼라이너 위 뚫린 천장이 막힌 판으로 계산됨 → 빼고 다시 계산", "전장칸을 막는 판금이 빠져 공기가 샘 → 되살려 다시 계산", "**계산 결과를 점검하며 고친 것**", "LPM 먼지가 벽 속에서 나옴 → 빈 칸에서만 나오게 수정", "뚫을 수 없는 자리까지 구멍이 남 → 바닥판의 68%만 열도록 수정"], 18)
pic(s, "practice/err_order.png", 6.9, 1.6, 5.7, 4.6); text(s, 6.9, 6.35, 5.7, .5, "직접 입력하다 만난 오류 화면: 변수를 만들기 전에 사용", 14, SUB, align=PP_ALIGN.CENTER)

s = slide("L2", "파이썬이 조건을 바꿔 가며 알아서 계산합니다")
pic(s, "practice/cap4.png", .7, 1.55, 6.4, 5.0); text(s, .7, 6.62, 6.4, .4, "직접 입력한 my_04.py와 실행 결과 (반복 계산 구조를 배우는 연습용)", 13, SUB)
stats(s, 7.7, 1.6, 4.9, [("1,000건", "치수·풍속·구멍·먼지 등 12가지를 바꿔 자동 계산"), ("이어서 계산", "한 건마다 저장해, 끊겨도 남은 것만 계산"), ("10.5배", "정밀 해석 1건: CPU 364초 → GPU A100 35초")])

s = slide("L3", "GPU 해석 1,000건을 배운 AI가 배출시간을 맞힙니다")
pic(s, "any_mosaic.png", .7, 1.75, 7.3, 4.2); text(s, .7, 6.15, 7.3, .7, "학습에 쓴 가상 EFEM 중 60대입니다. 색이 진할수록 먼지가 늦게 빠집니다. 공기량이 안 맞거나 바람이 안정되지 않은 153건은 뺐습니다.", 14, SUB)
stats(s, 8.4, 1.55, 4.3, [("R² 0.81", "평균 배출시간 (1이면 완벽), 평균 오차 0.70초"), ("R² 0.72", "안 빠진 먼지: 로그값 기준, 순서를 볼 때만 참고"), ("위험도는 예측 못 함", "순서도 맞지 않아 추천 기준에서 뺌")])
text(s, 8.4, 6.25, 4.3, .6, "847건, 5겹 교차검증: 학습에 쓰지 않은 데이터로만 채점", 13, SUB)

s = slide("L4", f"AI 추천 바닥판은 남는 먼지를 {W[0]:.0f}%에서 {W[2]:.0f}%로 줄였습니다")
cd = CategoryChartData(); cd.categories = ["기준안\n0.30 m/s, 앞뒤 20 mm", "풍속만 올림\n0.42 m/s, 앞뒤 20 mm", "AI 추천안\n0.42 m/s, 앞 13.5 / 뒤 30 mm"]; cd.add_series("최악 조건에서 안 빠진 먼지 [%]", [round(v, 1) for v in W])
ch = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, I(.7), I(1.95), I(6.7), I(4.7), cd).chart; ch.has_legend = False; ch.has_title = False; ch.font.size = Pt(14); ch.font.name = "맑은 고딕"
pl = ch.plots[0]; pl.gap_width = 70; pl.has_data_labels = True; pl.data_labels.font.size = Pt(20); pl.data_labels.font.bold = True; pl.data_labels.number_format = '0.0"%"'; pl.data_labels.number_format_is_linked = False; pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
ch.value_axis.visible = False; ch.value_axis.has_major_gridlines = False; ch.value_axis.minimum_scale = 0; ch.value_axis.maximum_scale = 21; ch.category_axis.format.line.color.rgb = C(LINE)
for k, col in enumerate(("A9B4C0", "A9B4C0", TEAL)): q = pl.series[0].points[k].format.fill; q.solid(); q.fore_color.rgb = C(col)
text(s, .7, 1.5, 6.7, .4, "가장 나쁜 조건에서 40초 뒤 안 빠진 먼지", 16, INK, True); pic(s, "ai_recommended.png", 7.7, 1.5, 5.0, 3.2)
text(s, 7.7, 4.9, 5.0, 1.9, ["AI가 앞뒤 구멍 조합 **441가지**를 로봇 위치 3곳에서 비교", "고른 판은 리브까지 넣어 **실제 부품 배치로 6조건을 GPU로 다시 계산**", f"바람이 세진 만큼 팬 동력 추정값은 122 → {A['동력_W']:.0f} W로 늘어남"], 16)

s = slide("L4", "로드포트 쪽 바닥으로 바람과 먼지가 곧게 빠집니다")
pic(s, "3d_compare.png", .7, 1.35, 11.95, 5.3, (0, .13, 0, .05)); text(s, .7, 6.65, 11.2, .5, "왼쪽 개선 전, 오른쪽 AI 추천안. 자홍색이 로봇과 로드포트에서 나온 먼지의 경로입니다. GPU 계산 결과를 그린 그림입니다.", 14, SUB)

s = slide("L4", "SOLIDWORKS로 따로 풀어도 큰 흐름이 거의 같습니다")
pic(s, "sw_compare.png", .5, 1.4, 8.7, 5.5, (.01, .155, .01, .02)); stats(s, 9.5, 1.55, 3.3, [("1.6%", "평균 속력 차이"), ("0.93", "하강 속도 상관 (1이면 같음)"), ("3°", "흐름 방향 차이 (중앙값)")], 1.3)
text(s, 9.5, 5.5, 3.2, 1.4, "벽 근처와 뒤쪽 구석은 차이가 남아, 칸별 차이(RMS)는 풍속의 25%입니다. 먼지 수는 비교하지 않았습니다. 비교한 판은 앞 15.5 / 뒤 28.5 mm입니다.", 13, SUB)

s = slide("L4", "NFX로 확인하니 앞 바닥판에는 보강 리브가 필요했습니다")
pic(s, "plate_nfx.png", .5, 1.45, 8.5, 4.2, (.01, .17, .01, .01))
stats(s, 9.4, 1.55, 3.4, [(f"{bare[1]:.0f} MPa", "리브 없는 앞판: 항복 205 MPa를 넘음"), (f"{OK:.0f} MPa", f"리브 6×40 추가: 항복까지 {205 / OK:.1f}배 여유"), (f"{min(dv):.1f}~{max(dv):.1f}%", "NFX와 파이썬 해석기의 처짐 차이")], 1.45)
text(s, .7, 5.95, 11.9, .9, "가정: 3 mm SUS304, 한 발 1,000 N, 판 둘레가 틀에 얹힘. 재질과 받침 위치는 팀 확인이 필요합니다. 뒤판은 발 밑 응력이 약 126 MPa입니다. 받침 모서리 한 점은 메시를 줄일수록 커져 계산상의 특이점으로 보고 뺐습니다.", 14, SUB)

s = slide(None, "시간은 줄었고, 오차는 숫자로 남겼습니다")
for k, (h, L) in enumerate((("줄어든 시간", ["정밀 해석 1건: CPU 364초 → GPU 35초", "새 조건 1건: GPU 해석 약 30초 → AI 1초 이내"]), ("확인한 오차", ["AI 배출시간: 평균 0.70초", "GPU와 SOLIDWORKS: 평균 속력 1.6%", f"NFX와 파이썬: 처짐 {min(dv):.1f}~{max(dv):.1f}%"]), ("아직 못 한 것", ["실제 장비 측정과 비교", "다른 회사의 실제 EFEM으로 시험", "AI 값은 어긋날 수 있어 추천안은 꼭 GPU로 재계산"]))):
    x = .7 + k * 4.1; rect(s, x, 1.7, 3.75, .06, TEAL if k < 2 else "A9B4C0"); text(s, x, 1.95, 3.75, .5, h, 22, NAVY, True); text(s, x, 2.75, 3.75, 4, L, 20)
o = os.path.join(D, "L0-L4_AI자동화_요약.pptx"); P.save(o); print(o)
