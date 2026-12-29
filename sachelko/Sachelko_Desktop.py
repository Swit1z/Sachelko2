import ctypes
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x00004000)
except Exception:
    pass

import os, sys, json, time, queue, threading, urllib.request
from ctypes import wintypes
import webview

HUB_URL = "https://" + "fast-moose-9795.a.tuna." + "free"
CURRENT_TOKEN = ""
ACTIVE_SERVER = None

try:
    import screen_scanner as sc
except Exception:
    sc = None

try:
    import steam_a2s
except Exception:
    steam_a2s = None

def get_effective_token():
    global CURRENT_TOKEN
    if CURRENT_TOKEN:
        return CURRENT_TOKEN
    if os.path.exists("session.json"):
        try:
            t = json.load(open("session.json", encoding="utf-8")).get("token", "")
            if t:
                CURRENT_TOKEN = t
                return t
        except Exception:
            pass
    return ""

def push_to_hub(path, payload):
    tok = get_effective_token()
    if not tok:
        return {"ok": False, "err": "No auth token"}
    try:
        req = urllib.request.Request(
            HUB_URL + path,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "User-Agent": "SachelkoDesktop/2.0", "X-Auth-Token": tok}
        )
        with urllib.request.urlopen(req, timeout=8) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        return {"ok": False, "err": str(e)}

_HUD_Q = queue.Queue()
_HUD_STARTED = False
_HUD_STATE = {"title": "SACHELKO HUD", "body": ""}

