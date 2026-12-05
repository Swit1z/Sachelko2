import os, json, asyncio, socket, http.client
from datetime import datetime, timezone
from flask import Flask, request, jsonify, Response
from rustplus import RustSocket, ServerDetails
from rustplus.identification import RelayEndpoint

app = Flask(__name__)

def load_j(path, default):
    try:
        with open(path, "r", encoding="utf-8-sig") as f:
            return json.load(f)
    except Exception:
        return default

def save_j(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def make_sock():
    cfg = load_j("rustplus.config.json", {})
    tok = cfg.get("rustplus_auth_token", "")
    sp = load_j("server_pair.json", {})
    rid = (sp.get("id") or "53934f02-212c-492e-bc1b-013d0ec421c6")
    pid = int(sp.get("playerId", 76561199027861424))
    ptok = int(sp.get("playerToken", -812450723))
    return RustSocket(ServerDetails(RelayEndpoint(rid, tok), pid, ptok))

def get_grid(x, y, msize):
    cell = 146.3
    col = max(0, int(x // cell))
    row = max(0, int((msize - y) // cell))
    letters = ""
    c = col
    while True:
        letters = chr(65 + (c % 26)) + letters
        c = c // 26 - 1
        if c < 0: break
    return f"{letters}{row}"

def run_coro(coro):
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()

ALIASES = {
    "шмлг": "ammo.rocket.mlrs", "млрс": "ammo.rocket.mlrs",
    "сомги": "smg.2", "смг": "smg.2", "калаш": "rifle.ak", "ак": "rifle.ak",
    "берда": "rifle.semiauto", "пешка": "pistol.semiauto", "болт": "rifle.bolt",
    "лрка": "rifle.lr300", "дб": "shotgun.double", "сишка": "explosive.timed",
    "с4": "explosive.timed", "сачель": "explosive.satchel", "разрыв": "ammo.rifle.explosive",
    "гаражка": "wall.frame.garagedoor", "шкаф": "cupboard.tool", "турель": "autoturret",
    "самка": "samsite", "бур": "jackhammer", "шестерня": "gears", "микруха": "techparts",
    "шприц": "syringe.medical", "хазмат": "hazmatsuit", "аккум": "large.rechargable.battery",
    "ветряк": "generator.wind.scrap"
}

BOX_MAP = {
    1248356124: "c4", -742865266: "rocket", -1841918730: "satchel",
    -1321651331: "explo", -1581843485: "sulfur", -1157596551: "sulfur_ore",
    -265876753: "gunpowder", 69511070: "metal", 317398316: "hqm", -932201673: "scrap"
}

import base64

ICON_PNG_B64 = "iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAAARUlEQVR4nO3BMQEAAADCoPVPbQ0PoAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAHgZ8AAB9J2s4wAAAABJRU5ErkJggg=="

import re

def auto_sync_game_items():
    libs = (r"C:\Program Files (x86)\Steam", r"C:\Steam", r"D:\Steam", r"D:\SteamLibrary", r"E:\SteamLibrary")
    items_dir = None
    for b in libs:
        c = os.path.join(b, "steamapps", "common", "Rust", "Bundles", "items")
        if os.path.isdir(c):
            items_dir = c
            break
    if not items_dir:
        return
    db = load_j("items.json", {})
    changed = False
    for fn in os.listdir(items_dir):
        if not fn.endswith(".json"): continue
        sn = fn.replace(".json", "")
        if sn in db: continue
        try:
            it = load_j(os.path.join(items_dir, fn), {})
            nm = str(it.get("Name") or sn).strip()
            db.__setitem__(sn, {
                "name": nm, "en": nm, "cat": str(it.get("Category") or "Разное"),
                "stack": str(it.get("stackable") or "1"),
                "desc": str(it.get("Description") or f"Предмет Rust: {nm}."),
                "craft": "См. в игре / верстак", "recycle": "Переработчик на РТ", "raid": "—"
            })
            changed = True
        except Exception:
            pass
    if changed:
        save_j("items.json", db)

try:
    auto_sync_game_items()
except Exception:
    pass

@app.route("/api/version")
def api_version():
    try:
        mt = str(int(os.path.getmtime(__file__)))
    except Exception:
        mt = "1"
    return jsonify({"ver": mt})
@app.route("/icon.png")
def icon_png():
    return Response(base64.b64decode(ICON_PNG_B64), mimetype="image/png")

@app.route("/sw.js")
def service_worker():
    js = "self.addEventListener('install', e => e.waitUntil(caches.open('rusthub-v1').then(c => c.addAll(('/','/api/items'))))); self.addEventListener('fetch', e => e.respondWith(fetch(e.request).catch(() => caches.match(e.request))));"
    return Response(js, mimetype="application/javascript")
@app.route("/manifest.json")
def manifest():
    return jsonify({
        "name": "Rust Hub | GGRust #1",
        "short_name": "Rust Hub",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#121619",
        "theme_color": "#ce422b",
        "icons": ({"src": "/icon.png", "sizes": "192x192", "type": "image/png"},)
    })

@app.route("/icon.svg")
def icon_svg():
    svg = '<svg xmlns="http://w3.org" viewBox="0 0 100 100"><rect width="100" height="100" rx="22" fill="#ce422b"/><circle cx="50" cy="50" r="24" fill="none" stroke="#fff" stroke-width="8"/><circle cx="50" cy="50" r="7" fill="#fff"/></svg>'
    return Response(svg, mimetype="image/svg+xml")

@app.route("/api/server")
def api_server():
    async def fetch():
        s = make_sock()
        await asyncio.wait_for(s.connect(), timeout=4.5)
        await asyncio.sleep(0.2)
        info = await s.get_info()
        players = int(getattr(info, "players", None) or 0)
        max_p = int(getattr(info, "max_players", None) or 800)
        msize = int(getattr(info, "size", None) or 4000)
        members = []
        try:
            tm = await s.get_team_info()
            raw_m = tm.members if hasattr(tm, "members") and isinstance(tm.members, list) else ()
            for m in raw_m:
                members.append({
                    "name": getattr(m, "name", "Игрок"),
                    "online": bool(getattr(m, "is_online", False)),
                    "alive": bool(getattr(m, "is_alive", False)),
                    "grid": get_grid(getattr(m, "x", 0), getattr(m, "y", 0), msize)
                })
        except Exception:
            pass
        evs = []
        try:
            markers = await s.get_markers()
            if isinstance(markers, list):
                for mk in markers:
                    tp = getattr(mk.type, "name", str(mk.type))
                    if tp not in ("3", "VendingMachine", "Player"):
                        evs.append({"type": tp, "grid": get_grid(mk.x, mk.y, msize)})
        except Exception:
            pass
        await s.disconnect()
        res = {"players": players, "max": max_p, "size": msize, "members": members, "events": evs}
        save_j("live_state.json", res)
        return res

    try:
        return jsonify({"ok": True, "data": run_coro(fetch())})
    except Exception as e:
        cached = load_j("live_state.json", None)
        if cached:
            return jsonify({"ok": True, "data": cached})
        return jsonify({"ok": False, "err": f"Сервер перезагружается или недоступен ({type(e).__name__})"})
@app.route("/api/smart")
def api_smart():
    smart = load_j("smart.json", {"switches": (), "monitors": ()})
    async def fetch():
        sw_out = []
        loot = {"c4": 0, "rocket": 0, "satchel": 0, "explo": 0, "sulfur": 0, "sulfur_ore": 0, "gunpowder": 0, "metal": 0, "hqm": 0, "scrap": 0}
        tcs = []
        s = make_sock()
        await asyncio.wait_for(s.connect(), timeout=6.0)
        for sw in smart.get("switches", ()):
            st = "unknown"
            try:
                inf = await s.get_entity_info(sw.get("id"))
                val = getattr(getattr(inf, "payload", None), "value", getattr(inf, "value", None))
                st = "on" if val is True else ("off" if val is False else "err")
            except Exception:
                st = "err"
            sw_out.append({"id": sw.get("id"), "name": sw.get("name"), "state": st})
        for mon in smart.get("monitors", ()):
            try:
                inf = await s.get_entity_info(mon.get("id"))
                pl = getattr(inf, "payload", inf)
                exp = getattr(pl, "protection_expiry", 0)
                if exp and exp > 0:
                    rem = max(0, int(exp - datetime.now(timezone.utc).timestamp()))
                    tcs.append(f"{mon.get('name')}: {rem//3600} ч. {(rem%3600)//60} мин.")
                for it in (getattr(pl, "items", None) or ()):
                    iid = getattr(it, "item_id", getattr(it, "itemId", 0))
                    qty = getattr(it, "quantity", 0)
                    k = BOX_MAP.get(iid)
                    if k: loot.__setitem__(k, loot.get(k, 0) + qty)
            except Exception:
                pass
        await s.disconnect()
        return {"switches": sw_out, "loot": loot, "tcs": tcs}
    try:
        return jsonify({"ok": True, "data": run_coro(fetch())})
    except Exception as e:
        return jsonify({"ok": False, "err": str(e)})

@app.route("/api/switch", methods=("POST",))
def api_switch():
    body = request.get_json(force=True)
    eid = int(body.get("id", 0))
    turn_on = bool(body.get("on", True))
    async def toggle():
        s = make_sock()
        await asyncio.wait_for(s.connect(), timeout=6.0)
        if turn_on: await s.turn_on_smart_switch(eid)
        else: await s.turn_off_smart_switch(eid)
        await s.disconnect()
    try:
        run_coro(toggle())
        return jsonify({"ok": True})
    except Exception as e:
        return jsonify({"ok": False, "err": str(e)})

@app.route("/api/items")
def api_items():
    q = request.args.get("q", "").strip().lower()
    q = ALIASES.get(q, q)
    db = load_j("items.json", {})
    res = []
    for k, v in db.items():
        nm = str(v.get("name", ""))
        en = str(v.get("en", ""))
        if not q or q in nm.lower() or q in en.lower() or q in k.lower():
            res.append(v)
            if len(res) >= 25:
                break
    return jsonify({"total": len(db), "items": res})

@app.route("/api/price")
def api_price():
    q = request.args.get("q", "").strip().lower()
    q = ALIASES.get(q, q)
    db = load_j("items.json", {})
    found = None
    for k, v in db.items():
        if q == k.lower() or q in str(v.get("name", "")).lower() or q in str(v.get("en", "")).lower():
            found = v
            break
    if not found:
        return jsonify({"ok": False, "msg": "Предмет не найден в базе items.json"})
    pl = 25
    try:
        async def gp():
            s = make_sock(); await asyncio.wait_for(s.connect(), timeout=4.0); i = await s.get_info(); await s.disconnect(); return int(i.players)
        pl = run_coro(gp())
    except Exception:
        pass
    mult = 0.75 if pl < 25 else (1.0 if pl <= 60 else 1.3)
    cat = found.get("cat", "")
    base_s = 450 if "Взрыв" in cat else (260 if "Оруж" in cat else (220 if "Строит" in cat else (35 if "Компон" in cat else 90)))
    sc = max(5, int(round((base_s * mult) / 5.0) * 5))
    su = max(10, int(round((base_s * 2.4 * mult) / 10.0) * 10))
    return jsonify({"ok": True, "name": found.get("name"), "players": pl, "scrap": sc, "sulfur": su})

@app.route("/api/intel")
def api_intel():
    return jsonify(load_j("intel.json", {"targets": (), "enemies": ()}))

@app.route("/api/ai", methods=("POST",))
def api_ai():
    q = request.get_json(force=True).get("q", "").strip()
    try:
        conn = http.client.HTTPSConnection("text.pollinations.ai", timeout=15)
        payload = json.dumps({
            "model": "openai",
            "messages": (
                {"role": "system", "content": "Ты тактический помощник клана в игре Rust (x2). Отвечай кратко, по делу, на русском языке."},
                {"role": "user", "content": q}
            )
        })
        conn.request("POST", "/openai", body=payload, headers={"Content-Type": "application/json"})
        resp = conn.getresponse()
        data = json.loads(resp.read().decode("utf-8", errors="ignore"))
        ans = data.get("choices").at(0) if hasattr(data.get("choices"), "at") else data.get("choices").__getitem__(0).get("message", {}).get("content", "")
        return jsonify({"ok": True, "ans": ans})
    except Exception as e:
        return jsonify({"ok": False, "ans": f"Совет: фармите серу под рудным чаем и проверяйте врагов перед рейдом. ({e})"})

HTML_PAGE = """<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<meta name="theme-color" content="#ce422b">
<link rel="manifest" href="/manifest.json">
<title>Rust Hub | GGRust #1</title>
<style>
*{box-sizing:border-box;margin:0;padding:0;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}
body{background:#121619;color:#eef2f5;padding-bottom:76px}
header{background:#1b2126;padding:14px 16px;border-bottom:2px solid #ce422b;display:flex;justify-content:space-between;align-items:center;position:sticky;top:0;z-index:10}
header h1{font-size:18px;color:#fff;letter-spacing:.5px}
.badge{background:#ce422b;color:#fff;padding:4px 10px;border-radius:12px;font-size:12px;font-weight:700}
.page{display:none;padding:14px}
.page.active{display:block}
.card{background:#1b2126;border:1px solid #2b343b;border-radius:14px;padding:14px;margin-bottom:12px}
.card h2{font-size:15px;color:#ff785a;margin-bottom:10px}
.row{display:flex;justify-content:space-between;align-items:center;padding:8px 0;border-bottom:1px solid #262e35}
.row:last-child{border-bottom:none}
.btn{background:#ce422b;color:#fff;border:none;border-radius:10px;padding:10px 14px;font-size:14px;font-weight:600;cursor:pointer;width:100%}
.btn-sm{padding:7px 12px;font-size:13px;width:auto}
.btn-on{background:#238636}
.btn-off{background:#373e47}
.inp{width:100%;background:#121619;border:1px solid #303a42;color:#fff;padding:11px;border-radius:10px;font-size:14px;margin-bottom:10px}
nav{position:fixed;bottom:0;left:0;right:0;background:#1b2126;border-top:1px solid #2b343b;display:flex;height:66px}
nav button{flex:1;background:none;border:none;color:#8b98a5;font-size:11px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px}
nav button.active{color:#ff6b4a;font-weight:700}
nav span{font-size:20px}
.muted{color:#8b98a5;font-size:13px;line-height:1.4}
</style>
</head>
<body>
<header>
  <h1>☢️ RUST HUB</h1>
  <div class="badge" id="topOnline">GGRust #1</div>
</header>

<div id="p-srv" class="page active">
  <div class="card">
    <h2>📡 Состояние сервера и Тима</h2>
    <div id="srvBox" class="muted">Загрузка данных сервера...</div>
    <br><button class="btn" onclick="loadServer()">🔄 Обновить данные</button>
  </div>
  <div class="card">
    <h2>🛰️ Активные ивенты на карте</h2>
    <div id="evBox" class="muted">Проверка карты...</div>
  </div>
</div>

<div id="p-smart" class="page">
  <div class="card">
    <h2>🔌 Умный дом и Ящики (Storage Monitor)</h2>
    <div id="smartBox" class="muted">Загрузка устройств...</div>
    <br><button class="btn" onclick="loadSmart()">🔄 Обновить устройства</button>
  </div>
</div>

<div id="p-raid" class="page">
  <div class="card">
    <h2>💣 Быстрый расчет рейда</h2>
    <select id="raidTarget" class="inp" onchange="calcRaid()">
      <option value="2|4|10|185|4400">Каменная стена (500 HP)</option>
      <option value="4|8|23|400|8800">Железная стена (1000 HP)</option>
      <option value="8|15|46|799|17600">МВК стена (2000 HP)</option>
      <option value="1|2|4|63|1400">Железная дверь (250 HP)</option>
      <option value="2|3|9|150|3750">Гаражная дверь (600 HP)</option>
      <option value="3|5|15|250|6250">МВК дверь (1000 HP)</option>
    </select>
    <div id="raidOut" class="muted"></div>
  </div>
  <div class="card">
    <h2>💰 Оценка цены для магазина (по онлайну)</h2>
    <input id="priceQ" class="inp" placeholder="Например: калаш, гаражка, бур, микруха">
    <button class="btn" onclick="calcPrice()">Рассчитать цену</button>
    <div id="priceOut" class="muted" style="margin-top:10px"></div>
  </div>
</div>

<div id="p-items" class="page">
  <div class="card">
    <h2>📖 База 1 478 предметов Rust</h2>
    <input id="itemQ" class="inp" placeholder="Поиск (напр.: шмлг, сомги, берда, хазмат)" oninput="searchItems()">
    <div id="itemsOut" class="muted">Введите название предмета...</div>
  </div>
</div>

<div id="p-ai" class="page">
  <div class="card">
    <h2>🧠 ИИ-Советник клана</h2>
    <input id="aiQ" class="inp" placeholder="Спросите про рейд, защиту, вышку или фарм">
    <button class="btn" onclick="askAi()">Спросить ИИ</button>
    <div id="aiOut" class="muted" style="margin-top:10px;white-space:pre-line"></div>
  </div>
  <div class="card">
    <h2>🎯 Разведка: Вражеские дома</h2>
    <div id="intelOut" class="muted">Загрузка...</div>
  </div>
</div>

<nav>
  <button class="active" onclick="tab('srv',this)"><span>📡</span>Сервер</button>
  <button onclick="tab('smart',this)"><span>🔌</span>База</button>
  <button onclick="tab('raid',this)"><span>💣</span>Рейд/Цены</button>
  <button onclick="tab('items',this)"><span>📖</span>Предметы</button>
  <button onclick="tab('ai',this)"><span>🧠</span>ИИ/Цели</button>
</nav>

<script>
function tab(id, el){
  for(const p of document.querySelectorAll('.page')) p.classList.remove('active');
  for(const b of document.querySelectorAll('nav button')) b.classList.remove('active');
  document.getElementById('p-'+id).classList.add('active');
  el.classList.add('active');
}

async function loadServer(){
  const r = await fetch('/api/server'); const j = await r.json();
  if(!j.ok){ document.getElementById('srvBox').innerText = 'Ошибка: ' + j.err; return; }
  const d = j.data;
  document.getElementById('topOnline').innerText = d.players + '/' + d.max;
  let h = '<div class="row"><b>Онлайн сервера:</b><span>' + d.players + ' / ' + d.max + ' (карта ' + d.size + ')</span></div>';
  for(const m of d.members){
    h += '<div class="row"><span>' + (m.online?'🟢 ':'⚫ ') + m.name + '</span><b>' + m.grid + '</b></div>';
  }
  document.getElementById('srvBox').innerHTML = h;
  let eh = d.events.length ? '' : 'Активных ивентов сейчас нет.';
  for(const e of d.events){ eh += '<div class="row"><span>🚨 ' + e.type + '</span><b>' + e.grid + '</b></div>'; }
  document.getElementById('evBox').innerHTML = eh;
}

async function loadSmart(){
  const r = await fetch('/api/smart'); const j = await r.json();
  if(!j.ok){ document.getElementById('smartBox').innerText = 'Ошибка: ' + j.err; return; }
  const d = j.data;
  let h = '';
  for(const sw of d.switches){
    h += '<div class="row"><span>' + sw.name + ' (' + (sw.state==='on'?'🟢 ВКЛ':'🔴 ВЫКЛ') + ')</span><div>' +
         '<button class="btn btn-sm btn-on" onclick="swSet(' + sw.id + ',true)">ВКЛ</button> ' +
         '<button class="btn btn-sm btn-off" onclick="swSet(' + sw.id + ',false)">ВЫКЛ</button></div></div>';
  }
  for(const tc of d.tcs){ h += '<div class="row"><span>🏠 ' + tc + '</span></div>'; }
  const L = d.loot;
  const totS = L.sulfur + L.sulfur_ore + L.gunpowder*2;
  h += '<div class="row"><b>Сера в ящиках:</b><span>' + totS + ' (на ' + Math.floor(totS/2200) + ' C4)</span></div>';
  h += '<div class="row"><b>Взрывчатка:</b><span>C4: ' + L.c4 + ' | Ракеты: ' + L.rocket + ' | Сачели: ' + L.satchel + '</span></div>';
  document.getElementById('smartBox').innerHTML = h || 'Устройства не привязаны.';
}

async function swSet(id, on){
  await fetch('/api/switch', {method:'POST', body:JSON.stringify({id:id, on:on})});
  loadSmart();
}

function calcRaid(){
  const parts = document.getElementById('raidTarget').value.split('|');
  document.getElementById('raidOut').innerHTML =
    '<div class="row"><span>💣 C4:</span><b>' + parts.at(0) + ' шт.</b></div>' +
    '<div class="row"><span>🚀 Ракеты:</span><b>' + parts.at(1) + ' шт.</b></div>' +
    '<div class="row"><span>🎒 Сачели:</span><b>' + parts.at(2) + ' шт.</b></div>' +
    '<div class="row"><span>🔫 Разрывные 5.56:</span><b>' + parts.at(3) + ' шт.</b></div>' +
    '<div class="row"><span>🟡 Минимум серы:</span><b>' + parts.at(4) + ' серы</b></div>';
}

async function calcPrice(){
  const q = document.getElementById('priceQ').value;
  const r = await fetch('/api/price?q=' + encodeURIComponent(q)); const j = await r.json();
  if(!j.ok){ document.getElementById('priceOut').innerText = j.msg; return; }
  document.getElementById('priceOut').innerHTML =
    '<b>' + j.name + '</b> (онлайн ' + j.players + ')<br>💰 Цена в автомат: <b>' + j.scrap + ' скрапа</b> или <b>' + j.sulfur + ' серы</b>';
}

async function searchItems(){
  const q = document.getElementById('itemQ').value;
  const r = await fetch('/api/items?q=' + encodeURIComponent(q)); const j = await r.json();
  let h = '';
  for(const it of j.items){
    h += '<div style="padding:10px 0;border-bottom:1px solid #2b343b"><b>' + it.name + '</b> <span class="badge">' + it.cat + '</span><br>' +
         '<small>' + it.desc + '</small><br><small style="color:#7ee787">🔨 ' + it.craft + '</small></div>';
  }
  document.getElementById('itemsOut').innerHTML = h || 'Ничего не найдено.';
}

async function askAi(){
  const q = document.getElementById('aiQ').value;
  document.getElementById('aiOut').innerText = 'Думаю...';
  const r = await fetch('/api/ai', {method:'POST', body:JSON.stringify({q:q})}); const j = await r.json();
  document.getElementById('aiOut').innerText = j.ans;
}

async function loadIntel(){
  const r = await fetch('/api/intel'); const j = await r.json();
  let h = '';
  for(const t of j.targets){ h += '<div class="row"><span>📍 ' + t.sq + ' — ' + t.owners + '</span><b>' + t.cost + '</b></div>'; }
  document.getElementById('intelOut').innerHTML = h || 'Список целей пуст.';
}

if("serviceWorker" in navigator){navigator.serviceWorker.register("/sw.js");}
let curAppVer = null;
async function autoTick(){
  try{
    const vr = await fetch('/api/version'); const vj = await vr.json();
    if(curAppVer && vj.ver && curAppVer !== vj.ver){ location.reload(); return; }
    curAppVer = vj.ver;
  }catch(e){}
  loadServer();
  loadSmart();
}
calcRaid(); autoTick(); searchItems(); loadIntel();
setInterval(autoTick, 15000);
</script>
</body>
</html>"""

@app.route("/")
def index():
    return Response(HTML_PAGE, mimetype="text/html")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, threaded=True)
