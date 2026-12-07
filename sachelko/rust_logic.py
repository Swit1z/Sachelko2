import threading as _thr
_JSON_LOCK = _thr.RLock()
import os
import io
import json
import asyncio
import threading
import logging
import urllib.request
import xml.etree.ElementTree as ET
from itertools import combinations
from PIL import Image, ImageDraw
from rustplus import RustSocket, ServerDetails
from rustplus.identification import RelayEndpoint

import contextvars
import contextvars
logging.getLogger("rustplus.py").setLevel(logging.CRITICAL)
RUST_LOCK = threading.Lock()
OWNER_SID = "76561199027861424"
USER_CTX = contextvars.ContextVar("user_sid", default=OWNER_SID)
USER_SCOPED = {"servers.json", "server_pair.json", "smart.json", "intel.json", "stash.json", "genes.json", "alarms.json", "mute.json", "rustplus.config.json"}

def set_user_ctx(uid):
    USER_CTX.set(str(uid or ""))

def get_user_ctx():
    return USER_CTX.get()

def resolve_user_path(path):
    bn = os.path.basename(path)
    uid = USER_CTX.get()
    is_scoped = (bn in USER_SCOPED) or bn.startswith("live_") or bn.startswith("map_meta_") or bn.startswith("map_")
    if not is_scoped:
        return path
    if uid == OWNER_SID:
        return path
    if not uid or not uid.isdigit():
        raise PermissionError("auth_required")
    udir = os.path.join("users", uid)
    os.makedirs(udir, exist_ok=True)
    return os.path.join(udir, bn)

def load_j(path, default):
    try:
        rpath = resolve_user_path(path)
        with open(rpath, "r", encoding="utf-8-sig") as f:
            return json.load(f)
    except PermissionError:
        raise
    except Exception:
        return default

def save_j(path, data):
    with _JSON_LOCK:
        rpath = resolve_user_path(path)
        tmp = rpath + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        os.replace(tmp, rpath)

def get_active_server():
    srv_db = load_j("servers.json", {"active": "", "list": {}})
    act = srv_db.get("active", "")
    if act and act in srv_db.get("list", {}):
        return srv_db["list"][act]
    sp = load_j("server_pair.json", {})
    if sp:
        sid = str(sp.get("id") or "default")
        srv_db["list"][sid] = sp
        srv_db["active"] = sid
        save_j("servers.json", srv_db)
    return sp

def make_sock():
    uid = USER_CTX.get()
    cfg = load_j("rustplus.config.json", {})
    tok = cfg.get("rustplus_auth_token", "")
    sp = get_active_server()
    if not sp:
        raise RuntimeError("Bind server in Rust+ first (Esc -> Rust+ -> Pair)")
    rid = sp.get("id") or ""
    pid = int(sp.get("playerId") or uid or 0)
    ptok = int(sp.get("playerToken") or 0)
    if sp.get("ip") and sp.get("port"):
        return RustSocket(ServerDetails(str(sp["ip"]), int(sp["port"]), pid, ptok))
    if not tok:
        raise RuntimeError("Connect Rust+ account first")
    return RustSocket(ServerDetails(RelayEndpoint(rid, tok), pid, ptok))


def run_coro(coro):
    with RUST_LOCK:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(coro)
        finally:
            pending = asyncio.all_tasks(loop)
            for t in pending:
                t.cancel()
            if pending:
                loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
            loop.close()


def get_fallback_online():
    try:
        req = urllib.request.Request(
            "https://battlemetrics.com[search]=GGRust%20%231&page[size]=3",
            headers={"User-Agent": "Mozilla/5.0"}
        )
        with urllib.request.urlopen(req, timeout=5) as r:
            data = json.loads(r.read().decode("utf-8"))
        for item in data.get("data", []):
            attr = item.get("attributes", {})
            if "GGRust #1" in attr.get("name", "") or "80.242.59.104" in str(attr.get("ip", "")):
                return {
                    "players": int(attr.get("players", 0)),
                    "max": int(attr.get("maxPlayers", 800)),
                    "size": int(attr.get("details", {}).get("mapSize", 4000) or 4000),
                    "status": attr.get("status", "online")
                }
    except Exception:
        pass
    return None
