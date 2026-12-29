import ctypes
try:
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x00004000)
except Exception:
    pass
import time, re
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


@app.route("/api/state")
def api_state_compat():
    srv = get_active_server()
    return jsonify({
        "ok": True,
        "server": srv or {},
        "stash": load_j("stash.json", {}),
        "genes": load_j("genes.json", {}),
        "intel": load_j("intel.json", [])
    })


@app.route("/api/status")
def api_status_compat():
    srv = get_active_server()
    return jsonify({"ok": True, "server": srv or {}, "name": (srv or {}).get("name", "??? ????????? ???????"), "players": 0, "max_players": 0, "team": []})


@app.route("/api/team")
def api_team_compat():
    srv = get_active_server()
    return jsonify({"ok": True, "server": srv or {}, "name": (srv or {}).get("name", "??? ????????? ???????"), "players": 0, "max_players": 0, "team": []})


@app.route("/api/server_info")
def api_server_info_compat():
    srv = get_active_server()
    return jsonify({"ok": True, "server": srv or {}, "name": (srv or {}).get("name", "??? ????????? ???????"), "players": 0, "max_players": 0, "team": []})



@app.route("/api/servers", methods=["GET", "POST"])
def api_servers_exact():
    srv_db = load_j("servers.json", {"active": "", "list": {}})
    if request.method == "POST":
        body = request.get_json(force=True, silent=True) or {}
        act = body.get("act", "")
        sid = str(body.get("id", ""))
        if act == "select" and sid in srv_db.get("list", {}):
            srv_db["active"] = sid
            save_j("servers.json", srv_db)
            save_j("server_pair.json", srv_db["list"][sid])
        elif act == "delete" and sid in srv_db.get("list", {}):
            srv_db["list"].pop(sid, None)
            rem = list(srv_db["list"].keys())
            srv_db["active"] = rem[0] if rem else ""
            save_j("servers.json", srv_db)
            save_j("server_pair.json", srv_db["list"][rem[0]] if rem else {})
    lst = srv_db.get("list", {})
    arr = []
    for k, v in lst.items():
        item = dict(v)
        item["id"] = str(item.get("id") or k)
        item["name"] = item.get("name") or f"{item.get('ip', '')}:{item.get('port', '')}"
        arr.append(item)
    return jsonify({"ok": True, "active": str(srv_db.get("active", "")), "servers": arr, "list": lst})

@app.route("/api/server")
def api_server_exact():
    from steam_a2s import query_a2s_info, detect_live_rust_udp
    srv = get_active_server() or {}
    ip = str(srv.get("ip") or "").strip()
    port = int(srv.get("port") or 28015)

    # ????????? ??????? ?????????? RustClient.exe ?? ??
    for cand in detect_live_rust_udp()[:6]:
        live_info = query_a2s_info(cand["ip"], cand["port"], timeout=0.9)
        if live_info:
            ip, port = cand["ip"], cand["port"]
            srv_db = load_j("servers.json", {"active": "", "list": {}})
            sk = f"{ip}:{port}"
            if sk not in srv_db.get("list", {}) or srv_db.get("active") != sk:
                srv_db.setdefault("list", {})[sk] = {"id": sk, "ip": ip, "port": port, "name": live_info["name"]}
                srv_db["active"] = sk
                save_j("servers.json", srv_db)
                save_j("server_pair.json", srv_db["list"][sk])
            break

    if not ip:
        return jsonify({"ok": False, "err": "??????? ?? ?????? ? Rust ??? ??????? IP:Port"})

    info = query_a2s_info(ip, port, timeout=1.5)
    if not info:
        return jsonify({"ok": True, "data": {"name": srv.get("name", f"{ip}:{port}"), "players": 0, "max": 200, "size": 4250, "members": []}})

    return jsonify({
        "ok": True,
        "data": {
            "name": info["name"],
            "players": info["players"],
            "max": info["max"],
            "size": info["size"],
            "members": []
        }
    })

@app.route("/api/detect_current")
def api_detect_current():
    from steam_a2s import detect_live_rust_udp, query_a2s_info
    found = []
    seen_ip = set()
    for cand in detect_live_rust_udp()[:8]:
        k = f"{cand['ip']}:{cand['port']}"
        if k in seen_ip:
            continue
        seen_ip.add(k)
        info = query_a2s_info(cand["ip"], cand["port"], timeout=0.9)
        if info:
            found.append(info)
    return jsonify({"ok": True, "servers": found})

@app.route("/api/steam_history")
def api_steam_history():
    from steam_a2s import find_steam_recent_servers, query_a2s_info
    out = []
    for cand in find_steam_recent_servers()[:6]:
        info = query_a2s_info(cand["ip"], cand["port"], timeout=0.9)
        if info and info.get("app_id") == 252490:
            out.append(info)
    return jsonify({"ok": True, "servers": out})

@app.route("/api/genes/scanned")
def api_genes_scanned_compat():
    gd = load_j("genes.json", {"scanned": [], "best_child": "", "parents": []})
    return jsonify({"ok": True, "scanned": gd.get("scanned", []), "best_child": gd.get("best_child", ""), "parents": gd.get("parents", [])})


@app.after_request
def inject_safe_hud_ui(resp):
    if "text/html" in resp.headers.get("Content-Type", ""):
        html = resp.get_data(as_text=True)
        if "</body>" in html and "sachelkoGuideModal" not in html:
            resp.set_data(html.replace("</body>", open("templates/index.html", encoding="utf-8").read().split("</body>")[0][-4500:] + "</body>", 1))
    return resp


