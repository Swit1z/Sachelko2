import importlib.metadata as _im
_ov, _om, _od = _im.version, _im.metadata, _im.distribution
class _DummyDist:
    version = "0.0.0"
    metadata = {"Name": "resvg", "Version": "0.0.0"}
    files = []
    def read_text(self, f): return ""
    def locate_file(self, p): return p
def _sv(p):
    try: return _ov(p)
    except Exception: return "0.0.0"
def _sm(p):
    try: return _om(p)
    except Exception: return _DummyDist.metadata
def _sd(p):
    try: return _od(p)
    except Exception: return _DummyDist()
_im.version, _im.metadata, _im.distribution = _sv, _sm, _sd
try:
    import importlib_metadata as _im2
    _im2.version, _im2.metadata, _im2.distribution = _sv, _sm, _sd
except Exception:
    pass

import os, sys, re, json, time, asyncio, threading, subprocess, urllib.request, urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler
import webview

HUB_URL = "https://" + "fast-moose-9795.a.tuna." + "free"
LOCAL_PORT = 18085
CURRENT_TOKEN = ""
ACTIVE_SERVER = None

try:
    import screen_scanner as sc
except Exception:
    sc = None

def push_to_hub(path, payload):
    if not CURRENT_TOKEN:
        return None
    try:
        req = urllib.request.Request(
            HUB_URL + path,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "User-Agent": "SachelkoDesktop/1.0", "X-Auth-Token": CURRENT_TOKEN}
        )
        with urllib.request.urlopen(req, timeout=8) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:
        return None

def notify_ui(text):
    try:
        window.evaluate_js(f"if(typeof showToast==='function') showToast({json.dumps(text)});")
    except Exception:
        pass

def rustplus_chat_worker():
    global ACTIVE_SERVER
    while True:
        time.sleep(3)
        if not ACTIVE_SERVER or not os.path.exists("rustplus.config.json"):
            continue
        srv = dict(ACTIVE_SERVER)
        try:
            import rustplus
            async def listen_loop():
                sock = rustplus.RustSocket(srv["ip"], int(srv["port"]), int(srv["playerId"]), int(srv["playerToken"]))
                await sock.connect()
                @sock.chat_event
                async def on_chat(event):
                    msg = str(getattr(event.message, "message", "") or "").strip()
                    low = msg.lower()
                    if not low.startswith("!"):
                        return
                    if low in ("!помощь", "!help", "!команды"):
                        await sock.send_team_message("[HUD] Команды: !рейд | !онлайн | !гены")
                    elif low in ("!онлайн", "!online"):
                        info = await sock.get_info()
                        await sock.send_team_message(f"[HUD] Онлайн: {info.players}/{info.max_players} (Очередь: {info.queued_players})")
                    elif low in ("!рейд", "!raid", "!сера"):
                        if os.path.exists("stash.json"):
                            st = json.load(open("stash.json", encoding="utf-8"))
                            tot = st.get("total_sulfur_eq", st.get("sulfur", 0))
                            gp = st.get("gunpowder", 0)
                            await sock.send_team_message(f"[HUD] Запас: {tot} серы (Порох: {gp}) -> {tot//2200} C4 / {tot//1400} Ракет")
                        else:
                            await sock.send_team_message("[HUD] Сначала нажмите Alt+1 у открытого ящика!")
                    elif low in ("!гены", "!genes"):
                        if os.path.exists("genes.json"):
                            gd = json.load(open("genes.json", encoding="utf-8"))
                            await sock.send_team_message(f"[HUD] Лучший клон: {gd.get('best_child','-')} ({' + '.join(gd.get('parents',[]))})")
                while ACTIVE_SERVER and ACTIVE_SERVER.get("ip") == srv["ip"]:
                    await asyncio.sleep(2)
                await sock.disconnect()
            asyncio.run(listen_loop())
        except Exception:
            time.sleep(5)

