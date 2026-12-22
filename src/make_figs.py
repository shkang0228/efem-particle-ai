"""노션·README용 그림: docs/pipeline_table.png, docs/verify.png (python make_figs.py)"""
import json,matplotlib,numpy as np; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
plt.rcParams['font.family']='Malgun Gothic'; plt.rcParams['axes.unicode_minus']=False
NAVY,TEAL,ORG,GRAY='#1f2a44','#13897a','#e0661f','#5b6270'
# ---------- 1) 파이프라인 + 모듈 표 ----------
fig=plt.figure(figsize=(16,7.7)); ax=fig.add_axes([0,0,1,1]); ax.set_xlim(0,160); ax.set_ylim(15,92); ax.axis('off')
def box(x,y,w,h,ec='#c9ced6',fc='white',lw=1): ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0,rounding_size=0.6',ec=ec,fc=fc,lw=lw))
ax.text(2,88.5,'END-TO-END 파이프라인',fontsize=17,weight='bold',color='#2547c9'); ax.text(33,88.5,'STEP 한 번 읽기 → GPU 1,000건 → AI → 바닥판 STEP',fontsize=12,color=GRAY)
for i,(c,t) in enumerate(((NAVY,'내 PC'),(TEAL,'GPU (A100·3060)'),(ORG,'CATIA·STEP 출력'))):
    ax.add_patch(plt.Rectangle((103+i*19,88.3),1.6,1.6,color=c)); ax.text(105.3+i*19,88.6,t,fontsize=12,color=GRAY)
S=[('입력·경량화','PC','step_to_boxes.py','344 MB → 1 MB',NAVY),
   ('바닥판 창','PC','tools_floor/','floor_plates.json',NAVY),
   ('업로드','PC → GPU','scp','파이썬 5개 + JSON',TEAL),
   ('바람·먼지','GPU','sim · gen_efem.py','가상 EFEM 1,000건',TEAL),
   ('AI 학습','PC','any_efem.py','R² 0.81 · 0.71초',NAVY),
   ('추천·재확인','GPU','ours_1000.py','먼지 18.1 → 8.3%',TEAL),
   ('바닥판 출력','PC','floor_plate.py','치수표 · PNG · STEP',ORG)]
w=20.2
for i,(t,where,f,o,c) in enumerate(S):
    x=2+i*(w+2.3); box(x,66,w,19); ax.add_patch(plt.Rectangle((x,84.2),w,0.8,color=c))
    ax.add_patch(plt.Circle((x+2.4,81),1.5,color='#2547c9')); ax.text(x+2.4,81,str(i+1),color='white',ha='center',va='center',fontsize=10,weight='bold')
    ax.text(x+4.6,81,t,fontsize=14.5,weight='bold',va='center')
    ax.text(x+1.5,77.2,where,fontsize=12,weight='bold',color=c); ax.text(x+1.5,74,f,fontsize=12,color=GRAY)
    ax.add_patch(plt.Rectangle((x+1.2,67.3),w-2.4,3.6,color='#e8eefc')); ax.text(x+w/2,69.1,o,fontsize=11.5,ha='center',va='center',color='#1d3a9e',weight='bold')
    if i<6: ax.annotate('',(x+w+2.1,75.5),(x+w+0.2,75.5),arrowprops=dict(arrowstyle='-|>',color='#2547c9',lw=1.6))
ax.text(2,61,'모듈 구조',fontsize=17,weight='bold',color='#2547c9'); ax.text(17,61,'기능별 묶음',fontsize=12,color=GRAY)
G=[('형상 준비','PC',[('step_to_boxes.py','STEP → 부품 7,520개 상자'),('tools_floor/extract.py','바닥판 6장 윤곽 추출'),('tools_floor/windows.py','받침 부품 피해 뚫을 창')]),
   ('GPU 해석','엘리스',[('sim.py','LBM 기류 + 입자 12만 개 추적'),('gen_efem.py','가상 EFEM 1,000건 자동 생성'),('bench.py','CPU 대 GPU 속도')]),
   ('AI','PC',[('ai.py','교차검증·데이터 검사'),('compare_models.py','모델 5개 비교 → 하나 선택'),('any_efem.py','다른 EFEM 바닥판 추천')]),
   ('설계 출력·검증','PC',[('floor_plate.py','구멍 배치·치수표·STEP'),('sw_flow.py','SOLIDWORKS Flow로 바람 비교'),('plate_nfx.py','midas NFX로 바닥판 강도 확인')])]