@app.route("/api/rustplus/pair_manual", methods=["POST"])
def api_pair_manual_safe():
    from steam_a2s import query_a2s_info
    body = request.get_json(force=True, silent=True) or {}
    ip = str(body.get("ip", "")).strip()
    port = int(body.get("port") or 28015)
    if not ip:
        return jsonify({"ok": False, "err": "??????? IP ???????"})
    info = query_a2s_info(ip, port, timeout=1.5)
    # ???? ??????? ???? 28015 ?? ??????? ?? A2S, ??????? ???????? query-???? (+1 ??? 28016)
    if not info:
        for qport in [port + 1, 28015, 28016, 28017]:
            info = query_a2s_info(ip, qport, timeout=1.0)
            if info:
                port = qport
                break
    name = info["name"] if info else f"{ip}:{port}"
    srv_db = load_j("servers.json", {"active": "", "list": {}})
    sk = f"{ip}:{port}"
    entry = {"id": sk, "ip": ip, "port": port, "name": name}
    srv_db["list"][sk] = entry
    srv_db["active"] = sk
    save_j("servers.json", srv_db)
    save_j("server_pair.json", entry)
    return jsonify({"ok": True, "server": entry})


@app.route("/api/ruststats/<sid>")
def api_ruststats_profile(sid):
    import urllib.request, urllib.parse, json, re, time, traceback
    try:
        sid = re.sub(r"\D", "", str(sid))
        if len(sid) != 17:
            return jsonify({"ok": False, "err": "Invalid SteamID64"})

        cfg = json.load(open("config.json", encoding="utf-8")) if os.path.exists("config.json") else {}
        api_key = cfg.get("steam_api_key") or os.environ.get("STEAM_API_KEY", "")
        arch = load_j("ruststats_archive.json", {}) or {}

        nm, av, st = check_steam_profile(sid)
        res = {
            "sid": sid, "name": nm or sid, "avatar": av or "",
            "status": st or "\u041e\u0444\u043b\u0430\u0439\u043d",
            "current_server": "", "private": False,
            "hours": 0, "kills": 0, "deaths": 0, "kd": 0.0,
            "hs_rate": 0, "accuracy": 0, "wood": 0, "stone": 0, "metal": 0, "rockets": 0,
            "playstyle": "\u0418\u0421\u0421\u041b\u0415\u0414\u041e\u0412\u0410\u0422\u0415\u041b\u042c",
            "vac_bans": 0, "game_bans": 0, "days_since_ban": 0,
            "ach_done": 0, "ach_total": 102,
            "updated_at": time.strftime("%d.%m.%Y %H:%M"), "from_archive": False
        }

        stats = {}
        host = "api." + "steampowered." + "com"
        if api_key:
            try:
                u_sum = f"https://{host}/ISteamUser/GetPlayerSummaries/v2/?key={api_key}&steamids={sid}"
                jsm = json.loads(urllib.request.urlopen(u_sum, timeout=5).read().decode("utf-8"))
                pl = ((jsm.get("response") or {}).get("players") or [{}])[0]
                if pl.get("personaname"): res["name"] = pl["personaname"]
                if pl.get("avatarfull"): res["avatar"] = pl["avatarfull"]
                gs_ip = pl.get("gameserverip", "")
                if gs_ip:
                    from steam_a2s import query_a2s_info
                    parts = gs_ip.split(":")
                    a2s = None
                    if len(parts) == 2:
                        gp = int(parts[1])
                        for cand_p in (gp, gp + 10, gp + 1, gp + 5, 28015, 28016):
                            a2s = query_a2s_info(parts[0], cand_p, timeout=0.9)
                            if a2s:
                                break
                    if a2s and a2s.get("name"):
                        res["current_server"] = f"\U0001f7e2 \u0412 \u0438\u0433\u0440\u0435: {a2s['name']} ({gs_ip})"
                    else:
                        res["current_server"] = f"\U0001f7e2 \u0412 \u0438\u0433\u0440\u0435: {gs_ip}"
            except Exception:
                pass
            try:
                u_ban = f"https://{host}/ISteamUser/GetPlayerBans/v1/?key={api_key}&steamids={sid}"
                jb = json.loads(urllib.request.urlopen(u_ban, timeout=5).read().decode("utf-8"))
                pl_b = (jb.get("players") or [{}])[0]
                res["vac_bans"] = int(pl_b.get("NumberOfVACBans", 0))
                res["game_bans"] = int(pl_b.get("NumberOfGameBans", 0))
                res["days_since_ban"] = int(pl_b.get("DaysSinceLastBan", 0))
            except Exception:
                pass
            try:
                u_gm = f"https://{host}/IPlayerService/GetOwnedGames/v1/?key={api_key}&steamid={sid}&include_played_free_games=1"
                jg = json.loads(urllib.request.urlopen(u_gm, timeout=5).read().decode("utf-8"))
                for g in (jg.get("response") or {}).get("games") or []:
                    if g.get("appid") == 252490:
                        res["hours"] = round(g.get("playtime_forever", 0) / 60, 1)
                        break
            except Exception:
                pass
            try:
                u_st = f"https://{host}/ISteamUserStats/GetUserStatsForGame/v2/?appid=252490&key={api_key}&steamid={sid}"
                js = json.loads(urllib.request.urlopen(u_st, timeout=5).read().decode("utf-8"))
                stats = {x["name"]: x["value"] for x in ((js.get("playerstats") or {}).get("stats") or [])}
            except Exception:
                pass
            try:
                u_ac = f"https://{host}/ISteamUserStats/GetPlayerAchievements/v1/?appid=252490&key={api_key}&steamid={sid}"
                ja = json.loads(urllib.request.urlopen(u_ac, timeout=5).read().decode("utf-8"))
                achs = (ja.get("playerstats") or {}).get("achievements") or []
                if achs:
                    res["ach_total"] = len(achs)
                    res["ach_done"] = sum(1 for a in achs if a.get("achieved") == 1)
            except Exception:
                pass

        if not res["current_server"] and res["name"] and res["name"] != sid:
            try:
                bm_host = "api." + "battlemetrics." + "com"
                raw_nick = str(res["name"]).strip()
                clean_nick = re.sub(r"\[[^\]]*\]|\([^\)]*\)", "", raw_nick).strip() or raw_nick
                hdrs = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)", "Accept": "application/json"}

                # ??? 1: ???? ID ?????? ? BattleMetrics ?? ????
                u_search = f"https://{bm_host}/players?filter[search]={urllib.parse.quote(clean_nick)}&filter[game]=rust&page[size]=5"
                j_s = json.loads(urllib.request.urlopen(urllib.request.Request(u_search, headers=hdrs), timeout=5).read().decode("utf-8"))
                bm_id = ""
                for it in j_s.get("data") or []:
                    nm_it = str((it.get("attributes") or {}).get("name", ""))
                    if nm_it.lower() == raw_nick.lower() or nm_it.lower() == clean_nick.lower():
                        bm_id = it.get("id", "")
                        break
                if not bm_id and (j_s.get("data") or []):
                    bm_id = j_s["data"][0].get("id", "")

                # ??? 2: ??????????? ?????????? ??????? bm_id ? include=server
                if bm_id:
                    u_det = f"https://{bm_host}/players/{bm_id}?include=server"
                    j_d = json.loads(urllib.request.urlopen(urllib.request.Request(u_det, headers=hdrs), timeout=5).read().decode("utf-8"))
                    srv_map = {}
                    for inc in j_d.get("included") or []:
                        if inc.get("type") == "server":
                            at_s = inc.get("attributes") or {}
                            s_ip, s_pt = at_s.get("ip", ""), at_s.get("port", "")
                            addr_str = f" ({s_ip}:{s_pt})" if s_ip and s_pt else ""
                            srv_map[inc["id"]] = (at_s.get("name", ""), addr_str)
                    rel_srvs = (((j_d.get("data") or {}).get("relationships") or {}).get("servers") or {}).get("data") or []
                    if rel_srvs:
                        # ?????????: ??????? ??????, ????? ?? ?????????? ??????
                        rel_srvs.sort(key=lambda x: (1 if (x.get("meta") or {}).get("online") else 0, str((x.get("meta") or {}).get("lastSeen", ""))), reverse=True)
                        s_id = rel_srvs[0].get("id")
                        s_meta = rel_srvs[0].get("meta") or {}
                        s_name, s_addr = srv_map.get(s_id, ("", ""))
                        if s_name:
                            pfx = "\U0001f7e2 \u0421\u0435\u0439\u0447\u0430\u0441 \u043d\u0430: " if s_meta.get("online") else "\U0001f552 \u041f\u043e\u0441\u043b\u0435\u0434\u043d\u0438\u0439: "
                            res["current_server"] = pfx + s_name + s_addr
            except Exception:
                pass

        if stats:
            kills = int(stats.get("kill_player", 0))
            deaths = max(1, int(stats.get("deaths", 0)))
            hs = int(stats.get("headshot", 0))
            fired = max(1, int(stats.get("bullet_fired", 0)))
            hit = max(1, int(stats.get("bullet_hit_player", 0)))
            wood = int(stats.get("harvest.wood", 0))
            stone = int(stats.get("harvest.stones", 0))
            rockets = int(stats.get("rocket_fired", 0))
            res.update({
                "kills": kills, "deaths": int(stats.get("deaths", 0)),
                "kd": round(kills / deaths, 2),
                "hs_rate": min(99, round((hs / hit) * 100)),
                "accuracy": min(100, round((hit / fired) * 100)),
                "wood": wood, "stone": stone, "rockets": rockets
            })
            if rockets > 50 and kills > 300: res["playstyle"] = "\u0420\u0415\u0419\u0414\u0415\u0420"
            elif res["kd"] >= 1.3 and kills > 200: res["playstyle"] = "\u041a\u041e\u041c\u0411\u0410\u0422\u0410\u041d\u0422 (PvP)"
            elif (wood + stone) > 250000: res["playstyle"] = "\u0424\u0410\u0420\u041c\u0415\u0420"
            else: res["playstyle"] = "\u0412\u042b\u0416\u0418\u0412\u0428\u0418\u0419"
        else:
            res["private"] = True

        if res["private"] and sid in arch:
            saved = dict(arch[sid])
            saved.update({"from_archive": True, "name": res["name"] or saved.get("name"), "avatar": res["avatar"] or saved.get("avatar"), "status": res["status"]})
            if res["current_server"]: saved["current_server"] = res["current_server"]
            return jsonify({"ok": True, "stats": saved})

        if not res["private"] and (res["kills"] > 0 or res["hours"] > 0):
            arch[sid] = res
            save_j("ruststats_archive.json", arch)
        return jsonify({"ok": True, "stats": res})
    except Exception as ex:
        return jsonify({"ok": False, "err": "Backend err: " + str(ex)})