def _hud_master_worker():
    try:
        u32 = ctypes.windll.user32
        g32 = ctypes.windll.gdi32

        class POINT(ctypes.Structure):
            _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

        u32.CreateWindowExW.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID]
        u32.CreateWindowExW.restype = wintypes.HWND
        u32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
        u32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT]
        u32.SetWindowRgn.argtypes = [wintypes.HWND, wintypes.HRGN, wintypes.BOOL]
        u32.GetDC.argtypes = [wintypes.HWND]
        u32.GetDC.restype = wintypes.HDC
        u32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
        u32.DrawTextW.argtypes = [wintypes.HDC, wintypes.LPCWSTR, ctypes.c_int, wintypes.LPVOID, wintypes.UINT]
        g32.CreateSolidBrush.restype = wintypes.HBRUSH
        g32.CreatePen.restype = wintypes.HPEN
        g32.CreateFontW.restype = wintypes.HFONT
        g32.CreatePolygonRgn.argtypes = [ctypes.POINTER(POINT), ctypes.c_int, ctypes.c_int]
        g32.CreatePolygonRgn.restype = wintypes.HRGN
        g32.Polygon.argtypes = [wintypes.HDC, ctypes.POINTER(POINT), ctypes.c_int]
        g32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
        g32.SelectObject.restype = wintypes.HGDIOBJ
        g32.SetBkMode.argtypes = [wintypes.HDC, ctypes.c_int]
        g32.SetTextColor.argtypes = [wintypes.HDC, wintypes.COLORREF]

        w, h, cut = 540, 74, 13
        sh = u32.GetSystemMetrics(1)
        x_pos, y_pos = 24, max(40, sh - 520)

        ex_style = 0x00000008 | 0x00000080 | 0x08000000 # TOPMOST | TOOLWINDOW | NOACTIVATE
        hwnd = u32.CreateWindowExW(ex_style, "STATIC", "", 0x80000000, x_pos, y_pos, w, h, None, None, None, None)

        # ???????? ????? ???? ?? ??????? ?? ????????? ?????? ????? ????? (??? ?? ?????????)
        pts_arr = (POINT * 5)(
            POINT(0, 0),
            POINT(w - 1, 0),
            POINT(w - 1, h - 1),
            POINT(cut, h - 1),
            POINT(0, h - 1 - cut)
        )
        rgn = g32.CreatePolygonRgn(pts_arr, 5, 1)
        u32.SetWindowRgn(hwnd, rgn, True)

        # ????? ?????? ?? ?????????: ???????? ????-?????????? ??? #182230 ? ???????? ????? #00b4d8 (BGR)
        h_bg = g32.CreateSolidBrush(0x0018171E)
        pen_cyan = g32.CreatePen(0, 2, 0x002257FF)
        pen_inner = g32.CreatePen(0, 1, 0x00453222)

        ft = g32.CreateFontW(19, 0, 0, 0, 700, 0, 0, 0, 204, 0, 0, 5, 0, "Segoe UI")
        fb = g32.CreateFontW(16, 0, 0, 0, 400, 0, 0, 0, 204, 0, 0, 5, 0, "Segoe UI")

        cur_t, cur_b = "", ""

        def paint_hud():
            hdc = u32.GetDC(hwnd)
            if not hdc:
                return
            g32.SelectObject(hdc, pen_cyan)
            g32.SelectObject(hdc, h_bg)
            g32.Polygon(hdc, pts_arr, 5)

            g32.SetBkMode(hdc, 1) # TRANSPARENT
            g32.SelectObject(hdc, ft)
            g32.SetTextColor(hdc, 0x003A6DFF) # ????-??????? ?????? ??????
            u32.DrawTextW(hdc, "\u26a1", -1, ctypes.byref(wintypes.RECT(18, 12, 42, 36)), 0x20)

            g32.SetTextColor(hdc, 0x00FFFFFF) # ?????-????? ?????? ?????????
            u32.DrawTextW(hdc, cur_t, -1, ctypes.byref(wintypes.RECT(42, 12, w - 16, 36)), 0x20 | 0x8000)

            g32.SelectObject(hdc, fb)
            g32.SetTextColor(hdc, 0x00B8C0CC) # ??????? ???????-????? ?????
            u32.DrawTextW(hdc, cur_b, -1, ctypes.byref(wintypes.RECT(20, 41, w - 16, h - 8)), 0x20 | 0x8000)
            u32.ReleaseDC(hwnd, hdc)

        msg = wintypes.MSG()
        hide_at = 0.0
        visible = False
        next_paint = 0.0

        while True:
            while not _HUD_Q.empty():
                t_str, b_str = _HUD_Q.get_nowait()
                cur_t = str(t_str).upper()
                cur_b = str(b_str)
                u32.ShowWindow(hwnd, 8)
                u32.SetWindowPos(hwnd, -1, x_pos, y_pos, w, h, 0x0010 | 0x0040)
                paint_hud()
                visible = True
                hide_at = time.time() + 5.0
                next_paint = time.time() + 0.08

            if visible:
                now = time.time()
                if now >= hide_at:
                    u32.ShowWindow(hwnd, 0)
                    visible = False
                elif now >= next_paint:
                    paint_hud()
                    next_paint = now + 0.15

            while u32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1) != 0:
                u32.TranslateMessage(ctypes.byref(msg))
                u32.DispatchMessageW(ctypes.byref(msg))
            time.sleep(0.04)
    except Exception:
        pass

def show_game_hud(title, text):
    global _HUD_STARTED
    if not _HUD_STARTED:
        _HUD_STARTED = True
        threading.Thread(target=_hud_master_worker, daemon=True).start()
    _HUD_Q.put((title, text))

def notify_ui(text):
    show_game_hud("SACHELKO HUD", text)


_TOPBAR_VISIBLE = True

def _is_rust_foreground(u32, k32):
    try:
        fg = u32.GetForegroundWindow()
        if not fg:
            return False
        pid = wintypes.DWORD(0)
        u32.GetWindowThreadProcessId(fg, ctypes.byref(pid))
        if not pid.value:
            return False
        h_proc = k32.OpenProcess(0x1000, False, pid.value) # PROCESS_QUERY_LIMITED_INFORMATION
        if not h_proc:
            return False
        buf = ctypes.create_unicode_buffer(260)
        sz = wintypes.DWORD(260)
        ok = k32.QueryFullProcessImageNameW(h_proc, 0, buf, ctypes.byref(sz))
        k32.CloseHandle(h_proc)
        if ok:
            return buf.value.lower().endswith("rustclient.exe")
    except Exception:
        pass
    return False