def hotkey_worker():
    try:
        import ctypes
        user32 = ctypes.windll.user32
        user32.RegisterHotKey(None, 1, 0x0001, 0x31)
        user32.RegisterHotKey(None, 2, 0x0001, 0x32)
        user32.RegisterHotKey(None, 3, 0x0001, 0x33)
        class MSG(ctypes.Structure):
            _fields_ = [("hwnd", ctypes.c_void_p), ("message", ctypes.c_uint), ("wParam", ctypes.c_size_t), ("lParam", ctypes.c_ssize_t), ("time", ctypes.c_ulong), ("pt_x", ctypes.c_long), ("pt_y", ctypes.c_long)]
        msg = MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
            if msg.message == 0x0312:
                if msg.wParam == 1 and sc:
                    res = sc.scan_rust_loot_box()
                    if res.get("ok"):
                        push_to_hub("/api/stash", res["stash"])
                        notify_ui(res["summary"])
                elif msg.wParam == 2 and sc:
                    res = sc.scan_rust_genes()
                    if res.get("ok"):
                        push_to_hub("/api/genes", res["data"])
                        notify_ui(res["summary"])
                elif msg.wParam == 3 and sc:
                    sc.reset_rust_genes()
                    notify_ui("🧬 База генов очищена!")
    except Exception:
        pass
class CallbackHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        global CURRENT_TOKEN
        raw_url = urllib.parse.unquote(self.path)
        m = re.search(r"(\d{17})", raw_url)
        target = HUB_URL
        if m:
            sid = m.group(1)
            try:
                if sid == "76561199027861424" and os.path.exists("owner_pin.txt"):
                    pin = open("owner_pin.txt", encoding="utf-8").read().strip()
                    req = urllib.request.Request(HUB_URL + "/api/auth/pin", data=json.dumps({"sid": sid, "pin": pin}).encode("utf-8"), headers={"Content-Type": "application/json", "User-Agent": "SachelkoDesktop/1.0"})
                else:
                    req = urllib.request.Request(HUB_URL + "/api/client/register", data=json.dumps({"sid": sid}).encode("utf-8"), headers={"Content-Type": "application/json", "User-Agent": "SachelkoDesktop/1.0"})
                with urllib.request.urlopen(req, timeout=8) as r:
                    res = json.loads(r.read().decode("utf-8"))
                if res.get("ok") and res.get("token"):
                    CURRENT_TOKEN = res["token"]
                    json.dump({"sid": sid, "token": res["token"], "pin": res.get("pin", "")}, open("session.json", "w", encoding="utf-8"))
                    p_str = f"&pc_pin={res['pin']}" if res.get("pin") else ""
                    target = f"{HUB_URL}/?auth_token={res['token']}{p_str}&pc_sid={sid}"
                else:
                    target = f"{HUB_URL}/?owner_sid={sid}"
            except Exception:
                target = f"{HUB_URL}/?owner_sid={sid}"
        self.send_response(302)
        self.send_header("Location", target)
        self.end_headers()
    def log_message(self, *args):
        pass

def start_local_cb():
    HTTPServer(("127.0.0.1", LOCAL_PORT), CallbackHandler).serve_forever()