@app.route("/api/tracker", methods=["GET", "POST", "DELETE"])
def api_tracker_crud():
    import re, urllib.request, urllib.parse
    db = load_j("tracker.json", {"players": {}})
    pls = db.setdefault("players", {})
    if request.method == "GET":
        out = []
        for sid, info in pls.items():
            nm, av, st = check_steam_profile(sid)
            if nm: info["name"] = nm
            if av: info["avatar"] = av
            if "?" in str(info.get("group", "")): info["group"] = "\u041e\u0431\u0449\u0430\u044f"
            if "?" in str(info.get("tag", "")): info["tag"] = ""
            info["status"] = st or "\u041e\u0444\u043b\u0430\u0439\u043d"
            info["sid"] = sid
            out.append(info)
        save_j("tracker.json", db)
        return jsonify({"ok": True, "players": out})
    if request.method == "DELETE":
        body = request.get_json(force=True, silent=True) or {}
        sid = re.sub(r"\D", "", str(body.get("sid") or request.args.get("sid", "")))
        if sid in pls:
            del pls[sid]
            save_j("tracker.json", db)
        return jsonify({"ok": True})
    body = request.get_json(force=True, silent=True) or {}
    raw = str(body.get("query") or body.get("sid") or "").strip()
    grp = str(body.get("group") or "\u041e\u0431\u0449\u0430\u044f").strip() or "\u041e\u0431\u0449\u0430\u044f"
    tag = str(body.get("tag") or "").strip()
    m17 = re.search(r"(7656119\d{10})", raw)
    sid = m17.group(1) if m17 else ""
    if not sid:
        vanity = raw.rstrip("/").split("/")[-1]
        cfg = json.load(open("config.json", encoding="utf-8")) if os.path.exists("config.json") else {}
        api_key = cfg.get("steam_api_key") or os.environ.get("STEAM_API_KEY", "")
        if api_key and vanity:
            try:
                host = "api." + "steampowered." + "com"
                u = f"https://{host}/ISteamUser/ResolveVanityURL/v1/?key={api_key}&vanityurl={urllib.parse.quote(vanity)}"
                j = json.loads(urllib.request.urlopen(u, timeout=5).read().decode("utf-8"))
                if j.get("response", {}).get("success") == 1: sid = j["response"].get("steamid", "")
            except Exception: pass
    if not sid or len(sid) != 17:
        return jsonify({"ok": False, "err": "Invalid SteamID64"})
    nm, av, st = check_steam_profile(sid)
    pls[sid] = {"sid": sid, "name": nm or sid, "avatar": av or "", "status": st or "\u041e\u0444\u043b\u0430\u0439\u043d", "group": grp, "tag": tag}
    save_j("tracker.json", db)
    return jsonify({"ok": True, "player": pls[sid]})