def _top_status_bar_worker():
    try:
        u32 = ctypes.windll.user32
        g32 = ctypes.windll.gdi32
        k32 = ctypes.windll.kernel32

        class POINT(ctypes.Structure):
            _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

        class SYSTEMTIME(ctypes.Structure):
            _fields_ = [
                ("wYear", wintypes.WORD), ("wMonth", wintypes.WORD), ("wDayOfWeek", wintypes.WORD),
                ("wDay", wintypes.WORD), ("wHour", wintypes.WORD), ("wMinute", wintypes.WORD),
                ("wSecond", wintypes.WORD), ("wMilliseconds", wintypes.WORD)
            ]

        u32.CreateWindowExW.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID]
        u32.CreateWindowExW.restype = wintypes.HWND
        u32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
        u32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT]
        u32.SetWindowRgn.argtypes = [wintypes.HWND, wintypes.HRGN, wintypes.BOOL]
        u32.SetLayeredWindowAttributes.argtypes = [wintypes.HWND, wintypes.COLORREF, ctypes.c_ubyte, wintypes.DWORD]
        u32.GetDC.argtypes = [wintypes.HWND]
        u32.GetDC.restype = wintypes.HDC
        u32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
        u32.DrawTextW.argtypes = [wintypes.HDC, wintypes.LPCWSTR, ctypes.c_int, wintypes.LPVOID, wintypes.UINT]
        u32.GetForegroundWindow.restype = wintypes.HWND
        u32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        k32.OpenProcess.restype = wintypes.HANDLE
        k32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
        k32.CloseHandle.argtypes = [wintypes.HANDLE]

        g32.CreateSolidBrush.restype = wintypes.HBRUSH
        g32.CreatePen.restype = wintypes.HPEN
        g32.CreateFontW.restype = wintypes.HFONT
        g32.CreatePolygonRgn.argtypes = [ctypes.POINTER(POINT), ctypes.c_int, ctypes.c_int]
        g32.CreatePolygonRgn.restype = wintypes.HRGN
        g32.Polygon.argtypes = [wintypes.HDC, ctypes.POINTER(POINT), ctypes.c_int]
        g32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
        g32.SelectObject.restype = wintypes.HGDIOBJ
        g32.SetBkMode.argtypes = [wintypes.HDC, ctypes.c_int]
        g32.SetTextColor.argtypes = [wintypes.HDC, wintypes.COLORREF]
        g32.CreateCompatibleDC.argtypes = [wintypes.HDC]
        g32.CreateCompatibleDC.restype = wintypes.HDC
        g32.CreateCompatibleBitmap.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int]
        g32.CreateCompatibleBitmap.restype = wintypes.HBITMAP
        g32.BitBlt.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.HDC, ctypes.c_int, ctypes.c_int, wintypes.DWORD]
        g32.DeleteDC.argtypes = [wintypes.HDC]
        g32.DeleteObject.argtypes = [wintypes.HGDIOBJ]

        sw = u32.GetSystemMetrics(0)
        w, h, cut = 280, 30, 8
        x_pos, y_pos = max(10, sw - w - 18), 14

        ex_style = 0x00000008 | 0x00000080 | 0x00080000 | 0x08000000
        hwnd = u32.CreateWindowExW(ex_style, "STATIC", "", 0x80000000, x_pos, y_pos, w, h, None, None, None, None)

        pts_arr = (POINT * 5)(
            POINT(0, 0),
            POINT(w - 1, 0),
            POINT(w - 1, h - 1),
            POINT(cut, h - 1),
            POINT(0, h - 1 - cut)
        )
        rgn = g32.CreatePolygonRgn(pts_arr, 5, 1)
        u32.SetWindowRgn(hwnd, rgn, True)
        u32.SetLayeredWindowAttributes(hwnd, 0, 0, 0x2)

        # ???????? ?????? ??????? (?? ????????? ? ?????)
        h_bg = g32.CreateSolidBrush(0x00100D0D)     # #0d0d10 ???????-??????
        pen_rust = g32.CreatePen(0, 1, 0x0018266E)  # #6e2618 ???????????? ?????-??????? ??????
        f_bar = g32.CreateFontW(14, 0, 0, 0, 600, 0, 0, 0, 204, 0, 0, 5, 0, "Segoe UI")

        state = {"srv": "RUST", "online": "--/--", "last_a2s": 0.0, "shown": False}

        def refresh_a2s():
            if not steam_a2s:
                return
            try:
                for c in steam_a2s.detect_live_rust_udp()[:3]:
                    info = steam_a2s.query_a2s_info(c["ip"], c["port"], timeout=1.0)
                    if info:
                        nm = str(info.get("name", "RUST")).split("|")[0].strip()[:15]
                        state["srv"] = nm or "RUST"
                        state["online"] = f"{info['players']}/{info['max']}"
                        return
            except Exception:
                pass

        def draw_bar():
            hdc = u32.GetDC(hwnd)
            if not hdc:
                return
            # ??????? ??????????? ? ?????? ? ????????? ????? ??????? ?? 100%!
            mem_dc = g32.CreateCompatibleDC(hdc)
            mem_bmp = g32.CreateCompatibleBitmap(hdc, w, h)
            old_bmp = g32.SelectObject(mem_dc, mem_bmp)

            g32.SelectObject(mem_dc, pen_rust)
            g32.SelectObject(mem_dc, h_bg)
            g32.Polygon(mem_dc, pts_arr, 5)
            g32.SetBkMode(mem_dc, 1)
            g32.SelectObject(mem_dc, f_bar)

            st_now = SYSTEMTIME()
            k32.GetLocalTime(ctypes.byref(st_now))
            now_str = f"{st_now.wHour:02d}:{st_now.wMinute:02d}"

            g32.SetTextColor(mem_dc, 0x002848B8) # ???????????? ????????-??????? ??????
            u32.DrawTextW(mem_dc, "\u26a1", -1, ctypes.byref(wintypes.RECT(11, 6, 28, h - 4)), 0x20)

            g32.SetTextColor(mem_dc, 0x00D0C8C0) # ?????? ??????-????? ?????
            txt = f"{state['srv']}  |  {state['online']}  |  {now_str}"
            u32.DrawTextW(mem_dc, txt, -1, ctypes.byref(wintypes.RECT(28, 6, w - 10, h - 4)), 0x20 | 0x8000)

            g32.BitBlt(hdc, 0, 0, w, h, mem_dc, 0, 0, 0x00CC0020) # SRCCOPY
            g32.SelectObject(mem_dc, old_bmp)
            g32.DeleteObject(mem_bmp)
            g32.DeleteDC(mem_dc)
            u32.ReleaseDC(hwnd, hdc)

        msg = wintypes.MSG()
        while True:
            now = time.time()
            should_show = _TOPBAR_VISIBLE and _is_rust_foreground(u32, k32)
            if should_show:
                if now - state["last_a2s"] >= 25.0:
                    state["last_a2s"] = now
                    threading.Thread(target=refresh_a2s, daemon=True).start()
                if not state["shown"]:
                    u32.ShowWindow(hwnd, 8)
                    draw_bar()
                    for step in range(1, 15):
                        t = 1.0 - (1.0 - step / 14.0) ** 3
                        cur_x = int(sw + (x_pos - sw) * t)
                        cur_a = int(35 + 150 * t)
                        u32.SetWindowPos(hwnd, -1, cur_x, y_pos, w, h, 0x0010 | 0x0040)
                        u32.SetLayeredWindowAttributes(hwnd, 0, cur_a, 0x2)
                        time.sleep(0.012)
                    state["shown"] = True
                else:
                    u32.SetWindowPos(hwnd, -1, x_pos, y_pos, w, h, 0x0010 | 0x0040)
                    draw_bar()
            else:
                if state["shown"]:
                    for step in range(1, 15):
                        t = (step / 14.0) ** 2.2
                        cur_x = int(x_pos + (sw - x_pos) * t)
                        cur_a = max(25, int(185 * (1.0 - t)))
                        u32.SetWindowPos(hwnd, -1, cur_x, y_pos, w, h, 0x0010 | 0x0040)
                        u32.SetLayeredWindowAttributes(hwnd, 0, cur_a, 0x2)
                        time.sleep(0.012)
                    state["shown"] = False
                else:
                    u32.SetWindowPos(hwnd, -1, sw, y_pos, w, h, 0x0010 | 0x0040)

            while u32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1) != 0:
                u32.TranslateMessage(ctypes.byref(msg))
                u32.DispatchMessageW(ctypes.byref(msg))
            time.sleep(0.25)
    except Exception:
        pass

