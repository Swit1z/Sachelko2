import os, re, json, secrets, threading, urllib.request, urllib.parse
from flask import request, jsonify, session, redirect
from rustplus import FCMListener
from rust_logic import (
    load_j, save_j, check_steam_profile, get_active_server,
    set_user_ctx, get_user_ctx, OWNER_SID
)

TOKENS_FILE = "user_tokens.json"
USER_LISTENERS = {}

def load_tokens():
    try: return json.load(open(TOKENS_FILE, encoding="utf-8"))
    except Exception: return {}

def save_tokens(d):
    json.dump(d, open(TOKENS_FILE, "w", encoding="utf-8"), indent=2)

def issue_token(sid):
    toks = load_tokens()
    tok = secrets.token_hex(16)
    toks[tok] = str(sid)
    save_tokens(toks)
    return tok

def get_owner_pin():
    try: return open("owner_pin.txt", encoding="utf-8").read().strip()
    except Exception: return "5428"

def is_local_req():
    ra = request.remote_addr or ""
    fwd = request.headers.get("X-Forwarded-For", "")
    return (ra in ("127.0.0.1", "::1")) and not fwd

class UserPairListener(FCMListener):
    def __init__(self, cfg, uid):
        super().__init__(cfg)
        self.uid = uid
    def on_notification(self, obj, notification, data_message):
        try:
            raw_d = getattr(data_message, "data", {}) or {}
            body_json = {}
            if isinstance(raw_d.get("body"), str) and raw_d["body"].startswith("{"):
                body_json = json.loads(raw_d["body"])
            elif isinstance(notification, dict) and isinstance(notification.get("body"), str) and notification["body"].startswith("{"):
                body_json = json.loads(notification["body"])
            if body_json.get("type") == "server" and body_json.get("playerToken"):
                set_user_ctx(self.uid)
                save_j("server_pair.json", body_json)
                srv_db = load_j("servers.json", {"active": "", "list": {}})
                sk = str(body_json.get("id") or f"{body_json.get('ip')}:{body_json.get('port')}")
                srv_db["list"][sk] = body_json
                srv_db["active"] = sk
                save_j("servers.json", srv_db)
        except Exception:
            pass

def ensure_global_fcm_listener(cfg=None):
    old_lst = USER_LISTENERS.get("GLOBAL_BRIDGE")
    if old_lst and getattr(old_lst, "thread", None) and old_lst.thread.is_alive():
        return
    if cfg is None and os.path.exists("rustplus.config.json"):
        try:
            cfg = json.load(open("rustplus.config.json", encoding="utf-8"))
        except Exception:
            cfg = None
    if not cfg or not cfg.get("fcm_credentials"):
        return
    class MultiUserCatcher(FCMListener):
        def on_notification(self, obj, notification, data_message):
            try:
                raw_d = getattr(data_message, "data", {}) or {}
                b = raw_d.get("body") or (notification.get("body") if isinstance(notification, dict) else "")
                if isinstance(b, str) and b.startswith("{"):
                    data = json.loads(b)
                    if data.get("type") == "server" and data.get("playerToken"):
                        target_uid = str(data.get("playerId") or "")
                        if target_uid:
                            set_user_ctx(target_uid)
                            save_j("server_pair.json", data)
                            srv_db = load_j("servers.json", {"active": "", "list": {}})
                            sk = str(data.get("id") or f"{data.get('ip')}:{data.get('port')}")
                            srv_db["list"][sk] = data
                            srv_db["active"] = sk
                            save_j("servers.json", srv_db)
            except Exception:
                pass
    try:
        lst = MultiUserCatcher(cfg)
        lst.start(daemon=True)
        USER_LISTENERS["GLOBAL_BRIDGE"] = lst
    except Exception:
        pass

def start_user_listener(uid, cfg):
    ensure_global_fcm_listener(cfg)