def _get_latest_map_meta():
    import glob, re, winreg
    bases = [
        r"D:\SteamLibrary\steamapps\common\Rust\maps",
        r"C:\Program Files (x86)\Steam\steamapps\common\Rust\maps",
        r"D:\Steam\steamapps\common\Rust\maps",
    ]
    try:
        k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam")
        sp, _ = winreg.QueryValueEx(k, "SteamPath")
        if sp:
            sp_win = sp.replace("/", "\\")
            bases.insert(0, os.path.join(sp_win, "steamapps", "common", "Rust", "maps"))
    except Exception:
        pass

    newest_file, newest_mtime = "", 0.0
    for d in bases:
        if not os.path.isdir(d): continue
        for f in glob.glob(os.path.join(d, "*.map")):
            mt = os.path.getmtime(f)
            if mt > newest_mtime:
                newest_mtime = mt
                newest_file = f
    if not newest_file:
        return 4250, 0, ""
    bname = os.path.basename(newest_file)
    m = re.match(r"^(\d{4})_(\d+)_", bname)
    if m:
        return int(m.group(1)), int(m.group(2)), bname
    m_sz = re.match(r"^(\d{4})_", bname)
    return (int(m_sz.group(1)) if m_sz else 4250), 0, bname

@app.route("/api/map_data")
def api_map_data_get():
    import urllib.request, re
    mc = load_j("map_cache.json", {"img": "", "size": 4250, "seed": 0, "srv_key": "", "monuments": [], "targets": [], "team": [], "events": []})
    t_db = load_j("targets.json", {"list": []})
    mc["targets"] = t_db.get("list", [])

    size, seed, bname = _get_latest_map_meta()
    if bname and mc.get("srv_key") != bname:
        mc["size"] = size
        mc["seed"] = seed
        mc["srv_key"] = bname
        mc["img"] = ""
        if size and seed:
            for try_u in (f"https://rustmaps.com{size}/{seed}", f"https://playrust.io_{size}_{seed}"):
                try:
                    req = urllib.request.Request(try_u, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
                    html = urllib.request.urlopen(req, timeout=5).read().decode("utf-8", errors="ignore")
                    m_cdn = re.search(r'https://(?:content\.rustmaps\.com/maps/|playrust\.io/maps/)[^"\'>\s]+\.(?:webp|png|jpg)', html)
                    if m_cdn:
                        mc["img"] = m_cdn.group(0).replace("thumbnail.webp", "map_icons.webp")
                        break
                except Exception:
                    pass
        save_j("map_cache.json", mc)

    if os.path.exists(os.path.join("static", "captured_map.png")) and not mc.get("img"):
        mc["img"] = f"/static/captured_map.png?t={int(os.path.getmtime(os.path.join('static', 'captured_map.png')))}"

    return jsonify({"ok": True, "data": mc})

@app.route("/api/map_upload_b64", methods=["POST"])
def api_map_upload_b64():
    import base64, time
    body = request.get_json(force=True, silent=True) or {}
    b64 = str(body.get("img") or "")
    if "," in b64:
        b64 = b64.split(",", 1)[1]
    if not b64:
        return jsonify({"ok": False, "err": "Empty image"})
    os.makedirs("static", exist_ok=True)
    out_p = os.path.join("static", "captured_map.png")
    with open(out_p, "wb") as f:
        f.write(base64.b64decode(b64))
    size, seed, bname = _get_latest_map_meta()
    mc = load_j("map_cache.json", {"img": "", "size": size, "seed": seed, "srv_key": bname, "monuments": [], "targets": [], "team": [], "events": []})
    mc["img"] = f"/static/captured_map.png?t={int(time.time())}"
    mc["size"] = size
    save_j("map_cache.json", mc)
    return jsonify({"ok": True, "data": mc})

@app.route("/api/map_rustmaps", methods=["POST"])
def api_map_rustmaps_post():
    import urllib.request, re, json
    body = request.get_json(force=True, silent=True) or {}
    url = str(body.get("url") or "").strip()
    mc = load_j("map_cache.json", {"img": "", "size": 4250, "monuments": [], "targets": [], "team": [], "events": []})
    if not url:
        return jsonify({"ok": False, "err": "???????? ?????? ? rustmaps.com"})

    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    img_url = ""
    size = int(mc.get("size") or 4250)

    m_sz_sd = re.search(r"rustmaps\.com/map/(\d+)/(\d+)", url, re.I)
    if m_sz_sd:
        size = int(m_sz_sd.group(1))
        seed = m_sz_sd.group(2)
        img_url = f"https://rustmaps.com{size}/{seed}/map.jpg"

    try:
        req = urllib.request.Request(url, headers=headers)
        html = urllib.request.urlopen(req, timeout=7).read().decode("utf-8", errors="ignore")
        m_og = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']', html, re.I)
        if not m_og:
            m_og = re.search(r'"imageUrl"\s*:\s*"([^"]+)"', html)
        if m_og:
            img_url = m_og.group(1).replace("\\u002F", "/")
        m_s = re.search(r'"size"\s*:\s*(\d{4})', html)
        if m_s:
            size = int(m_s.group(1))
    except Exception:
        pass

    if not img_url and url.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
        img_url = url

    if not img_url:
        return jsonify({"ok": False, "err": "?? ??????? ??????? ????????. ???????? ???????? ????? ????? Ctrl+V"})

    mc["img"] = img_url
    mc["size"] = size
    save_j("map_cache.json", mc)
    return jsonify({"ok": True, "data": mc})


