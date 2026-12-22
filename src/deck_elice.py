# -*- coding: utf-8 -*-
"""엘리스 제출용 10장 (강사 공지 12-22 의 6개 항목 순서) → docs/1_엘리스_제출용_10장.pptx   python src/deck_elice.py
코드 줄은 learn/my_*.py 에서 그대로 읽어 옴 (직접 입력한 파일, 1~4단계)"""
from deck_kit import *
Q = json.load(open(os.path.join(R, "results", "ai_report.json"), encoding="utf-8")); OLD = Q["이전_추천안_200건"]["재확인"]
def six(rows):
    v = [r["시뮬"] for r in rows]; a = [x["안빠진먼지"] for x in v]
    return max(a), sum(a) / len(a), sum(x["위험도"] for x in v) / len(v)
B, M, N = six(Q["재확인"]["기준안"]), six(OLD), six(Q["재확인"]["추천안"])
bare, rib, off = nfx("k_hole"), nfx("k_rib"), nfx("k_riboff")

def tag(s, t): text(s, .7, .22, 8, .3, t, 13, TEAL, True)          # 공지 항목 이름
MC = json.load(open(os.path.join(R, "results", "model_compare.json"), encoding="utf-8"))["결과"]; CV = json.load(open(os.path.join(R, "results", "model_curve.json")))
SC = (.008, .01, .008, .215)                                          # drain_view.png 에서 카드 3장 부분

s = slide(None, "먼지가 가장 빨리 빠지는 바닥판을 AI로 찾습니다"); tag(s, "1. 기획의도와 목표"); pic(s, "drain_view.png", .7, 1.4, 7.6, 2.75, SC)
text(s, .7, 4.25, 7.6, .6, "EFEM 안에 뿌린 먼지(점)가 바닥 구멍으로 빠지는 모습. 왼쪽부터 기준안, AI 200건, AI 1,000건 최종.", 13, SUB)
for k, (h, d) in enumerate((("왜 하나", "로봇과 로드포트가 움직이며 낸 먼지가 웨이퍼에 붙으면 불량이 됩니다. 바람이 이 먼지를 바닥 구멍으로 빼냅니다."), ("무엇이 어렵나", "구멍 간격과 풍속 조합이 많은데, 해석 1건이 CPU로 약 6분 걸립니다. 200건이면 20시간입니다."), ("GPU로 얻으려는 것", "해석을 수백 건 빠르게 돌려 AI의 학습 데이터를 만들고, AI가 좋은 구멍 배치를 바로 추천하게 합니다."))):
    text(s, 8.7, 1.4 + k * 1.75, 4.1, .4, h, 19, TEAL, True); text(s, 8.7, 1.83 + k * 1.75, 4.1, 1.2, d, 15)
for k, (h, d) in enumerate((("목표 1", "남는 먼지를\n기준안보다 줄이기"), ("목표 2", "GPU로 해석 시간\n크게 줄이기"), ("목표 3", "AI 추천을 다른\n프로그램으로 확인"))):
    rect(s, .7 + k * 2.6, 5.0, 2.4, 1.45, PALE); text(s, .88 + k * 2.6, 5.1, 2.1, .3, h, 14, TEAL, True); text(s, .88 + k * 2.6, 5.45, 2.1, .9, d.split("\n"), 15, INK, True)
text(s, .7, 6.8, 11, .4, "2조 · 1차 프로젝트 · AI 기반 ATM Robot·LPM Unit 설계·해석 자동화", 13, SUB)