def handle_online_hud():
    def _q():
        title = "\u041e\u041d\u041b\u0410\u0419\u041d \u0421\u0415\u0420\u0412\u0415\u0420\u0410"
        if steam_a2s:
            for c in steam_a2s.detect_live_rust_udp()[:6]:
                info = steam_a2s.query_a2s_info(c["ip"], c["port"], timeout=1.0)
                if info:
                    show_game_hud(title, f"{info['name']}: {info['players']}/{info['max']} \u0438\u0433\u0440\u043e\u043a\u043e\u0432")
                    push_to_hub("/api/rustplus/pair_manual", {"ip": info["ip"], "port": info["port"]})
                    return
        try:
            tok = get_effective_token()
            if tok:
                req = urllib.request.Request(HUB_URL + "/api/server", headers={"X-Auth-Token": tok, "User-Agent": "SachelkoDesktop/2.0"})
                j = json.loads(urllib.request.urlopen(req, timeout=4).read().decode("utf-8"))
                if j.get("ok") and j.get("data"):
                    d = j["data"]
                    show_game_hud(title, f"{d.get('name', 'Rust')}: {d.get('players', 0)}/{d.get('max', 200)} \u0438\u0433\u0440\u043e\u043a\u043e\u0432")
                    return
        except Exception:
            pass
        show_game_hud(title, "\u0417\u0430\u0439\u0434\u0438\u0442\u0435 \u043d\u0430 \u0441\u0435\u0440\u0432\u0435\u0440 \u0432 Rust \u0438\u043b\u0438 \u0432\u0432\u0435\u0434\u0438\u0442\u0435 IP:Port")
    threading.Thread(target=_q, daemon=True).start()


