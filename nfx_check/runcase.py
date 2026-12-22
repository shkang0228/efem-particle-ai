# NFX: 새 프로젝트 → NASTRAN 불러오기 → 단일해석(선형정적) → 실행 → 저장. 사용: python runcase.py seis_x [mid]  (mid = 불러오기까지 된 상태에서 이어서)
import sys, os, time, importlib.util
case = sys.argv[1]; MID = len(sys.argv) > 2 and sys.argv[2] == "mid"
sys.argv = [sys.argv[0], "none"]                            # nfx.py 명령 처리 피하기
spec = importlib.util.spec_from_file_location("nfx", os.path.join(os.path.dirname(os.path.abspath(__file__)), "nfx.py"))
nfx = importlib.util.module_from_spec(spec); spec.loader.exec_module(nfx)
from pywinauto import Application, mouse

DIR = os.environ.get("NFX_DIR", r"C:\Users\EZEN\Desktop\STOCKER_스토커\설계\01_틀\NFX")   # 12-08 크레인: NFX_DIR·NFX_PFX로 폴더·접두어 바꿈
PFX = os.environ.get("NFX_PFX", "STK_")

def at(x, y, front=True):
    if front: nfx.front()
    ox, oy = nfx.org(); q = (ox + x, oy + y)
    if not nfx.mine(q): nfx.untop(); raise SystemExit("다른 창이 가려서 멈춤")
    mouse.click(coords=q)

def dlg(title, t=20):
    for _ in range(t * 4):
        try:
            d = Application(backend="win32").connect(title=title, timeout=0.2).window(title=title)
            if d.exists(): return d
        except Exception: pass
        time.sleep(0.25)
    raise RuntimeError("창 안 뜸: " + title)

def press(d, title):                                        # 첫 클릭이 씹힐 때가 있음 → 창 없어질 때까지
    time.sleep(0.8)
    for _ in range(10):
        try:
            if not d.exists(): return
            d.child_window(title=title, class_name="Button").click()
        except Exception: return
        time.sleep(1.5)

if not MID:
    at(54, 61); time.sleep(1); at(118, 113, False)            # N → 새로 만들기
    d = dlg("해석조건 설정"); time.sleep(0.8); d.child_window(class_name="Edit", found_index=0).set_edit_text(PFX + case); press(d, "확인")
    time.sleep(2); at(54, 61); time.sleep(1)
    ox, oy = nfx.org(); mouse.move(coords=(ox + 118, oy + 499)); time.sleep(1); at(473, 467, False)   # 불러오기 ▶ NASTRAN
    d = dlg("열기"); time.sleep(0.8); d.child_window(class_name="Edit", found_index=0).set_edit_text(os.path.join(DIR, f"{PFX}{case}.mec")); press(d, "열기(&O)")
    time.sleep(5)
at(709, 61); time.sleep(1); at(50, 130)                     # 해석 탭 → 단일해석
d = dlg("해석케이스 추가/변경"); time.sleep(0.8); d.child_window(class_name="Edit", found_index=0).set_edit_text(case)
if case == "modal":                                         # 12-15: 고유진동은 해석 종류를 모드해석으로 (기본값은 선형 정적)
    d.child_window(class_name="ComboBox", found_index=0).select("모드해석"); time.sleep(0.5)
press(d, "확인")
at(503, 130)                                                # 실행
d = dlg("midas NFX 솔버"); press(d, "확인")
log = os.path.join(DIR, f"{PFX}{case}_{case}.log")
if os.path.exists(log): os.remove(log)                     # 12-08: 예전 log를 새 결과로 잘못 읽지 않게
d = dlg("다른 이름으로 저장"); time.sleep(0.8); d.child_window(class_name="Edit", found_index=0).set_edit_text(os.path.join(DIR, f"{PFX}{case}.nfx"))
from pywinauto import Desktop
for _ in range(10):                                         # 12-08: 같은 이름 있으면 "바꾸시겠습니까?" → 예 (저장 버튼 연타하면 확인 창이 쌓임)
    cf = [w for w in Desktop(backend="win32").windows(title="다른 이름으로 저장 확인") if w.is_visible()]
    if cf:
        for w in cf:
            b = [c for c in w.children() if c.window_text().startswith("예")]
            if b: w.set_focus(); b[0].click(); time.sleep(1.5)
        continue
    try:
        if not d.exists(): break
        d.child_window(title="저장(&S)", class_name="Button").click()
    except Exception: break
    time.sleep(2)
for _ in range(240):
    if os.path.exists(log) and "ANALYSIS COMPLETED" in open(log, encoding="utf-8", errors="ignore").read(): break
    time.sleep(0.5)
print(case, open(log, encoding="utf-8", errors="ignore").read().split("RESULT SUMMARY")[-1].split("ANALYSIS WALL")[0])
nfx.untop()