s = slide(None, "엘리스 GPU로 20시간 걸릴 해석을 약 2시간으로 줄였습니다"); tag(s, "1. CPU와 GPU 비교")
cd = CategoryChartData(); cd.categories = ["CPU 16스레드", "학원 PC RTX 3060", "엘리스 A100"]; cd.add_series("해석 200건 시간", (20.2, 3.1, 1.8))
text(s, .7, 1.4, 6.6, .4, "바람 + 먼지 해석 200건에 걸리는 시간", 16, INK, True)
ch = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, I(.7), I(1.7), I(6.6), I(2.65), cd).chart; ch.has_legend = False; ch.has_title = False; ch.font.size = Pt(15); ch.font.name = "맑은 고딕"
pl = ch.plots[0]; pl.gap_width = 70; pl.has_data_labels = True; pl.data_labels.font.size = Pt(20); pl.data_labels.font.bold = True; pl.data_labels.number_format = '0.0"시간"'; pl.data_labels.number_format_is_linked = False; pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
ch.value_axis.visible = False; ch.value_axis.has_major_gridlines = False; ch.value_axis.minimum_scale = 0; ch.value_axis.maximum_scale = 27; ch.category_axis.format.line.color.rgb = C(LINE)
for k, col in enumerate(("A9B4C0", "A9B4C0", TEAL)): q = pl.series[0].points[k].format.fill; q.solid(); q.fore_color.rgb = C(col)
stats(s, 7.9, 1.35, 4.9, [("344 MB → 약 1 MB", "CAD 대신 부품 위치와 크기만 서버에 올림"), ("200건 + 1,000건", "우리 EFEM + 가상 EFEM. 학원 PC와 나눠 계산"), ("10.5배", "해석 1건 실측: CPU 364초, A100 34.5초")], 1.1)
text(s, .7, 4.75, 11.9, .4, "실제로 쓴 엘리스 서버 화면. CPU 시간도 이 서버의 16스레드로 쟀습니다", 16, TEAL, True); pic(s, "elice_a100.png", .6, 5.2, 12.1, 1.2)
text(s, .7, 6.72, 11.2, .4, "GPU는 바람·먼지 해석에 썼고, AI 학습은 1분 안에 끝나 CPU로도 충분했습니다. 막대는 1건 평균 시간을 200건으로 환산한 값입니다.", 13, SUB)

s = slide(None, "배출시간을 예측할 AI 모델 5개를 시도했습니다"); tag(s, "2. 시도한 모델과 특성")
T = [("모델", "어떤 방식인가", "좋은 점", "약한 점"),
     ("선형 회귀", "입력과 결과를 직선 관계로 봄", "가장 단순하고 빠름. 비교 기준", "휘어진 관계를 못 배움"),
     ("랜덤 포레스트", "질문 나무 300개의 답을 평균", "설정이 쉽고 튀는 값에 강함", "예측이 계단처럼 끊김"),
     ("그래디언트 부스팅", "앞 나무가 틀린 만큼 다음 나무가 보완", "표 형태 데이터에 널리 쓰임", "데이터가 적으면 과하게 외움"),
     ("신경망 5개 평균", "직선 모델 + 신경망 보정, 5개를 평균", "복잡한 곡선도 배움. 200건 때 사용", "보통 많은 데이터가 필요함"),
     ("가우시안 프로세스", "비슷한 조건은 결과도 비슷하다고 보고 부드럽게 이음", "적은 데이터에 강하고, 예측의 불확실한 정도도 알려 줌", "데이터가 수천 건을 넘으면 느려짐")]
g = s.shapes.add_table(6, 4, I(.7), I(1.45), I(11.95), I(4.7)).table
for j, w in enumerate((2.35, 3.6, 3.3, 2.7)): g.columns[j].width = I(w)
for i, row in enumerate(T):
    g.rows[i].height = I(.5 if i == 0 else .84)
    for j, v in enumerate(row):
        c = g.cell(i, j); c.text = v; c.vertical_anchor = MSO_ANCHOR.MIDDLE; c.fill.solid(); c.fill.fore_color.rgb = C(NAVY if i == 0 else "E3F3F1" if i == 5 else "FFFFFF")
        for q in c.text_frame.paragraphs[0].runs: q.font.size = Pt(15); q.font.name = "맑은 고딕"; q.font.bold = i == 0 or j == 0; q.font.color.rgb = C("FFFFFF" if i == 0 else TEAL if j == 0 else INK)