def _run_ocr_on_crop(crop_img):
    try:
        import numpy as np
        from rapidocr_onnxruntime import RapidOCR
        if not hasattr(_run_ocr_on_crop, "_engine"):
            _run_ocr_on_crop._engine = RapidOCR()
        arr = np.array(crop_img)
        res, _ = _run_ocr_on_crop._engine(arr)
        if not res:
            return []
        return [str(item[1]).strip() for item in res if len(item) >= 2 and str(item[1]).strip()]
    except Exception:
        return []

def handle_box_scan():
    def _work():
        try:
            import re, numpy as np
            from PIL import ImageGrab
            from rapidocr_onnxruntime import RapidOCR
            if not hasattr(_run_ocr_on_crop, "_engine"):
                _run_ocr_on_crop._engine = RapidOCR()

            img = ImageGrab.grab()
            w, h = img.size
            # ??? ?????? ?????? ?????/????? ?????????? ?? HUD Scale
            x0, y0, x1, y1 = int(w * 0.58), int(h * 0.16), int(w * 0.98), int(h * 0.88)
            from PIL import Image
            box_crop = img.crop((x0, y0, x1, y1))
            arr = np.array(box_crop, dtype=np.float32)
            from PIL import ImageEnhance, ImageOps
            bw_up = ImageEnhance.Sharpness(ImageOps.autocontrast(box_crop.resize((box_crop.width * 2, box_crop.height * 2), Image.Resampling.LANCZOS))).enhance(2.2)
            res, _ = _run_ocr_on_crop._engine(np.array(bw_up))
            rockets, c4, satchels, sulfur, gunpowder, explo_ammo = 0, 0, 0, 0, 0, 0
            seen_pts = []

            for item in (res or []):
                if len(item) < 2:
                    continue
                pts, raw_txt = item[0], str(item[1]).strip()
                clean_n = re.sub(r"[,\.\s]", "", raw_txt)
                if clean_n in ("x6", "X6", "х6", "Х6", "x", "X", "х", "Х", "xb", "xG", "6"):
                    qty = 6
                else:
                    m = re.match(r"^[xX\u0445\u0425]?(\d{1,5})$", clean_n)
                    if not m:
                        continue
                    qty = int(m.group(1))
                if qty <= 0 or qty > 10000:
                    continue

                xs = [p[0] / 2.0 for p in pts]
                ys = [p[1] / 2.0 for p in pts]
                cx = int((min(xs) + max(xs)) / 2)
                top_y = int(min(ys))

                # ?????? ???????????? ?? ????????? ?????????? (????? ??????? ???? ?? ????? ?? ~90px)
                if any(abs(cx - px) < 22 and abs(top_y - py) < 22 for px, py in seen_pts):
                    continue
                seen_pts.append((cx, top_y))

                iy0 = max(0, top_y - 44)
                iy1 = max(iy0 + 8, top_y - 2)
                ix0 = max(0, cx - 38)
                ix1 = min(arr.shape[1], cx + 18)
                icon = arr[iy0:iy1, ix0:ix1]
                if icon.size == 0:
                    continue

                r_ch, g_ch, b_ch = icon[:, :, 0], icon[:, :, 1], icon[:, :, 2]
                yellow_px = int(((r_ch > 125) & (g_ch > 95) & (b_ch < 105) & ((r_ch - b_ch) > 35)).sum())
                red_px = int(((r_ch > 145) & (g_ch < 90) & (b_ch < 80) & ((r_ch - g_ch) > 55)).sum())
                olive_px = int(((r_ch > 58) & (r_ch < 175) & (g_ch > 58) & (g_ch < 175) & (np.abs(r_ch - g_ch) < 28)).sum())

                # ????????? ???? (???? > 256) ? ????????? ??????? 5.56 (???? 10..256)
                if yellow_px > 16 and qty > 256:
                    sulfur += qty
                elif red_px > 35 and qty <= 10:
                    if red_px > 120: c4 += qty
                    else: satchels += qty
                elif 1 <= qty <= 6 and olive_px > 32 and yellow_px < 28:
                    rockets += qty
                elif 10 <= qty <= 256 and (olive_px > 25 or yellow_px > 12):
                    explo_ammo += qty
                elif qty >= 200 and 38.0 < float(icon.mean()) < 64.0 and float(icon.std()) > 26.0 and abs(float(r_ch.mean()) - float(b_ch.mean())) < 7.0 and yellow_px < 8:
                    gunpowder += qty

            total_sulfur_add = sulfur + explo_ammo * 25
            if rockets > 0 or c4 > 0 or satchels > 0 or total_sulfur_add > 0 or gunpowder > 0:
                push_to_hub("/api/box_scan_save", {
                    "rockets": rockets,
                    "c4": c4,
                    "satchels": satchels,
                    "sulfur": total_sulfur_add,
                    "gunpowder": gunpowder
                })
                show_game_hud(
                    "\u2705 \u0421\u0423\u041d\u0414\u0423\u041a \u0417\u0410\u041f\u0418\u0421\u0410\u041d (Alt+1)",
                    f"\u0420\u0430\u043a\u0435\u0442\u044b: +{rockets} | C4: +{c4} | \u0421\u0435\u0440\u0430: +{total_sulfur_add} | \u041f\u043e\u0440\u043e\u0445: +{gunpowder} | \u0420\u0430\u0437\u0440.: +{explo_ammo}"
                )
            else:
                show_game_hud(
                    "\u26a0 \u0421\u041a\u0410\u041d\u0415\u0420 \u042f\u0429\u0418\u041a\u0410 (Alt+1)",
                    "\u0412\u0437\u0440\u044b\u0432\u0447\u0430\u0442\u043a\u0430 \u0438 \u0441\u0435\u0440\u0430 \u0432 \u0441\u0443\u043d\u0434\u0443\u043a\u0435 \u043d\u0435 \u043d\u0430\u0439\u0434\u0435\u043d\u044b"
                )
        except Exception as e:
            show_game_hud("\u26a0 \u0421\u041a\u0410\u041d\u0415\u0420 (Alt+1)", str(e)[:60])
    threading.Thread(target=_work, daemon=True).start()