def get_grid(x, y, msize):
    msize = int(msize or 4000)
    cell = 146.3
    col = max(0, int((x or 0) // cell))
    row = max(0, int((msize - (y or 0)) // cell))
    letters = ""
    c = col
    while True:
        letters = chr(65 + (c % 26)) + letters
        c = c // 26 - 1
        if c < 0:
            break
    return f"{letters}{row}"

GENE_WEIGHTS = {"G": 0.6, "Y": 0.6, "H": 0.6, "W": 1.0, "X": 1.0}

def cross_parents(parents):
    slot_choices = []
    for i in range(6):
        scores = {}
        for p in parents:
            ch = p[i]
            scores[ch] = scores.get(ch, 0.0) + GENE_WEIGHTS.get(ch, 0.6)
        max_w = max(scores.values())
        winners = [k for k, v in scores.items() if abs(v - max_w) < 1e-6]
        prob = 1.0 / len(winners)
        slot_choices.append([(w, prob) for w in winners])

    outcomes = {}
    def backtrack(idx, cur, pr):
        if idx == 6:
            outcomes[cur] = outcomes.get(cur, 0.0) + pr
            return
        for ch, p in slot_choices[idx]:
            backtrack(idx + 1, cur + ch, pr * p)
    backtrack(0, "", 1.0)
    return sorted(outcomes.items(), key=lambda x: (-x[1], x[0]))

def score_against_target(gene, target):
    t_cnt = {c: target.count(c) for c in set(target)}
    g_cnt = {c: gene.count(c) for c in set(gene)}
    matched = sum(min(t_cnt.get(c, 0), g_cnt.get(c, 0)) for c in t_cnt)
    reds = sum(1 for c in gene if c in "WX")
    return matched * 10 - reds * 3

def is_target_match(gene, target):
    return sorted(gene) == sorted(target)

def make_grid_array(center_gene, parents):
    grid = [""] * 9
    grid[4] = center_gene
    ring = (1, 3, 5, 7, 0, 2, 6, 8)
    for idx, p in enumerate(parents[:8]):
        grid[ring[idx]] = p
    return grid
def solve_rustbreeder_api(pool_raw, target_raw):
    target = "".join(c for c in target_raw.upper() if c in "GYHWX")
    if len(target) != 6: target = "GGGYYY"
    unique_pool = []
    for raw in pool_raw:
        clean = "".join(c for c in raw.upper() if c in "GYHWX")
        if len(clean) == 6 and clean not in unique_pool: unique_pool.append(clean)
    if not unique_pool:
        return {"status": "empty", "msg": "Добавьте хотя бы 2 разных куста (по 6 букв: G, Y, H, W, X)."}

    for g in unique_pool:
        if is_target_match(g, target):
            return {"status": "ready", "msg": f"У вас уже есть идеальный клон {g}!", "steps": [{"title": "Клонирование", "result": g, "chance": 100, "grid": make_grid_array(g, [g]*8)}]}

    best_direct, gen1_hybrids = [], {}
    max_r = min(5, len(unique_pool))
    for r in range(2, max_r + 1):
        for comb in combinations(unique_pool, r):
            for out_g, prob in cross_parents(comb):
                if is_target_match(out_g, target): best_direct.append((prob, r, comb, out_g))
                elif score_against_target(out_g, target) >= 45 and prob >= 0.25:
                    if out_g not in gen1_hybrids or prob > gen1_hybrids[out_g][0]: gen1_hybrids[out_g] = (prob, comb)

    if best_direct:
        best_direct.sort(key=lambda x: (-x[0], x[1]))
        prob, _, comb, out_g = best_direct[0]
        return {"status": "direct", "msg": f"Рецепт за 1 поколение! Итог: {out_g} ({int(round(prob*100))}%)", "steps": [{"title": out_g, "result": out_g, "chance": int(round(prob*100)), "grid": make_grid_array(unique_pool[0], comb)}]}

    top_hybrids = sorted(gen1_hybrids.items(), key=lambda x: (-score_against_target(x[0], target), -x[1][0]))[:10]
    best_two_step = []
    for hyb_g, (p1, comb1) in top_hybrids:
        ext_pool = list(dict.fromkeys(unique_pool + [hyb_g]))
        for r in range(2, min(5, len(ext_pool)) + 1):
            for comb2 in combinations(ext_pool, r):
                if hyb_g not in comb2: continue
                for out_g, p2 in cross_parents(comb2):
                    if is_target_match(out_g, target): best_two_step.append((p1 * p2, hyb_g, p1, comb1, out_g, p2, comb2))

    if best_two_step:
        best_two_step.sort(key=lambda x: -x[0])
        _, hyb_g, p1, comb1, out_g, p2, comb2 = best_two_step[0]
        return {"status": "two_step", "msg": f"Рецепт в 2 поколения:\n1) Гибрид {hyb_g} ({int(round(p1*100))}%) из: {', '.join(comb1)}\n2) Финал {out_g} ({int(round(p2*100))}%):", "steps": [{"title": out_g, "result": out_g, "chance": int(round(p2*100)), "grid": make_grid_array(unique_pool[0], comb2)}]}

    best_partial, best_sc = None, -999
    for r in range(2, max_r + 1):
        for comb in combinations(unique_pool, r):
            for out_g, prob in cross_parents(comb):
                sc = score_against_target(out_g, target)
                if sc > best_sc or (sc == best_sc and best_partial and prob > best_partial[0]): best_sc, best_partial = sc, (prob, comb, out_g)

    if best_partial:
        prob, comb, out_g = best_partial
        return {"status": "partial", "msg": f"Лучший промежуточный вариант сейчас — {out_g} ({int(round(prob*100))}%):", "steps": [{"title": out_g, "result": out_g, "chance": int(round(prob*100)), "grid": make_grid_array(unique_pool[0], comb)}]}
    return {"status": "empty", "msg": "Недостаточно данных для расчета."}

def check_steam_profile(sid):
    sid = str(sid).strip()
    base = 'https://steamcommunity.' + 'com/' + 'profiles/' + sid
    hdrs = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)', 'Accept-Language': 'en-US,en;q=0.9'}
    try:
        req = urllib.request.Request(base + '?xml=1', headers=hdrs)
        with urllib.request.urlopen(req, timeout=5) as r:
            root = ET.fromstring(r.read())
        name = root.findtext('steamID')
        state = root.findtext('onlineState')
        if name and state:
            msg = (root.findtext('stateMessage') or '').replace('<br/>', ' ').replace('<br>', ' ').strip()
            if state == 'in-game': return name, 'ingame', '\U0001f3ae \u0412 \u0418\u0413\u0420\u0415 (' + msg + ')'
            if state == 'online': return name, 'online', '\U0001f7e2 \u0412 \u0441\u0435\u0442\u0438 Steam'
            return name, 'offline', '\u26ab \u041e\u0444\u0444\u043b\u0430\u0439\u043d (' + (msg or '\u043d\u0435 \u0432 \u0441\u0435\u0442\u0438') + ')'
    except Exception:
        pass
    try:
        req = urllib.request.Request(base, headers=hdrs)
        with urllib.request.urlopen(req, timeout=5) as r:
            html = r.read().decode('utf-8', errors='ignore')
        m = re.search(r'<title>.*?Steam Community\s*::\s*(.+?)</title>', html, re.S)
        if m and m.group(1).strip() != 'Error':
            return m.group(1).strip(), 'err', '\U0001f512 \u041f\u0440\u043e\u0444\u0438\u043b\u044c \u0441\u043a\u0440\u044b\u0442'
    except Exception:
        pass
    return sid, 'err', '\u26a0\ufe0f \u041f\u0440\u043e\u0444\u0438\u043b\u044c \u0441\u043a\u0440\u044b\u0442'

async def generate_map_bytes():
    s = make_sock(); await asyncio.wait_for(s.connect(), timeout=7.0)
    info = await s.get_info(); msize = int(getattr(info, "size", None) or 4000)
    rmap = await s.get_map(add_icons=True, add_events=True, add_vending_machines=False)
    tm = await s.get_team_info(); markers = await s.get_markers()
    await s.disconnect()

    if isinstance(rmap, Image.Image): img = rmap.convert("RGB")
    elif getattr(rmap, "jpg_image", None): img = rmap.jpg_image.convert("RGB")
    elif isinstance(rmap, bytes): img = Image.open(io.BytesIO(rmap)).convert("RGB")
    else:
        img = Image.new("RGB", (900, 900), (24, 32, 38))
        d_bg = ImageDraw.Draw(img); cells = max(1, int(msize // 146.3)); step = 900 / cells
        for i in range(cells + 1):
            pos = int(i * step)
            d_bg.line([(pos, 0), (pos, 900)], fill=(45, 58, 68), width=1); d_bg.line([(0, pos), (900, pos)], fill=(45, 58, 68), width=1)

    w, h = img.size; draw = ImageDraw.Draw(img)
    def to_px(x, y):
        x, y = float(x or 0), float(y or 0)
        if x < 0 or y < 0: x, y = x + msize / 2, y + msize / 2
        return max(15, min(w - 15, int((x / msize) * w))), max(15, min(h - 15, int(h - (y / msize) * h)))

    for m in (tm.members if hasattr(tm, "members") and isinstance(tm.members, list) else []):
        mx, my = to_px(getattr(m, "x", 0), getattr(m, "y", 0))
        draw.ellipse((mx - 10, my - 10, mx + 10, my + 10), fill=(0, 255, 80) if getattr(m, "is_online", False) else (160, 160, 160), outline=(0, 0, 0), width=3)
        draw.text((mx + 14, my - 8), f"{getattr(m, 'name', 'Player')[:12]} [{get_grid(getattr(m, 'x', 0), getattr(m, 'y', 0), msize)}]", fill=(255, 255, 255))

    for mk in (markers if isinstance(markers, list) else []):
        t = getattr(mk.type, "name", str(mk.type))
        if t in ("CH47", "CargoShip", "Crate", "PatrolHelicopter", "Explosion", "Player"):
            ex, ey = to_px(mk.x, mk.y)
            draw.ellipse((ex - 11, ey - 11, ex + 11, ey + 11), fill=(0, 220, 255) if t == "Player" else (255, 50, 50), outline=(255, 255, 0), width=2)
            draw.text((ex + 14, ey - 8), f"{t} [{get_grid(mk.x, mk.y, msize)}]", fill=(255, 230, 0))

    buf = io.BytesIO(); img.save(buf, format="JPEG", quality=88); return buf.getvalue()