class DesktopApi:
    def clear_session(self):
        global CURRENT_TOKEN
        CURRENT_TOKEN = ""
        if os.path.exists("session.json"):
            try: os.remove("session.json")
            except Exception: pass

    def set_token(self, tok):
        global CURRENT_TOKEN
        if tok:
            CURRENT_TOKEN = str(tok)

    def scan_box_now(self):
        if not sc:
            return {"ok": False, "err": "Модуль сканера недоступен"}
        res = sc.scan_rust_loot_box()
        if res.get("ok"):
            push_to_hub("/api/stash", res["stash"])
        return res

    def scan_genes_now(self):
        if not sc:
            return {"ok": False, "err": "Модуль сканера недоступен"}
        res = sc.scan_rust_genes()
        if res.get("ok"):
            push_to_hub("/api/genes", res["data"])
        return res

    def login_steam(self):
        ns = "http://" + "specs.openid." + "net/auth/2.0"
        local_cb = f"http://127.0.0.1:{LOCAL_PORT}/cb"
        params = {
            "openid.ns": ns, "openid.mode": "checkid_setup", "openid.return_to": local_cb,
            "openid.realm": f"http://127.0.0.1:{LOCAL_PORT}",
            "openid.identity": ns + "/identifier_select", "openid.claimed_id": ns + "/identifier_select",
        }
        window.load_url("https://steamcommunity." + "com/openid/login?" + urllib.parse.urlencode(params))

    def pair_rustplus(self):
        def set_pair_msg(txt):
            try:
                window.evaluate_js(f"if(document.getElementById('pairOut')) document.getElementById('pairOut').innerText={json.dumps(txt)};")
            except Exception:
                pass

        def worker():
            try:
                set_pair_msg("\u23f3 \u0412\u043e\u0439\u0434\u0438\u0442\u0435 \u0447\u0435\u0440\u0435\u0437 Steam \u0432 Facepunch Rust+...")
                fp_host = "companion-rust." + "facepunch." + "com"
                window.load_url("https://" + fp_host + "/login?returnUrl=/app")

                for _ in range(180):
                    time.sleep(1.0)
                    try:
                        window.evaluate_js("if(!window.ReactNativeWebView){window.ReactNativeWebView={postMessage:function(d){window._fpTokenData=d;}};}")
                        captured = window.evaluate_js("window._fpTokenData || (document.body ? document.body.innerText : '')")
                        cur_url = str(window.get_current_url() or "")
                        m = re.search(r'"Token"\s*:\s*"([^"]+)"', str(captured or ""))
                        if m:
                            rp_tok = m.group(1)
                            res = push_to_hub("/api/rustplus/pair_bridge", {"rp_token": rp_tok})
                            back_url = f"{HUB_URL}/?auth_token={CURRENT_TOKEN}" if CURRENT_TOKEN else HUB_URL
                            window.load_url(back_url)
                            time.sleep(1.5)
                            if res and res.get("ok"):
                                set_pair_msg("\u23f3 \u0413\u043e\u0442\u043e\u0432\u043e! \u0417\u0430\u0439\u0434\u0438\u0442\u0435 \u0432 Rust -> Esc -> Rust+ -> \u041f\u0440\u0438\u0432\u044f\u0437\u0430\u0442\u044c \u043a \u0441\u0435\u0440\u0432\u0435\u0440\u0443...")
                            else:
                                err_txt = (res or {}).get("err", "Bridge error")
                                set_pair_msg(f"\u26a0\ufe0f {err_txt}")
                            return
                        if "https://facepunch.com" in cur_url:
                            window.load_url("https://" + fp_host + "/login?returnUrl=/app")
                    except Exception:
                        pass
            except Exception as e:
                set_pair_msg(f"Err: {e}")

        threading.Thread(target=worker, daemon=True).start()
        return {"ok": True}

if __name__ == "__main__":
    if os.path.exists("local_server.json"):
        try:
            ACTIVE_SERVER = json.load(open("local_server.json", encoding="utf-8"))
        except Exception:
            pass
    if sc:
        sc.SCREEN_WATCH_ACTIVE = True
        threading.Thread(target=sc.screen_event_watcher_loop, daemon=True).start()
    threading.Thread(target=start_local_cb, daemon=True).start()
    threading.Thread(target=hotkey_worker, daemon=True).start()
    threading.Thread(target=rustplus_chat_worker, daemon=True).start()

    api = DesktopApi()
    start_url = f"{HUB_URL}/?v={int(time.time())}"
    if os.path.exists("session.json"):
        try:
            sess = json.load(open("session.json", encoding="utf-8"))
            if sess.get("token"):
                CURRENT_TOKEN = sess["token"]
                start_url += f"&auth_token={sess['token']}&pc_sid={sess.get('sid','')}&pc_pin={sess.get('pin','')}"
        except Exception:
            pass
    window = webview.create_window("Sachelko Rust HUD", start_url, width=1240, height=820, resizable=True, background_color="#0b0b0c", js_api=api)
    webview.start(private_mode=False)