def handle_gene_scan():
    show_game_hud("\u23f3 \u0421\u041a\u0410\u041d\u0415\u0420 \u0413\u0415\u041d\u041e\u0412 (Alt+2)", "\u0421\u0447\u0438\u0442\u044b\u0432\u0430\u044e \u0433\u0435\u043d\u044b \u0440\u0430\u0441\u0442\u0435\u043d\u0438\u044f...")
    def _work():
        try:
            import re
            from PIL import ImageGrab
            img = ImageGrab.grab()
            w, h = img.size
            crop = img.crop((int(w * 0.30), int(h * 0.25), int(w * 0.70), int(h * 0.75)))
            lines = _run_ocr_on_crop(crop)
            joined = " ".join(lines).upper()
            genes = re.findall(r"\b[GYHWX]{6}\b", joined)
            if genes:
                g_str = ", ".join(dict.fromkeys(genes))
                push_to_hub("/api/genes_add", {"genes": genes})
                show_game_hud("\ud83c\udf31 \u0413\u0415\u041d\u042b \u0421\u0427\u0418\u0422\u0410\u041d\u042b (Alt+2)", f"\u041d\u0430\u0439\u0434\u0435\u043d\u043e: {g_str} (\u0434\u043e\u0431\u0430\u0432\u043b\u0435\u043d\u043e \u0432 \u0441\u0435\u043b\u0435\u043a\u0442\u043e\u0440)")
            else:
                show_game_hud("\ud83c\udf31 \u0421\u041a\u0410\u041d\u0415\u0420 \u0413\u0415\u041d\u041e\u0412 (Alt+2)", "\u041d\u0430\u0432\u0435\u0434\u0438\u0442\u0435 \u043f\u0440\u0438\u0446\u0435\u043b \u043d\u0430 \u043a\u0443\u0441\u0442/\u043a\u043b\u043e\u043d \u0441 \u0433\u0435\u043d\u0430\u043c\u0438 (G/Y/H/W/X) \u0438 \u043d\u0430\u0436\u043c\u0438\u0442\u0435 Alt+2")
        except Exception as e:
            show_game_hud("\u26a0 \u0413\u0415\u041d\u042b (Alt+2)", str(e)[:60])
    threading.Thread(target=_work, daemon=True).start()




