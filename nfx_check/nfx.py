# NFX 화면 조작 도우미. 사용: python nfx.py click X Y | dbl X Y | keys "..." | front | cap out.png   (X,Y = NFX 주 창 기준)
import sys, time, win32gui, win32con, win32process, psutil
from pywinauto import mouse, keyboard
from PIL import ImageGrab

def wins():
    pids = {p.pid for p in psutil.process_iter(["name"]) if (p.info["name"] or "").lower() == "nxdmain.exe"}
    out = []
    def cb(h, _):
        if win32gui.IsWindowVisible(h) and win32process.GetWindowThreadProcessId(h)[1] in pids and win32gui.GetWindowText(h):
            out.append((h, win32gui.GetClassName(h), win32gui.GetWindowText(h), win32gui.GetWindowRect(h)))
        return True
    win32gui.EnumWindows(cb, None)
    return out

def main():
    return next(w for w in wins() if w[2].startswith("midas NFX - "))

def front():
    h = main()[0]
    keyboard.send_keys("%")          # Alt 한 번: SetForegroundWindow 허용 트릭
    keyboard.send_keys("{ESC}")
    win32gui.ShowWindow(h, win32con.SW_SHOW)
    win32gui.SetWindowPos(h, win32con.HWND_TOPMOST, 100, 100, 1984, 1532, win32con.SWP_SHOWWINDOW)   # 12-22: 다른 작업의 CATIA가 위로 올라와 클릭을 가로챔
    try: win32gui.SetForegroundWindow(h)
    except Exception: pass
    time.sleep(0.4)

def mine(p):                                                    # 그 자리가 NFX 창일 때만 True
    w = win32gui.WindowFromPoint(p)
    return psutil.Process(win32process.GetWindowThreadProcessId(w)[1]).name().lower() == "nxdmain.exe"

def untop():
    win32gui.SetWindowPos(main()[0], win32con.HWND_NOTOPMOST, 0, 0, 0, 0, win32con.SWP_NOMOVE | win32con.SWP_NOSIZE)

def org():
    return main()[3][:2]

cmd = sys.argv[1]
if cmd == "front":
    front()
elif cmd in ("click", "dbl", "rclick"):
    front(); ox, oy = org(); p = (ox + int(sys.argv[2]), oy + int(sys.argv[3]))
    {"click": mouse.click, "dbl": mouse.double_click, "rclick": mouse.right_click}[cmd](coords=p) if cmd != "rclick" else mouse.right_click(coords=p)
elif cmd == "keys":
    keyboard.send_keys(sys.argv[2], with_spaces=True, pause=0.03)
elif cmd == "cap":
    time.sleep(float(sys.argv[3]) if len(sys.argv) > 3 else 0.8)
    W = wins()
    for w in W: print(w)
    x0, y0, x1, y1 = main()[3]
    for w in W:
        a, b, c, d = w[3]; x0, y0, x1, y1 = min(x0, a), min(y0, b), max(x1, c), max(y1, d)
    ImageGrab.grab(bbox=(x0, y0, x1, y1), all_screens=True).save(sys.argv[2])
    print("capture origin rel main:", x0 - main()[3][0], y0 - main()[3][1])
