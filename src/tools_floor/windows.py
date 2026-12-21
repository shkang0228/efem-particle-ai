import json,sys,math,numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd
from look import *
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopLoc import TopLoc_Location
R=0.5; X0,Y0=0,0; W,H=3160,1620          # 0.5 mm 격자
EDGE,SUP,BOLT=10,5,15; MINS=20
px=lambda x,y:((x-X0)/R,(y-Y0)/R)
plates=[];sup=Image.new('1',(W,H));d=ImageDraw.Draw(sup);who={}
for e in json.load(open('index.json',encoding='utf8')):
    s=load(e['f'])
    if '바닥판 B' in e['n'] and '스펀지' not in e['n']:
        ex=TopExp_Explorer(s,TopAbs_FACE)
        while ex.More():
            f=TopoDS.Face_s(ex.Current());a=BRepAdaptor_Surface(f)
            if a.GetType()==GeomAbs_Plane and abs(a.Plane().Axis().Direction().Z())>.99 and a.Plane().Location().Z()>112:
                it=BRepTools_WireExplorer(BRepTools.OuterWire_s(f));o=[]
                while it.More(): q=BRep_Tool.Pnt_s(it.CurrentVertex());o.append([round(q.X(),2),round(q.Y(),2)]);it.Next()
                b=set();wx=TopExp_Explorer(f,TopAbs_EDGE)
                while wx.More():
                    c=BRepAdaptor_Curve(TopoDS.Edge_s(wx.Current()))
                    if c.GetType()==GeomAbs_Circle and c.Circle().Radius()>4: q=c.Circle().Location();b.add((round(q.X(),1),round(q.Y(),1)))
                    wx.Next()
            ex.Next()
        g=GProp_GProps();BRepGProp.VolumeProperties_s(s,g)
        plates.append(dict(name=e['n'].split()[1],outline=o,t=3,z0=e['b'][2].__round__(2),bolts=sorted(map(list,b)),vol_mm3=round(g.Mass(),1)));continue
    if '접시머리' in e['n'] and '바닥판 고정' in e['n']: continue
    BRepMesh_IncrementalMesh(s,0.3)
    one=Image.new('1',(W,H));od=ImageDraw.Draw(one)
    ex=TopExp_Explorer(s,TopAbs_FACE)
    while ex.More():
        l=TopLoc_Location();T=BRep_Tool.Triangulation_s(TopoDS.Face_s(ex.Current()),l);ex.Next()
        if T is None: continue
        P=[T.Node(i).Transformed(l.Transformation()) for i in range(1,T.NbNodes()+1)]
        for i in range(1,T.NbTriangles()+1):
            t=[P[k-1] for k in T.Triangle(i).Get()];z=[p.Z() for p in t]
            if max(z)>=47 and min(z)<=125:
                q=[px(p.X(),p.Y()) for p in t];d.polygon(q,fill=1);od.polygon(q,fill=1)
    who[e['n'][:40]+e['f']]=np.array(one)
sup=np.array(sup)
grow=lambda m,r: nd.distance_transform_edt(~m)*R<r
bad=grow(sup,SUP)
def best(m):      # 가장 큰 빈 직사각형
    h=np.zeros(m.shape[1],int);B=(0,)
    for y,row in enumerate(m):
        h=np.where(row,h+1,0);st=[]
        for x in range(len(h)+1):
            c=h[x] if x<len(h) else 0;s0=x
            while st and st[-1][1]>=c:
                s0,k=st.pop();A=k*(x-s0)
                if A>B[0] and min(k,x-s0)*R>=MINS:B=(A,s0,y-k+1,x,y+1)
            st.append((s0,c))
    return B
raw=Image.new('RGB',(W,H),'white');rd=ImageDraw.Draw(raw)
for p in plates:
    m=Image.new('1',(W,H));ImageDraw.Draw(m).polygon([px(*q) for q in p['outline']],fill=1);m=np.array(m)
    ok=~grow(~m,EDGE)&~bad
    for x,y in p['bolts']:
        yy,xx=np.ogrid[:H,:W];ok&=((xx*R-x)**2+(yy*R-y)**2)>=BOLT**2
    free=ok.sum()*R*R;w=[]
    p['who']=[(k,int((v&m).sum()*R*R)) for k,v in who.items() if (v&m).sum()*R*R>300]
    k=ok[::2,::2]&ok[1::2,::2]&ok[::2,1::2]&ok[1::2,1::2];RR=R;R=1.0   # 1 mm 격자로 직사각형 분해
    while len(w)<12:
        b=best(k)
        if b[0]<1500:break
        _,x0,y0,x1,y1=b;k[y0:y1,x0:x1]=0;w.append([x0,y0,x1,y1])
    R=RR;p['windows']=[[float(v) for v in q] for q in w]
    print(p['name'],'판',round(p['vol_mm3']/3),'빈 구역',round(free),'창',sum((c-a)*(e-b) for a,b,c,e in w),w)
    for n in p.pop('who'):print('    ',n)
note=("전역 좌표 mm. 판 z 109.5~112.5. 구역 = 판 윤곽 안쪽 10 mm, 볼트 중심 15 mm 밖, z 47~125 사이 부품의 수직 투영에서 5 mm 밖. "
 "직사각형 분해는 1 mm 격자, 한 변 20 mm·넓이 1500 mm2 미만 자투리는 버림. outline 의 R3 모서리는 직선 근사. 여유 값 10/15/5 는 가정(출처 미확인).")
json.dump(dict(plates=plates,note=note),open('F:/claude-work/GPU_파티클추적/data/floor_plates.json','w',encoding='utf8'),ensure_ascii=False,indent=1)
a=np.full((H,W,3),255,np.uint8);a[bad]=(230,230,230);a[sup]=(150,150,150);im=Image.fromarray(a);D=ImageDraw.Draw(im)
for p in plates:
    D.polygon([px(*q) for q in p['outline']],outline='black',width=3)
    for w in p['windows']:D.rectangle([*px(*w[:2]),*px(*w[2:])],outline='red',width=3)
    for b in p['bolts']:x,y=px(*b);D.ellipse([x-10,y-10,x+10,y+10],outline='blue',width=3)
im.transpose(Image.FLIP_TOP_BOTTOM).resize((1580,810)).save('mask.png')