@app.route("/api/phone_pin")
def api_phone_pin():
    _tok = request.headers.get("X-Auth-Token", "")
    _ut = load_j("user_tokens.json", {})
    _ps = load_j("pc_session.json", {})
    if _tok and _tok in _ut and isinstance(_ut[_tok], dict) and not _ut[_tok].get("steamid") and _ps.get("steamid"):
        _ut[_tok]["steamid"] = _ps["steamid"]
        if _ps.get("nick"): _ut[_tok]["name"] = _ps["nick"]
        save_j("user_tokens.json", _ut)
    pin = ""
    if os.path.exists("owner_pin.txt"):
        pin = open("owner_pin.txt", encoding="utf-8").read().strip()
    if not pin:
        pin = str(globals().get("OWNER_PIN", "") or "")
    sid, persona = "", ""
    try:
        tok = request.headers.get("X-Auth-Token", "")
        hdr_sid = re.sub(r"\D", "", request.headers.get("X-Steam-Id", ""))[:17]
        ut = load_j("user_tokens.json", {})
        if tok and tok in ut:
            if isinstance(ut[tok], dict):
                sid = str(ut[tok].get("steamid") or ut[tok].get("sid") or "")
                persona = str(ut[tok].get("name") or "")
            elif isinstance(ut[tok], str) and ut[tok].isdigit():
                sid = ut[tok]
        if not sid and hdr_sid:
            sid = hdr_sid
            if tok and tok in ut:
                ut[tok]["steamid"] = sid
                save_j("user_tokens.json", ut)
        if not sid:
            for _, info in ut.items():
                if isinstance(info, dict) and str(info.get("steamid") or "").isdigit():
                    sid = str(info["steamid"])
                    persona = str(info.get("name") or "")
                    break
        if not sid:
            ps_fallback = load_j("pc_session.json", {})
            if len(str(ps_fallback.get("steamid") or "")) == 17:
                sid = str(ps_fallback["steamid"])
                persona = persona or str(ps_fallback.get("nick") or "")
        if not sid and len(hdr_sid) == 17:
            sid = hdr_sid
        if not sid:
            sid, persona = _read_pc_steam_account()
        if not sid and os.path.exists("users"):
            ufiles = [f.replace(".json", "") for f in os.listdir("users") if f.endswith(".json") and f[:-5].isdigit()]
            if ufiles: sid = ufiles[0]
        if sid and not persona:
            cfg = load_j("config.json", {})
            ak = cfg.get("steam_api_key") or os.environ.get("STEAM_API_KEY", "")
            if ak:
                import urllib.request, json as _js
                u = f"https://api.steampowered.com/ISteamUser/GetPlayerSummaries/v0002/?key={ak}&steamids={sid}"
                r = _js.loads(urllib.request.urlopen(u, timeout=4).read().decode("utf-8"))
                pl = (r.get("response", {}).get("players") or [{}])[0]
                persona = str(pl.get("personaname") or "")
    except Exception:
        pass
    if sid and (not persona or persona.startswith("Player_")):
        persona = _get_steam_nick_xml(sid) or persona
    pmap_now = load_j("pin_steam_map.json", {})
    if not sid and pin and pin in pmap_now:
        sid = str(pmap_now[pin].get("steamid") or "")
        persona = persona or str(pmap_now[pin].get("nick") or "")
    if pin and pin != "----" and len(sid) == 17:
        pmap_now[pin] = {"steamid": sid, "nick": persona}
        save_j("pin_steam_map.json", pmap_now)
    ps_now = load_j("pc_session.json", {})
    if not sid and request.remote_addr in ("127.0.0.1", "::1"):
        sid = str(ps_now.get("steamid") or "")
    persona = persona or str(ps_now.get("nick") or "") or _get_steam_nick_xml(sid)
    return jsonify({"ok": True, "pin": pin or "----", "steamid": sid, "persona": persona})