text(s, .7, 6.4, 11.3, .6, "입력은 12개(로드포트 수, 깊이, 높이, 풍속, 앞뒤 구멍 비율, 로봇 위치, 먼지 크기 등), 출력은 먼지의 평균 배출시간입니다. 색칠한 줄이 최종 선택한 모델입니다.", 14, SUB)

s = slide(None, "가장 정확했던 가우시안 프로세스를 골랐습니다"); tag(s, "3. 선택한 모델과 근거")
o_ = sorted(MC, key=lambda k: MC[k]["R2"]); cd = CategoryChartData(); cd.categories = o_; cd.add_series("R²", [MC[k]["R2"] for k in o_])
text(s, .7, 1.4, 6.4, .4, "배출시간 예측 R² (1에 가까울수록 정확)", 16, INK, True)
ch = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, I(.6), I(1.75), I(6.5), I(2.75), cd).chart; ch.has_legend = False; ch.has_title = False; ch.font.size = Pt(14); ch.font.name = "맑은 고딕"
pl = ch.plots[0]; pl.gap_width = 45; pl.has_data_labels = True; pl.data_labels.font.size = Pt(15); pl.data_labels.font.bold = True; pl.data_labels.number_format = "0.00"; pl.data_labels.number_format_is_linked = False; pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
ch.value_axis.visible = False; ch.value_axis.has_major_gridlines = False; ch.value_axis.minimum_scale = 0; ch.value_axis.maximum_scale = .95; ch.category_axis.format.line.color.rgb = C(LINE)
for k in range(5): q = pl.series[0].points[k].format.fill; q.solid(); q.fore_color.rgb = C(TEAL if k == 4 else "A9B4C0")
assert o_[4] == "가우시안 프로세스" and all(MC[o_[4]]["겹별_R2"][i] == max(MC[k]["겹별_R2"][i] for k in MC) for i in range(5))      # '5번 모두 1등' 문구의 근거
for k, (h, d) in enumerate((("가장 정확", "R² 0.81, 평균 오차 0.71초. 데이터를 다섯 묶음으로 나눠 채점했을 때 5번 모두 1등"), ("데이터 수에 맞음", "학습 데이터가 847건으로 적은 편이라, 적은 데이터에 강한 모델이 유리"), ("불확실한 정도를 알려 줌", "예측값과 함께 오차 범위가 나와, 믿기 어려운 조건은 GPU로 다시 계산"))):
    text(s, 7.5, 1.4 + k * 1.1, 5.3, .4, f"{k + 1}. {h}", 18, TEAL, True); text(s, 7.5, 1.78 + k * 1.1, 5.3, .7, d, 14)
pic(s, "practice/run_models.png", .7, 4.75, 11.95, 1.85, (.008, .1, .11, .5)); text(s, .7, 6.68, 11.2, .5, "실제 실행 화면 (src/compare_models.py). 다섯 모델 모두 같은 847건, 같은 나누기로 채점했고 학습에 쓰지 않은 데이터로만 점수를 냈습니다.", 13, SUB)

s = slide(None, "CAD 파일에서 바닥판 제작 파일까지 하나로 연결했습니다"); tag(s, "4. 학습시킨 과정 (1) 전체 흐름"); pic(s, "pipeline_table.png", .5, 1.35, 12.3, 5.6)