gw=38.2
for j,(t,where,items) in enumerate(G):
    x=2+j*(gw+1.6); box(x,16.5,gw,41.5,fc='#f6f7f9'); ax.text(x+1.5,54.5,t,fontsize=15,weight='bold'); ax.text(x+gw-1.5,54.5,where,fontsize=12,ha='right',color=GRAY)
    for k,(f,d) in enumerate(items):
        y=44-k*12.5; box(x+1.5,y,gw-3,9.5)
        ax.text(x+3,y+6.3,f'#{j+1}{k+1}',fontsize=12,color='#2547c9',weight='bold'); ax.text(x+8,y+6.3,f,fontsize=13.5,weight='bold')
        ax.text(x+3,y+2.6,d,fontsize=12,color=GRAY)
fig.savefig('docs/pipeline_table.png',dpi=130); plt.close(fig)
# ---------- 2) 재확인 결과 ----------
R=json.load(open('results/ai_report.json',encoding='utf-8')); A,B=R['추천안'],R['기준안']
nm={'기준안':f"기준안 ({B['U']:.2f} m/s, 앞{B['앞판_간격_mm']:g}·뒤{B['뒤판_간격_mm']:g})",
    '추천풍속_균일판':f"같은 풍속 균일판 ({A['U']:.2f} m/s, 앞20·뒤20)",
    '추천안':f"추천안 ({A['U']:.2f} m/s, 앞{A['앞판_간격_mm']:g}·뒤{A['뒤판_간격_mm']:g})"}
V={nm[k]:dict(안빠진먼지_평균=round(float(np.mean([c['시뮬']['안빠진먼지'] for c in R['재확인'][k]])),2),
              안빠진먼지_최악=round(float(max(c['시뮬']['안빠진먼지'] for c in R['재확인'][k])),2),
              AI_최악=round(float(max(c['AI']['안빠진먼지'] for c in R['재확인'][k])),2),
              공기량오차_최대=max(abs(c['공기량오차_pct']) for c in R['재확인'][k]),
              웨이퍼부착_합=sum(c['시뮬']['웨이퍼부착_ppm'] for c in R['재확인'][k]))
   for k in ('기준안','추천풍속_균일판','추천안')}
json.dump({'조건6개':V},open('results/verify.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
order=list(V)
lab=[k.replace(' (','\n').rstrip(')').replace('추천안','AI 추천안') for k in order]
fig,a=plt.subplots(figsize=(10,4.6)); import numpy as np; x=np.arange(len(order))
b1=a.bar(x-0.18,[V[k]['안빠진먼지_평균'] for k in order],0.36,color='#9fb4c7',label='평균 (6조건)')
b2=a.bar(x+0.18,[V[k]['안빠진먼지_최악'] for k in order],0.36,color=['#9aa3ad']*(len(order)-1)+['#13897a'],label='최악 조건')
a.bar_label(b1,fmt='%.1f%%',padding=3); a.bar_label(b2,fmt='%.1f%%',padding=3)
a.set_xticks(x,lab); a.set_ylabel('40초 뒤 안 빠진 먼지 [%]'); a.spines[['top','right']].set_visible(False); a.legend(frameon=False)
a.set_title('AI 추천 바닥판을 GPU로 다시 계산 (로봇 위치·높이·먼지 크기 6조건)',fontsize=12); a.set_ylim(0,max(V[k]['안빠진먼지_최악'] for k in order)*1.15)
fig.tight_layout(); fig.savefig('docs/verify.png',dpi=130)