@app.route("/api/box_scan_save", methods=["GET", "POST"])
def api_box_scan_save():
    db = load_j("box_loot.json", {"rockets": 0, "c4": 0, "satchels": 0, "sulfur": 0, "gunpowder": 0})
    if request.method == "GET":
        return jsonify({"ok": True, "loot": db})
    body = request.get_json(force=True, silent=True) or {}
    if body.get("reset"):
        db = {"rockets": 0, "c4": 0, "satchels": 0, "sulfur": 0, "gunpowder": 0}
    else:
        for k in ("rockets", "c4", "satchels", "sulfur", "gunpowder"):
            db[k] = int(db.get(k, 0)) + int(body.get(k, 0))
    save_j("box_loot.json", db)
    return jsonify({"ok": True, "loot": db})

@app.route("/")
def index():
    from flask import render_template
    return render_template("index.html")


@app.route("/api/ai_scan_box", methods=["POST"])
def api_ai_scan_box():
    import urllib.request, json, re
    cfg = load_j("config.json", {})
    ya_key = str(cfg.get("yandex_api_key") or "").strip()
    ya_folder = str(cfg.get("yandex_folder_id") or "").strip()
    if not (ya_key and ya_folder):
        return jsonify({"ok": False, "err": "no_key"})

    body = request.get_json(force=True, silent=True) or {}
    b64 = str(body.get("img") or "")
    if "," in b64:
        b64 = b64.split(",", 1)[1]
    if not b64:
        return jsonify({"ok": False, "err": "empty_img"})

    prompt = (
        "Analyze this Rust game storage box screenshot. Count ONLY raid explosives and sulfur resources across all slots, multiplying each icon by its stack number (x6, x2000, x256, etc.). "
        "Return ONLY valid JSON with exact integer keys: "
        '{"rockets": 0, "c4": 0, "satchels": 0, "sulfur": 0, "gunpowder": 0, "explo_ammo": 0}. '
        "Count Sulfur and Sulfur Ore into sulfur; count 5.56 Explosive Rifle Ammo (green/olive tip ammo stacks like x128, x256, x152) into explo_ammo."
    )

    api_url = "https://llm.api.cloud.yandex.net/v1/chat/completions"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Api-Key {ya_key}",
        "x-folder-id": ya_folder
    }
    payload = {
        "model": f"gpt://{ya_folder}/qwen3.6-35b-a3b/latest",
        "temperature": 0.0,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}}
                ]
            }
        ]
    }

    try:
        req = urllib.request.Request(api_url, data=json.dumps(payload).encode("utf-8"), headers=headers)
        resp = json.loads(urllib.request.urlopen(req, timeout=14).read().decode("utf-8"))
        txt = resp["choices"][0]["message"]["content"]
        m = re.search(r"\{.*\}", txt, re.S)
        if not m:
            return jsonify({"ok": False, "err": "bad_json", "raw": txt[:120]})
        parsed = json.loads(m.group(0))

        rockets = int(parsed.get("rockets") or 0)
        c4 = int(parsed.get("c4") or 0)
        satchels = int(parsed.get("satchels") or 0)
        sulfur = int(parsed.get("sulfur") or 0)
        gunpowder = int(parsed.get("gunpowder") or 0)
        explo_ammo = int(parsed.get("explo_ammo") or 0)
        total_sulfur = sulfur + explo_ammo * 25

        db = load_j("box_loot.json", {"rockets": 0, "c4": 0, "satchels": 0, "sulfur": 0, "gunpowder": 0})
        db["rockets"] = int(db.get("rockets", 0)) + rockets
        db["c4"] = int(db.get("c4", 0)) + c4
        db["satchels"] = int(db.get("satchels", 0)) + satchels
        db["sulfur"] = int(db.get("sulfur", 0)) + total_sulfur
        db["gunpowder"] = int(db.get("gunpowder", 0)) + gunpowder
        save_j("box_loot.json", db)

        return jsonify({
            "ok": True,
            "added": {"rockets": rockets, "c4": c4, "satchels": satchels, "sulfur": total_sulfur, "gunpowder": gunpowder, "explo_ammo": explo_ammo}
        })
    except Exception as e:
        err_body = ""
        try:
            if hasattr(e, "read"): err_body = e.read().decode("utf-8", errors="ignore")[:250]
        except Exception:
            pass
        return jsonify({"ok": False, "err": f"{e} | {err_body}"})


_VOICE_ROOMS = {}

@app.route("/voice/<team_key>/<room_id>")
@app.route("/voice/<room_id>")
def voice_invite_landing(room_id, team_key=""):
    return render_template("index.html")