s = slide(None, "직접 입력한 코드로 원리부터 확인했습니다"); tag(s, "4. 학습시킨 과정 (2) 직접 입력한 코드")
for k, (fn, ln, img, crop, h) in enumerate((("my_01.py", [13, 14, 15, 16, 17, 18, 21], "practice/viz1.png", (0, .08, 0, 0), "부품을 2 cm 칸으로: 막힌 칸 84.9% → 27.2%"), ("my_03.py", [11, 12, 13, 14, 15, 16], "practice/viz3.png", (0, .083, 0, .478), "먼지를 바람에 태움: 40초 뒤 5.2%만 남음"), ("my_04.py", [17, 18, 19, 20, 22, 24], "practice/viz4.png", (0, .08, 0, 0), "풍속을 바꿔 10건 자동 저장, 끊겨도 이어하기"))):
    y, q = ((1.27, 2.08), (3.43, 1.6), (5.11, 2.08))[k]; pic(s, img, .25, y, 7.85, q, crop); y += (q - 1.63) / 2; text(s, 8.2, y, 4.9, .3, h, 14, TEAL, True); code(s, 8.2, y + .33, 4.8, 1.3, fn, ln, 8)

s = slide(None, "GPU로 1,000건을 만들고, 통과한 847건으로 학습했습니다"); tag(s, "4. 학습시킨 과정 (3) GPU로 확대")
for k, (h, d) in enumerate((("1. 만들기", "치수가 다른\n가상 EFEM 1,000대"), ("2. GPU 해석", "바람과 먼지 계산\n(A100, RTX 3060)"), ("3. 거르기", "공기량·안정성 검사\n847건 통과"), ("4. 학습·채점", "5묶음으로 나눠\n안 쓴 묶음으로 채점"), ("5. 추천", "우리 EFEM에 맞는\n구멍 배치 고르기"))):
    x = .7 + k * 2.42; rect(s, x, 1.4, 2.27, 1.35, PALE); text(s, x + .13, 1.48, 2.1, .3, h, 15, TEAL, True); text(s, x + .13, 1.85, 2.1, .8, d.split("\n"), 13.5)
pic(s, "mosaic_1000.png", .6, 2.85, 8.0, 3.75)
cd = CategoryChartData(); cd.categories = ["100건", "200건", "400건", "전체"]; cd.add_series("R²", [CV["100"], CV["200"], CV["400"], MC["가우시안 프로세스"]["R2"]])
text(s, 8.95, 2.95, 3.8, .3, "학습 데이터 수와 R²", 15, INK, True); ch = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, I(8.85), I(3.25), I(3.9), I(2.6), cd).chart; ch.has_legend = False; ch.has_title = False; ch.font.size = Pt(13); ch.font.name = "맑은 고딕"
pl = ch.plots[0]; pl.gap_width = 60; pl.has_data_labels = True; pl.data_labels.font.size = Pt(15); pl.data_labels.font.bold = True; pl.data_labels.number_format = "0.00"; pl.data_labels.number_format_is_linked = False; pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
ch.value_axis.visible = False; ch.value_axis.has_major_gridlines = False; ch.value_axis.minimum_scale = 0; ch.value_axis.maximum_scale = .95; ch.category_axis.format.line.color.rgb = C(LINE)
for k in range(4): q = pl.series[0].points[k].format.fill; q.solid(); q.fore_color.rgb = C(TEAL if k == 3 else "A9B4C0")
text(s, 8.95, 5.9, 3.8, .7, "데이터가 늘수록 정확해지고 400건부터 완만해짐", 13, SUB)
text(s, .7, 6.72, 11.2, .4, "가상 EFEM 1,000대를 위에서 본 전개도. 큰 네모가 EFEM, 아래 작은 네모가 로드포트, 남색 점이 로봇입니다. 먼지가 빨리 빠지는 순서로 놓았습니다.", 13, SUB)

s = slide(None, "먼지가 99% 빠지는 시간이 164초에서 81초로 줄었습니다"); tag(s, "5. 목표했던 내용의 결과 (1) 배출 GIF")
pic(s, "drain.gif", .5, 1.4, 9.2, 5.1)                                 # 슬라이드 쇼에서 움직임
for k, (h, a, v, col) in enumerate((("기준안", "164초", B, SUB), ("AI 200건 학습", "86초", M, "2A5FA8"), ("AI 1,000건 최종", "81초", N, TEAL))):
    y = 1.45 + k * 1.72; text(s, 9.95, y, 3.1, .35, h, 16, col, True); text(s, 9.95, y + .33, 3.1, .5, a, 28, col, True)
    text(s, 9.95, y + .86, 3.1, .6, [f"안 빠진 먼지 최악 {v[0]:.1f}%", f"웨이퍼 위 위험도 {v[2]:.1f}"], 13)
