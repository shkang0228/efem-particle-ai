# -*- coding: utf-8 -*-
"""조 전체 PPT 에 끼워 넣는 3장 → docs/3_조PPT용_3장.pptx   python src/deck_team3.py"""
from deck_l0l4_one import *                    # 1장: L0~L4 기준표 + GIF

s = slide(None, "CAD 파일에서 바닥판 제작 파일까지 하나로 연결했습니다"); s.shapes[-1].text_frame.clear()
pic(s, "pipeline_table.png", .5, 1.35, 12.3, 5.6)                      # src/make_figs.py 가 그림

result_slide(bare, rib, off)
if __name__ == "__main__":
    o = os.path.join(D, "3_조PPT용_3장.pptx"); P.save(o); print(o, len(P.slides))