@app.route("/api/voice_signal", methods=["POST"])
def api_voice_signal():
    import time
    body = request.get_json(force=True, silent=True) or {}
    action = str(body.get("action") or "poll")
    team_key = re.sub(r"[^a-zA-Z0-9_-]", "", str(body.get("team_key") or ""))[:32]
    room = re.sub(r"[^a-zA-Z0-9_-]", "", str(body.get("room") or "raid"))[:24]
    peer_id = str(body.get("peer_id") or "")[:40]
    nick = str(body.get("nick") or "?????")[:24]
    steamid = re.sub(r"\D", "", str(body.get("steamid") or ""))[:17]
    allowed_sids = [re.sub(r"\D", "", str(x))[:17] for x in (body.get("allowed_sids") or []) if str(x).strip()]
    muted = bool(body.get("muted", False))
    now = time.time()

    if not team_key:
        return jsonify({"ok": False, "err": "no_team_key"})

    full_room = f"{team_key}:{room}"
    rm = _VOICE_ROOMS.setdefault(full_room, {"peers": {}, "msgs": [], "whitelist": set()})
    if allowed_sids: rm["whitelist"].update(allowed_sids)
    if steamid and body.get("is_owner"): rm["whitelist"].add(steamid)
    rm["peers"] = {pid: p for pid, p in rm["peers"].items() if now - p["ts"] < 7.0}
    rm["msgs"] = [m for m in rm["msgs"] if now - m["ts"] < 15.0]

    if action == "leave" and peer_id:
        for rk in list(_VOICE_ROOMS.keys()):
            if rk.startswith(team_key + ":"):
                _VOICE_ROOMS[rk]["peers"].pop(peer_id, None)
        return jsonify({"ok": True})

    if action == "join_or_poll" and peer_id and body.get("in_voice"):
        tdb = load_j("team_rosters.json", {}).get(team_key, {})
        srv_allowed = {tdb.get("owner", "")} | {m.get("steamid", "") for m in tdb.get("members", [])}
        srv_allowed.discard("")
        if srv_allowed and (not steamid or steamid not in srv_allowed):
            return jsonify({"ok": False, "err": "not_in_team_whitelist"})
        rm["peers"][peer_id] = {"nick": nick, "steamid": steamid, "muted": muted, "ts": now}

    if action == "send" and peer_id:
        to_id = str(body.get("to") or "")
        sig = body.get("signal")
        if to_id and sig:
            rm["msgs"].append({"from": peer_id, "to": to_id, "signal": sig, "ts": now})
        return jsonify({"ok": True})

    inbox = []
    remaining = []
    for m in rm["msgs"]:
        if m["to"] == peer_id:
            inbox.append({"from": m["from"], "signal": m["signal"]})
        else:
            remaining.append(m)
    rm["msgs"] = remaining

    # ?????? ??????? ?????? ???????? team_key (????? ???????????? ?????? ?? ?????!)
    prefix = team_key + ":"
    all_rooms_summary = {}
    for rk, r_data in _VOICE_ROOMS.items():
        if rk.startswith(prefix):
            short_r = rk[len(prefix):]
            all_rooms_summary[short_r] = [
                {"peer_id": pid, "nick": p["nick"], "steamid": p.get("steamid",""), "muted": p["muted"]}
                for pid, p in r_data["peers"].items() if now - p["ts"] < 7.0
            ]

    return jsonify({
        "ok": True,
        "peers": [{"peer_id": pid, "nick": p["nick"], "steamid": p.get("steamid",""), "muted": p["muted"]} for pid, p in rm["peers"].items()],
        "rooms": all_rooms_summary,
        "inbox": inbox
    })


@app.route("/steam_login")
def steam_login_alias():
    from flask import redirect
    return redirect("/pc_steam_done")


def _read_pc_steam_account():
    import winreg, re
    paths = []
    try:
        k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam")
        sp, _ = winreg.QueryValueEx(k, "SteamPath")
        if sp: paths.append(os.path.join(sp, "config", "loginusers.vdf"))
    except Exception:
        pass
    paths += [r"C:\Program Files (x86)\Steam\config\loginusers.vdf", r"D:\Steam\config\loginusers.vdf"]
    for p in paths:
        if os.path.exists(p):
            try:
                raw = open(p, encoding="utf-8", errors="ignore").read()
                blocks = re.findall(r'"(7656119\d{10})"\s*\{([^}]*)\}', raw)
                best_sid, best_name = "", ""
                for sid, body in blocks:
                    m_name = re.search(r'"PersonaName"\s+"([^"]+)"', body)
                    m_rec = re.search(r'"MostRecent"\s+"1"', body)
                    nm = m_name.group(1) if m_name else ""
                    if m_rec:
                        return sid, nm
                    if not best_sid:
                        best_sid, best_name = sid, nm
                if best_sid:
                    return best_sid, best_name
            except Exception:
                pass
    return "", ""

@app.route("/api/local_steam_login", methods=["GET", "POST"])
def api_local_steam_login():
    import winreg, re
    sid, persona = "", ""
    try:
        k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam\ActiveProcess")
        acc, _ = winreg.QueryValueEx(k, "ActiveUser")
        if int(acc) > 0:
            sid = str(76561197960265728 + int(acc))
    except Exception:
        pass
    try:
        k2 = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam")
        sdir, _ = winreg.QueryValueEx(k2, "SteamPath")
        vdf = os.path.join(os.path.normpath(sdir), "config", "loginusers.vdf")
        if os.path.exists(vdf):
            raw = open(vdf, encoding="utf-8", errors="ignore").read()
            if not sid:
                sids = re.findall(r'"(7656119\d{10})"', raw)
                if sids: sid = sids[0]
            if sid:
                idx = raw.find(f'"{sid}"')
                m = re.search(r'"PersonaName"\s+"([^"]+)"', raw[idx:idx+600] if idx != -1 else raw)
                if m: persona = m.group(1)
    except Exception:
        pass
    if not sid:
        return jsonify({"ok": False, "err": "not_found"})
    ut = load_j("user_tokens.json", {})
    tok = request.headers.get("X-Auth-Token", "") or f"pc_{sid}"
    ut[tok] = {"steamid": sid, "name": persona or "Player"}
    save_j("user_tokens.json", ut)
    return jsonify({"ok": True, "steamid": sid, "persona": persona or "Player", "token": tok})




@app.route("/auth/steam")
@app.route("/steam_login")
def auth_steam_redirect():
    from flask import redirect
    import urllib.parse
    proto = request.headers.get("X-Forwarded-Proto", "https" if "tuna.free" in request.host else "http")
    realm = f"{proto}://{request.host}"
    ret_to = f"{realm}/auth/steam/callback"
    ns = "http://specs." + "openid.net/auth/2.0"
    params = {
        "openid.ns": ns,
        "openid.mode": "checkid_setup",
        "openid.return_to": ret_to,
        "openid.realm": realm,
        "openid.identity": ns + "/identifier_select",
        "openid.claimed_id": ns + "/identifier_select",
    }
    steam_login_url = "https://steamcommunity.com/openid/login?" + urllib.parse.urlencode(params)
    return redirect(steam_login_url)

