# -*- coding: utf-8 -*-
"""조 전체 PPT 에 끼워 넣는 3장 → docs/3_조PPT용_3장.pptx   python src/deck_team3.py"""
from deck_l0l4_one import *                    # 1장: L0~L4 기준표 + GIF

s = slide(None, "CAD 형상에서 제작용 바닥판까지 한 흐름으로 연결했습니다"); s.shapes[-1].text_frame.clear()      # 시스템 구성도 (도형이라 PPT 에서 수정 가능)
F = [("형상 준비", NAVY, "E9EDF5", [("CAD 단순화", "step_to_boxes.py", "부품 7,520개를\n계산용 상자로")]),
     ("GPU 해석과 AI (엘리스 A100, 내 PC RTX 3060)", TEAL, "DFF1EE", [("바람·먼지", "sim.py", "먼지 12만 개\n속도 10.5배"), ("자동 반복", "gen_efem.py", "치수가 다른\nEFEM 1,000건"), ("AI 학습", "ai_generic.py", "R² 0.81\n오차 0.71초"), ("추천·재계산", "ours_1000.py", "안 빠진 먼지\n18.1 → 8.3%")]),
     ("검증과 제작 출력", "B4531A", "FCEADF", [("다른 해석기", "sw_flow, plate_nfx", "유동 차이 1.6%\n응력 46% 감소"), ("바닥판 STEP", "floor_plate.py", "구멍 1,615개\n보강 리브 포함")])]
x, k, w, arrows = .7, 0, 1.455, []
for lane, col, bg, st in F:
    rect(s, x, 1.4, len(st) * (w + .18) + .1, 2.6, bg); text(s, x + .14, 1.5, len(st) * (w + .18), .3, lane if len(st) > 1 else "형상 준비", 13, col, True)
    for j, (t, f, o) in enumerate(st):
        k += 1; q = x + .14 + j * (w + .18); rect(s, q, 1.9, w, 1.95, "FFFFFF"); text(s, q + .1, 2.0, w - .15, .35, f"{k}. {t}", 12.5, col, True); text(s, q + .1, 2.4, w - .15, .3, f, 10.5, SUB); text(s, q + .1, 2.8, w - .15, .9, o.split("\n"), 12.5, INK, True)
        if k < 7: arrows.append((q + w - .06, .3 if j < len(st) - 1 else .5))
    x += len(st) * (w + .18) + .1 + .1
for q, l in arrows:                            # 칸 색에 가리지 않게 마지막에 그림
    r = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, I(q), I(3.42), I(l), I(.26)); r.fill.solid(); r.fill.fore_color.rgb = C(INK); r.line.fill.background(); r.shadow.inherit = False
code(s, .7, 4.3, 7.0, 2.0, "my_03.py", [11, 12, 13, 14, 15, 16], 12)
text(s, 7.95, 4.3, 4.7, .35, "출발점은 직접 입력한 먼지 코드", 16, TEAL, True); pic(s, "practice/viz3.png", 7.9, 4.7, 4.8, 1.6, (0, .083, 0, .478))
text(s, .7, 6.5, 12, .6, "먼지 2,000개가 바람을 타고 바닥 구멍으로 빠지는 원리를 직접 입력해 확인한 뒤, 3차원 GPU 해석으로 넓혔습니다. AI는 1,000건 중 품질 기준을 통과한 847건으로 학습했고, SOLIDWORKS 비교는 200건 AI 안의 판으로 했습니다.", 13, SUB)

result_slide(bare, rib, off)
if __name__ == "__main__":
    o = os.path.join(D, "3_조PPT용_3장.pptx"); P.save(o); print(o, len(P.slides))