text(s, .7, 6.55, 11.3, .7, "큰 숫자는 한 번 뿌린 먼지 2,400개가 99% 빠지는 시간(5번 계산한 평균, 영상은 그중 1번. 로봇 오른쪽 끝, 0.5 µm). 아래 두 값은 GPU 6조건 결과이며 낮을수록 좋습니다. 최종안의 위험도는 200건 안보다 높습니다.", 13, SUB)

result_slide(bare, rib, off, True, "남는 먼지를 줄였고, SOLIDWORKS와 NFX로 검증했습니다"); tag(P.slides[-1], "5. 목표했던 내용의 결과 (2) 개선과 검증")

s = slide(None, "오류를 찾아 고치고 다시 계산했습니다"); tag(s, "6. 부딪힌 오류와 해결 방법")
T = [("부딪힌 오류", "원인", "해결 방법"),
     ("얼라이너 위에서\n바람이 막힘", "가운데가 뚫린 테두리 판을\n꽉 찬 상자로 바꿔 계산", "CATIA 형상과 비교해 찾고,\n판을 뺀 뒤 200건 재계산"),
     ("있어야 할 판이 사라짐", "이름에 '배선'이 있으면\n전선으로 보고 모두 제외", "판·덕트·파이프는 남기도록\n규칙을 고쳐 함께 재계산"),
     ("1,000건 중 58건 실패", "로봇 자리가 없는 배치와\n계산이 터진 조건", "새 조건으로 바꿔 58건을\n다시 계산해 1,000건 완성"),
     ("바닥판이 밟으면 약함", "구멍을 뚫은 앞판 응력이\n250 MPa (기준 205)", "보강 리브를 넣어\n135 MPa로 낮춤")]
g = s.shapes.add_table(5, 3, I(.7), I(1.4), I(7.2), I(4.6)).table
for j, w in enumerate((2.1, 2.5, 2.6)): g.columns[j].width = I(w)
for i, row in enumerate(T):
    g.rows[i].height = I(.45 if i == 0 else 1.03)
    for j, v in enumerate(row):
        c = g.cell(i, j); c.text = v; c.vertical_anchor = MSO_ANCHOR.MIDDLE; c.fill.solid(); c.fill.fore_color.rgb = C(NAVY if i == 0 else "FFFFFF" if i % 2 else PALE)
        for p_ in c.text_frame.paragraphs:
            for q in p_.runs: q.font.size = Pt(13.5); q.font.name = "맑은 고딕"; q.font.bold = i == 0 or j == 0; q.font.color.rgb = C("FFFFFF" if i == 0 else INK)
pic(s, "err_ceiling.png", 8.15, 1.4, 4.7, 1.9); text(s, 8.2, 3.3, 4.6, .6, "표에서 위 두 오류의 전(왼쪽)과 후(오른쪽). 왼쪽은 판에 막힌 바람이 한쪽으로 몰림(노란색)", 12.5, SUB)
pic(s, "practice/err_order.png", 8.15, 4.0, 4.7, 2.0, (0, .13, .1, .37)); text(s, 8.2, 6.05, 4.6, .6, "직접 입력하다 만난 오류의 실제 화면. parts를 만들기 전에 써서 오류 → 만든 뒤로 줄을 옮겨 해결", 12.5, SUB)
text(s, .7, 6.35, 7.2, .6, "SOLIDWORKS Flow(바람)와 NFX(강도), 두 전문 프로그램으로 검증했습니다.\n다음 단계는 장비 실측입니다.", 14, INK, True)
o = os.path.join(D, "엘리스_제출용.pptx"); P.save(o); print(o, len(P.slides), "장", B, M, N)
