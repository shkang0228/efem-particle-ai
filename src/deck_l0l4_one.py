# -*- coding: utf-8 -*-
"""L0~L4 기준표 1장 → docs/2_L0-L4_기준표_1장.pptx   python src/deck_l0l4_one.py"""
from deck_kit import *
bare, rib, off = nfx("k_hole"), nfx("k_rib"), nfx("k_riboff")
s = slide(None, "AI 자동화 수준: L4 단계까지 수행했습니다"); s.shapes[-1].text_frame.clear()      # 1장짜리라 쪽 번호 없음
T = [("수준", "채점 기준", "우리가 한 일", "근거"),
     ("L0", "AI·자동화 없음", "손으로 하나씩 계산하던 출발점", "해당 없음"),
     ("L1 ✓", "생성형 AI 보조 +\n사람 검증 기록", "AI와 코드를 만들고\nCATIA 형상과 직접 비교", "형상 오류 2건을\n찾아 다시 계산"),
     ("L2 ✓", "Python 반복 자동화 +\n실행 기록", "조건을 바꿔 자동 계산,\n바닥판 STEP 자동 생성", "우리 EFEM 200건,\n가상 1,000건"),
     ("L3 ✓", "데이터셋·GPU 학습,\n정확도(R²·MAE)", "모델 5개를 비교해 선택,\n안 쓴 데이터로 채점", "847건 학습, R² 0.81\n평균 오차 0.71초"),
     ("L4 ✓", "설계→해석→AI\n→최적화 완성,\n해석·실측 검증,\n시간·오차 정량화", "AI 추천 → GPU 재계산\n→ SOLIDWORKS·NFX로\n검증 → 제작용 STEP", f"남는 먼지 18.1 → 8.3%\n해석 시간 10.5배 단축\n유동 속력 차이 1.6%\n응력 {bare[1]:.0f} → {max(rib[1], off[1]):.0f} MPa")]
g = s.shapes.add_table(6, 4, I(.7), I(1.5), I(7.55), I(4.95)).table
for j, w in enumerate((.95, 2.15, 2.35, 2.1)): g.columns[j].width = I(w)
for i, h in enumerate((.45, .6, .8, .9, .8, 1.4)): g.rows[i].height = I(h)
for i, row in enumerate(T):
    for j, v in enumerate(row):
        c = g.cell(i, j); c.text = v; c.vertical_anchor = MSO_ANCHOR.MIDDLE; c.fill.solid(); c.fill.fore_color.rgb = C(NAVY if i == 0 else "E3F3F1" if i == 5 else "FFFFFF")
        for p in c.text_frame.paragraphs:
            if j == 0: p.alignment = PP_ALIGN.CENTER
            for r in p.runs: r.font.size = Pt(17 if j == 0 and i else 13); r.font.name = "맑은 고딕"; r.font.bold = i == 0 or j == 0; r.font.color.rgb = C("FFFFFF" if i == 0 else TEAL if j == 0 else INK)
pic(s, "drain_2.gif", 8.5, 1.45, 4.35, 2.45)
text(s, 8.5, 3.93, 4.35, .4, "먼지 99% 배출: 164초 → 81초", 17, TEAL, True); text(s, 8.5, 4.28, 4.35, .3, "로봇 오른쪽 끝, 0.5 µm, 5번 평균 (F5 에서 재생)", 12, SUB)
for x, im, crop, h in ((8.5, "sw_compare.png", (.01, .155, .385, .02), "바람: 차이 1.6%"), (10.7, "nfx_rib.png", (.09, .055, 0, .075), "강도: 250 → 135 MPa")):
    pic(s, im, x, 5.0, 2.15, 1.25, crop); text(s, x, 6.27, 2.25, .3, h, 12, INK, True)
text(s, 8.5, 4.62, 4.35, .4, "SOLIDWORKS Flow · NFX로 검증", 17, TEAL, True)
text(s, .7, 6.65, 11.95, .6, "SOLIDWORKS Flow(바람)와 NFX(강도), 두 전문 프로그램으로 검증했습니다. SOLIDWORKS 비교는 200건 AI 안의 판으로 했고, NFX는 3 mm SUS304와 한 발 1,000 N을 가정했습니다.", 13, SUB)
if __name__ == "__main__":
    o = os.path.join(D, "2_L0-L4_기준표_1장.pptx"); P.save(o); print(o, len(P.slides))