class DesktopAPI:
    def capture_map(self):
        try: handle_map_capture()
        except Exception: pass
    def win_move(self, dx, dy):
        try:
            u32 = ctypes.windll.user32
            u32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
            u32.FindWindowW.restype = wintypes.HWND
            u32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
            u32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT]
            hwnd = u32.FindWindowW(None, "Sachelko Rust HUD (Safe & Lite)")
            if hwnd:
                rc = wintypes.RECT()
                u32.GetWindowRect(hwnd, ctypes.byref(rc))
                u32.SetWindowPos(hwnd, 0, rc.left + int(dx), rc.top + int(dy), 0, 0, 0x0001 | 0x0004 | 0x0010)
        except Exception:
            pass
    def win_close(self):
        try: window.destroy()
        except Exception: os._exit(0)
    def win_min(self):
        try: window.minimize()
        except Exception: pass
    def win_max(self):
        try: window.toggle_fullscreen()
        except Exception: pass
    def login_steam(self):
        try:
            import webbrowser
            webbrowser.open(HUB_URL + "/steam_login")
        except Exception:
            pass

def native_hotkey_worker():
    MOD_ALT = 0x0001
    MOD_NOREPEAT = 0x4000
    user32 = ctypes.windll.user32
    user32.RegisterHotKey(None, 1, MOD_ALT | MOD_NOREPEAT, 0x31) # Alt + 1
    user32.RegisterHotKey(None, 2, MOD_ALT | MOD_NOREPEAT, 0x32) # Alt + 2
    user32.RegisterHotKey(None, 3, MOD_ALT | MOD_NOREPEAT, 0x33) # Alt + 3
    user32.RegisterHotKey(None, 4, MOD_NOREPEAT, 0x77)           # F8
    msg = wintypes.MSG()
    while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
        if msg.message == 0x0312:
            hk_id = msg.wParam
            if hk_id == 1: handle_box_scan()
            elif hk_id == 2: handle_gene_scan()
            elif hk_id == 3:
                try: handle_online_hud()
                except Exception: pass
            elif hk_id == 4:
                try: handle_map_capture()
                except Exception: pass
        user32.TranslateMessage(ctypes.byref(msg))
        user32.DispatchMessageW(ctypes.byref(msg))