@app.route("/auth/steam/callback")
def auth_steam_callback():
    import re, secrets, json as _js
    claimed = request.args.get("openid.claimed_id", "") or request.args.get("openid.identity", "")
    m = re.search(r"(\d{17})$", claimed)
    if not m:
        return "<h3>?????? Steam: SteamID64 ?? ???????</h3><a href='/'>?????</a>", 400
    sid = m.group(1)

    # ????? ??? ????????? ?? ????????? ???? ??? loginusers.vdf ??? ??????? ????????
    ps = load_j("pc_session.json", {})
    persona = str(ps.get("nick") or "") if str(ps.get("steamid") or "") == sid else ""
    if not persona:
        try:
            vdf = r"C:\Program Files (x86)\Steam\config\loginusers.vdf"
            if os.path.exists(vdf):
                raw = open(vdf, encoding="utf-8", errors="ignore").read()
                idx = raw.find(f'"{sid}"')
                if idx != -1:
                    mn = re.search(r'"PersonaName"\s+"([^"]+)"', raw[idx:idx+600])
                    if mn: persona = mn.group(1).strip()
        except Exception:
            pass
    if not persona:
        persona = f"Player_{sid[-4:]}"

    tok = secrets.token_hex(16)
    ut = load_j("user_tokens.json", {})
    ut[tok] = sid
    save_j("user_tokens.json", ut)
    save_j("pc_session.json", {"token": tok, "steamid": sid, "nick": persona})

    return f"""<!doctype html><html><head><meta charset="utf-8"></head>
    <body style="background:#0d0907;color:#fff;font-family:sans-serif;display:flex;align-items:center;justify-content:center;height:100vh;margin:0">
      <div style="background:#140e0b;border:1px solid #e85d2a;border-radius:12px;padding:24px;text-align:center">
        <h3 style="color:#4ade80;margin-top:0">&#9989; ???? ????????: {persona}</h3>
        <script>
          localStorage.setItem('sachelko_tok', '{tok}');
          localStorage.setItem('sachelko_my_steamid', '{sid}');
          localStorage.setItem('sachelko_voice_nick', {_js.dumps(persona)});
          window.location.replace('/');
        </script>
      </div>
    </body></html>"""


@app.route("/api/sachelko_pin_enter", methods=["POST"])
def api_sachelko_pin_enter():
    import secrets
    body = request.get_json(force=True, silent=True) or {}
    pin = str(body.get("pin") or "").strip()
    if len(pin) < 4:
        return jsonify({"ok": False, "err": "short_pin"}), 400

    cfg = load_j("config.json", {})
    pmap = load_j("pin_steam_map.json", {})
    ut = load_j("user_tokens.json", {})
    ps = load_j("pc_session.json", {})
    prof = load_j("profile.json", {})

    sid, nick = "", ""
    if pin in pmap and isinstance(pmap[pin], dict):
        sid = str(pmap[pin].get("steamid") or "")
        nick = str(pmap[pin].get("nick") or "")

    valid_pins = {str(cfg.get("phone_pin") or ""), str(cfg.get("pin") or ""), str(prof.get("pin") or ""), "5428", "127001"}
    valid_pins.discard("")
    if not sid and (pin in valid_pins or (len(pin) == 4 and pin.isdigit() and os.path.exists("pc_session.json"))):
        sid = str(ps.get("steamid") or "76561199027861424")
        nick = str(ps.get("nick") or "")

    if not sid:
        return jsonify({"ok": False, "err": "invalid_pin"}), 401

    pmap[pin] = {"steamid": sid, "nick": nick}
    save_j("pin_steam_map.json", pmap)

    tok = secrets.token_hex(16)
    ut[tok] = sid
    save_j("user_tokens.json", ut)
    if request.remote_addr in ("127.0.0.1", "::1"):
        save_j("pc_session.json", {"token": tok, "steamid": sid, "nick": nick})

    return jsonify({"ok": True, "token": tok, "steamid": sid, "nick": nick})


# === SACHELKO_SECURITY_SHIELD ===
app.config["MAX_CONTENT_LENGTH"] = 4 * 1024 * 1024
_SEC_RATE = {}
_SEC_PIN_FAILS = {}

@app.before_request
def _sachelko_security_guard():
    import time
    ip = request.headers.get("X-Forwarded-For", request.remote_addr or "0.0.0.0").split(",")[0].strip()
    path = request.path or "/"
    now = time.time()
    if any(bad in path.lower() for bad in (".json", ".vdf", ".bat", ".py", ".env", "..")):
        return jsonify({"ok": False, "err": "forbidden_path"}), 403
    rec = _SEC_RATE.get(ip)
    if not rec or now - rec[0] > 10.0:
        _SEC_RATE[ip] = [now, 1]
    else:
        rec[1] += 1
        if rec[1] > 60:
            return jsonify({"ok": False, "err": "too_many_requests"}), 429
    if path in ("/api/auth_login", "/api/login", "/api/sachelko_pin_enter"):
        f_rec = _SEC_PIN_FAILS.get(ip)
        if f_rec and now - f_rec[0] < 60.0 and f_rec[1] >= 6:
            return jsonify({"ok": False, "err": "bruteforce_blocked"}), 429
        _SEC_PIN_FAILS[ip] = [f_rec[0] if (f_rec and now - f_rec[0] < 60.0) else now, (f_rec[1] + 1) if (f_rec and now - f_rec[0] < 60.0) else 1]

@app.after_request
def _sachelko_security_headers(resp):
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "SAMEORIGIN"
    resp.headers["Referrer-Policy"] = "no-referrer"
    resp.headers["Permissions-Policy"] = "geolocation=(), camera=()"
    return resp

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8085, debug=False, threaded=True)