def init_auth(app):
    ensure_global_fcm_listener()
    app.secret_key = get_owner_pin() + "_sachelko_sec_2026"

    @app.before_request
    def bind_user_context():
        if is_local_req():
            set_user_ctx(OWNER_SID)
            return
        tok = request.headers.get("X-Auth-Token") or request.args.get("auth_token") or ""
        uid = load_tokens().get(tok, "") if tok else session.get("uid", "")
        set_user_ctx(uid)
        p = request.path
        if p.startswith("/api/") and p not in ("/api/me", "/api/auth/pin", "/api/auth/logout", "/api/items", "/api/price"):
            if not uid:
                return jsonify({"ok": False, "auth_required": True, "err": "Auth required"}), 401

    @app.errorhandler(PermissionError)
    def handle_perm_err(e):
        return jsonify({"ok": False, "auth_required": True, "err": "Auth required"}), 401

    @app.route("/api/me")
    def api_me():
        uid = get_user_ctx()
        if not uid: return jsonify({"ok": True, "logged_in": False})
        prof = load_j("profile.json", {})
        sp = get_active_server()
        cfg = load_j("rustplus.config.json", {})
        if cfg.get("rustplus_auth_token"):
            start_user_listener(uid, cfg)
        my_pin = get_owner_pin() if uid == OWNER_SID else str(prof.get("pin", ""))
        return jsonify({"ok": True, "logged_in": True, "uid": uid, "pin": my_pin, "is_owner": (uid == OWNER_SID), "name": prof.get("name") or ("Owner" if uid == OWNER_SID else f"Player {uid[-4:]}"), "has_rustplus": bool(cfg.get("rustplus_auth_token") or sp.get("playerToken")), "active_server": sp.get("name", "")})

    @app.route("/api/auth/pin", methods=["POST"])
    def api_auth_pin():
        body = request.get_json(force=True)
        sid = "".join(c for c in str(body.get("sid", "")) if c.isdigit())
        pin = "".join(c for c in str(body.get("pin", "")) if c.isdigit())

        # ???? SteamID64 ?? ?????? ? ????????????? ?????????? ???????????? ?? ?????? PIN-????
        if not sid and pin:
            if pin == get_owner_pin():
                sid = str(OWNER_SID)
            else:
                import glob
                for pf in glob.glob("users/*/profile.json"):
                    try:
                        p_data = json.load(open(pf, encoding="utf-8"))
                        if str(p_data.get("pin", "")) == pin:
                            sid = os.path.basename(os.path.dirname(pf))
                            break
                    except Exception:
                        pass

        if not sid or not pin:
            return jsonify({"ok": False, "err": "Invalid PIN code"})

        if str(sid) == str(OWNER_SID):
            if pin != get_owner_pin():
                return jsonify({"ok": False, "err": "Invalid owner PIN"})
            tok = issue_token(sid)
            session["uid"] = str(sid)
            return jsonify({"ok": True, "token": tok, "sid": str(sid), "role": "owner"})

        set_user_ctx(sid)
        prof = load_j("profile.json", {})
        if not prof.get("pin"):
            prof["pin"] = pin
            save_j("profile.json", prof)
        elif str(prof.get("pin")) != pin:
            return jsonify({"ok": False, "err": "Invalid PIN code"})

        tok = issue_token(sid)
        session["uid"] = str(sid)
        return jsonify({"ok": True, "token": tok, "sid": str(sid), "role": "user"})

    @app.route("/api/auth/logout", methods=["POST"])
    def api_auth_logout():
        tok = request.headers.get("X-Auth-Token", "")
        if tok:
            toks = load_tokens(); toks.pop(tok, None); save_tokens(toks)
        session.clear(); return jsonify({"ok": True})

    @app.route("/api/rustplus/pair_manual", methods=["POST"])
    def api_rustplus_pair_manual():
        uid = get_user_ctx(); body = request.get_json(force=True); raw = str(body.get("data", "")).strip()
        try: parsed = json.loads(raw) if raw.startswith("{") else {}
        except Exception: parsed = {}
        if parsed.get("rustplus_auth_token"):
            save_j("rustplus.config.json", parsed)
            start_user_listener(uid, parsed)
            return jsonify({"ok": True, "msg": "??????? Rust+ ?????????! ??????? ? ???? -> Esc -> Rust+ -> ????????? ? ???????"})
        if parsed.get("playerToken") and (parsed.get("id") or parsed.get("ip")):
            parsed["playerId"] = int(parsed.get("playerId") or uid); save_j("server_pair.json", parsed)
            srv_db = load_j("servers.json", {"active": "", "list": {}}); sk = str(parsed.get("id") or f"{parsed.get('ip')}:{parsed.get('port')}")
            srv_db["list"][sk] = parsed; srv_db["active"] = sk; save_j("servers.json", srv_db)
            return jsonify({"ok": True, "msg": "?????? ????????!"})
        ip = str(body.get("ip", "")).strip(); port = str(body.get("port", "")).strip(); ptok = str(body.get("playerToken", "")).strip()
        if ip and port.isdigit() and ptok.lstrip("-").isdigit():
            sp = {"ip": ip, "port": int(port), "playerId": int(uid), "playerToken": int(ptok), "name": f"{ip}:{port}"}
            save_j("server_pair.json", sp); srv_db = load_j("servers.json", {"active": "", "list": {}}); sk = f"{ip}:{port}"
            srv_db["list"][sk] = sp; srv_db["active"] = sk; save_j("servers.json", srv_db)
            return jsonify({"ok": True, "msg": f"?????? {sk} ????????!"})
        return jsonify({"ok": False, "err": "???????? JSON ?? Facepunch (1 ?????? ????) ??? IP, ???? ? PlayerToken"})


    
    @app.route("/api/rustplus/pair_bridge", methods=["POST"])
    def api_rustplus_pair_bridge():
        uid = get_user_ctx()
        if not uid:
            return jsonify({"ok": False, "err": "Auth required (re-login via Steam)"}), 401
        body = request.get_json(force=True)
        rp_tok = str(body.get("rp_token", "")).strip()
        if not os.path.exists("rustplus.config.json"):
            return jsonify({"ok": False, "err": "Server rustplus.config.json missing"}), 500
        cfg = json.load(open("rustplus.config.json", encoding="utf-8"))
        expo_tok = cfg.get("expo_push_token", "")
        if not rp_tok:
            return jsonify({"ok": False, "err": "No Facepunch token captured"})
        if expo_tok:
            try:
                fp_url = "https://companion-rust." + "facepunch." + "com/api/push/register"
                req = urllib.request.Request(
                    fp_url,
                    data=json.dumps({"AuthToken": rp_tok, "DeviceId": f"sachelko-{uid}", "PushKind": 0, "PushToken": expo_tok}).encode("utf-8"),
                    headers={"Content-Type": "application/json"}
                )
                urllib.request.urlopen(req, timeout=10)
                set_user_ctx(uid)
                save_j("rp_token.json", {"rp_token": rp_tok, "ts": time.time()})
            except Exception as e:
                return jsonify({"ok": False, "err": f"Facepunch push error: {e}"})
        ensure_global_fcm_listener(cfg)
        return jsonify({"ok": True})

    @app.route("/api/pair_script")
    def api_pair_script():
        from flask import Response
        uid = get_user_ctx()
        if not uid:
            return "Auth required", 401
        tok = issue_token(uid)
        host = "https://tuna.free"
        py_script = f"""import os, sys, json, time, subprocess, urllib.request
try:
    import rustplus
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "rustplus"])
    import rustplus

print("=== SACHELKO RUST+ AUTO-PAIR ===")
print("1. ?????? ????????? ???? ???????? Rust+ (??? ??????????? ???????????? ??????)...")
if not os.path.exists("rustplus.config.json"):
    subprocess.run([sys.executable, "-m", "rustplus.cli", "fcm_register"])

cfg = json.load(open("rustplus.config.json", encoding="utf-8"))
print("2. ??????? ? Rust ?? ?????? ? ???????: Esc -> Rust+ -> ????????? ? ??????? (Pair)...")

class PairCatcher(rustplus.FCMListener):
    def on_notification(self, obj, notification, data_message):
        raw_d = getattr(data_message, "data", {{}}) or {{}}
        b = raw_d.get("body") or (notification.get("body") if isinstance(notification, dict) else "")
        if isinstance(b, str) and b.startswith("{{"):
            data = json.loads(b)
            if data.get("type") == "server" and data.get("playerToken"):
                req = urllib.request.Request(
                    "{host}/api/rustplus/pair_manual",
                    data=json.dumps({{"data": json.dumps(data)}}).encode("utf-8"),
                    headers={{"Content-Type": "application/json", "X-Auth-Token": "{tok}"}}
                )
                urllib.request.urlopen(req, timeout=10)
                print("\n??????! ?????? " + str(data.get("name", "")) + " ????????? ? ???? ?????????? ?? ????????!")
                os._exit(0)

PairCatcher(cfg).start()
while True:
    time.sleep(1)
"""
        return Response(py_script, mimetype="text/x-python", headers={"Content-Disposition": "attachment; filename=pair_sachelko.py"})


    @app.route("/pc_steam_done")
    def pc_steam_done():
        raw = " ".join(request.args.values()) + " " + request.url
        m = re.search(r"(\d{17})", urllib.parse.unquote(raw))
        if not m:
            return redirect("/")
        sid = m.group(1)
        if sid == OWNER_SID and not is_local_req():
            return redirect(f"/?owner_sid={sid}")
        set_user_ctx(sid)
        prof = load_j("profile.json", {})
        pin = prof.get("pin") or str(secrets.randbelow(9000) + 1000)
        nm, _, _ = check_steam_profile(sid)
        save_j("profile.json", {"sid": sid, "pin": pin, "name": nm})
        tok = issue_token(sid)
        session["uid"] = sid
        return redirect(f"/?auth_token={tok}&pc_pin={pin}")