def auto_server_watcher():
    last_srv = ""
    while True:
        try:
            from steam_a2s import get_steam_history_by_lastplayed
            hist = get_steam_history_by_lastplayed()
            if hist:
                cur = f"{hist[0]['ip']}:{hist[0]['port']}"
                if cur != last_srv:
                    last_srv = cur
                    push_to_hub("/api/set_local_server", hist[0])
        except Exception:
            pass
        time.sleep(10)

threading.Thread(target=_top_status_bar_worker, daemon=True).start()

def _auto_map_on_g_worker():
    try:
        u32 = ctypes.windll.user32
        k32 = ctypes.windll.kernel32
        last_captured_tag = ""
        g_hold_start = 0.0
        while True:
            time.sleep(0.25)
            if not _is_rust_foreground(u32, k32):
                g_hold_start = 0.0
                continue
            if (u32.GetAsyncKeyState(0x47) & 0x8000) != 0:
                if g_hold_start == 0.0:
                    g_hold_start = time.time()
                elif time.time() - g_hold_start >= 0.65:
                    cur_tag = "default"
                    try:
                        import glob
                        for base in (r"D:\SteamLibrary\steamapps\common\Rust\maps", r"C:\Program Files (x86)\Steam\steamapps\common\Rust\maps"):
                            if os.path.isdir(base):
                                fs = glob.glob(os.path.join(base, "*.map"))
                                if fs:
                                    newest = max(fs, key=os.path.getmtime)
                                    cur_tag = f"{os.path.basename(newest)}:{int(os.path.getmtime(newest))}"
                                    break
                    except Exception:
                        pass
                    if cur_tag != last_captured_tag:
                        last_captured_tag = cur_tag
                        handle_map_capture()
                    g_hold_start = time.time() + 9999.0
            else:
                g_hold_start = 0.0
    except Exception:
        pass

if __name__ == "__main__":
    threading.Thread(target=_auto_map_on_g_worker, daemon=True).start()
    threading.Thread(target=_top_status_bar_worker, daemon=True).start()
    threading.Thread(target=auto_server_watcher, daemon=True).start()
    if os.path.exists("local_server.json"):
        try: ACTIVE_SERVER = json.load(open("local_server.json", encoding="utf-8"))
        except Exception: pass
    threading.Thread(target=native_hotkey_worker, daemon=True).start()
    window = webview.create_window("Sachelko Rust HUD (Safe & Lite)", HUB_URL, width=1160, height=760, frameless=True, easy_drag=False, js_api=DesktopAPI())
    
def _apply_window_icon():
    try:
        ico_p = os.path.join(getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))), "sachelko.ico")
        if os.path.exists(ico_p):
            u32 = ctypes.windll.user32
            hicon = u32.LoadImageW(None, ico_p, 1, 0, 0, 0x00000010 | 0x00008000)
            if hicon:
                for _ in range(15):
                    hwnd = u32.FindWindowW(None, "Sachelko Rust HUD")
                    if hwnd:
                        u32.SendMessageW(hwnd, 0x0080, 0, hicon)
                        u32.SendMessageW(hwnd, 0x0080, 1, hicon)
                        break
                    time.sleep(0.3)
    except Exception:
        pass
threading.Thread(target=_apply_window_icon, daemon=True).start()

    webview.start()
