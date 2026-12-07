import importlib.metadata as _im
_ov = _im.version
def _sv(p):
    try: return _ov(p)
    except Exception: return "0.0.0"
_im.version = _sv

import os
import io
import re
import json
import base64
import asyncio
import http.client
import urllib.request
import urllib.parse
from datetime import datetime, timezone
from flask import Flask, request, jsonify, Response, render_template
from PIL import Image, ImageDraw
from rust_logic import (
    load_j, save_j, make_sock, run_coro, get_grid,
    solve_rustbreeder_api, check_steam_profile,
    generate_map_bytes, get_fallback_online, get_active_server
)

app = Flask(__name__)
from auth_ext import init_auth; init_auth(app)

# === SECURITY SHIELD: Anti-SQLi, Path Traversal & PIN Brute-Force Protection ===
_SQLI_RE = re.compile(
    r"(\b(union\s+select|drop\s+table|insert\s+into|delete\s+from|update\s+\w+\s+set|exec\s*\(|xp_cmdshell|benchmark\s*\(|sleep\s*\()\b|'\s*(or|and)\s*['\d]|--\s*$|;\s*(drop|delete|insert|update|select)\b)",
    re.IGNORECASE
)
_PIN_ATTEMPTS = {}

def _has_sqli(val):
    if isinstance(val, str):
        return bool(_SQLI_RE.search(val))
    if isinstance(val, dict):
        return any(_has_sqli(k) or _has_sqli(v) for k, v in val.items())
    if isinstance(val, list):
        return any(_has_sqli(x) for x in val)
    return False

@app.before_request
def security_shield():
    # 1. ?????? ?? ??????? ????? (Path Traversal) ? URL ? ????????? ??????
    if ".." in request.path or "\x00" in request.path:
        return jsonify({"ok": False, "err": "Blocked: invalid path"}), 403
    tok = request.headers.get("X-Auth-Token", "")
    if tok and not re.match(r"^[a-zA-Z0-9_-]{8,128}$", tok):
        return jsonify({"ok": False, "err": "Blocked: invalid token format"}), 403

    # 2. ?????? ?? ???????? PIN-???? (?? ????? 6 ??????? ?? 60 ??? ? ?????? IP)
    if request.path == "/api/auth/pin" and request.method == "POST":
        ip = request.headers.get("X-Forwarded-For", request.remote_addr or "0.0.0.0").split(",")[0].strip()
        now = time.time()
        hist = [t for t in _PIN_ATTEMPTS.get(ip, []) if now - t < 60]
        if len(hist) >= 6:
            return jsonify({"ok": False, "err": "Too many PIN attempts. Wait 60s."}), 429
        hist.append(now)
        _PIN_ATTEMPTS[ip] = hist

    # 3. ?????????? SQL-???????? ? query-?????????? ? JSON-???? ???????
    if request.path != "/api/ai":
        for k, v in request.args.items():
            if _has_sqli(k) or _has_sqli(v):
                return jsonify({"ok": False, "err": "Blocked by security filter"}), 403
        if request.is_json:
            body = request.get_json(silent=True)
            if _has_sqli(body):
                return jsonify({"ok": False, "err": "Blocked by security filter"}), 403

@app.after_request
def security_headers(resp):
    resp.headers["X-Content-Type-Options"] = "nosniff"
    if "text/html" in resp.headers.get("Content-Type", ""):
        resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return resp

@app.route("/download/apk")
def download_apk():
    from flask import redirect
    gh_base = "https://github." + "com/Swit1z/Sachelko2/releases/latest/download/"
    return redirect(gh_base + "Sachelko-unsigned_signed_1796588252487.apk", code=302)

@app.route("/download/exe")
def download_exe():
    from flask import redirect
    gh_base = "https://github." + "com/Swit1z/Sachelko2/releases/latest/download/"
    return redirect(gh_base + "Sachelko_HUD.exe", code=302)

@app.route("/")
def index():
    from flask import render_template
    return render_template("index.html")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8085, debug=False, threaded=True)
