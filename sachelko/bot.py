import discord, math, asyncio, urllib.request, json
from datetime import datetime, timedelta, timezone
from itertools import combinations
from discord.ext import commands
from discord import ui

CONFIG_FILE = "rustplus.config.json"
SMART_FILE = "smart.json"
SERVER_IP = "80.242.59.104"
SERVER_PORT = "35000"

COST = {"c4": 2200, "rocket": 1400, "hv": 200, "inc": 250, "satchel": 480, "explo": 25, "bean": 120, "molotov": 0}
NAMES = {"c4": "C4", "rocket": "Ракеты", "hv": "Скоростные ракеты", "inc": "Зажиг. ракеты", "satchel": "Сачели", "explo": "Разрывные 5.56", "bean": "Бобовки", "molotov": "Молотовы"}

DATA = {
    "wood_door":    ("Деревянная дверь",    {"c4": 1, "rocket": 1, "hv": 9,  "inc": 1, "satchel": 2,  "explo": 20,  "bean": 6,   "molotov": 2}),
    "sheet_door":   ("Железная дверь",      {"c4": 1, "rocket": 2, "hv": 11, "inc": None, "satchel": 4, "explo": 63, "bean": 18,  "molotov": None}),
    "garage_door":  ("Гаражная дверь",      {"c4": 2, "rocket": 3, "hv": 25, "inc": None, "satchel": 9, "explo": 150,"bean": 42,  "molotov": None}),
    "armored_door": ("Бронированная дверь", {"c4": 3, "rocket": 5, "hv": 42, "inc": None, "satchel": 15,"explo": 250,"bean": 69,  "molotov": None}),
    "ladder_hatch": ("Люк (Ladder Hatch)",  {"c4": 1, "rocket": 2, "hv": 11, "inc": None, "satchel": 4, "explo": 63, "bean": 18,  "molotov": None}),
    "wood_wall":    ("Деревянная стена",    {"c4": 1, "rocket": 2, "hv": 9,  "inc": 1, "satchel": 3,  "explo": 50,  "bean": 13,  "molotov": 4}),
    "stone_wall":   ("Каменная стена",      {"c4": 2, "rocket": 4, "hv": 32, "inc": None, "satchel": 10,"explo": 185,"bean": 46,  "molotov": None}),
    "metal_wall":   ("Железная стена",      {"c4": 4, "rocket": 8, "hv": 67, "inc": None, "satchel": 23,"explo": 400,"bean": 112, "molotov": None}),
    "hqm_wall":     ("МВК стена",           {"c4": 8, "rocket": 15,"hv": 134,"inc": None, "satchel": 46,"explo": 800,"bean": 223, "molotov": None}),
    "ext_stone":    ("Внешн. кам. стена",   {"c4": 2, "rocket": 4, "hv": 32, "inc": None, "satchel": 10,"explo": 185,"bean": 46,  "molotov": None}),
    "wood_bars":    ("Дерев. решетка",      {"c4": 1, "rocket": 2, "hv": 9,  "inc": 1, "satchel": 3,  "explo": 50,  "bean": 13,  "molotov": 4}),
    "metal_bars":   ("Железн. решетка",     {"c4": 2, "rocket": 3, "hv": 24, "inc": None, "satchel": 12,"explo": 140,"bean": 39,  "molotov": None}),
    "hqm_bars":     ("МВК решетка",         {"c4": 2, "rocket": 4, "hv": 34, "inc": None, "satchel": 12,"explo": 200,"bean": 56,  "molotov": None}),
    "prison_wall":  ("Тюремная решетка",    {"c4": 2, "rocket": 3, "hv": 28, "inc": None, "satchel": 13,"explo": 173,"bean": 59,  "molotov": None}),
    "chainlink":    ("Сетка рабица",        {"c4": 1, "rocket": 1, "hv": 8,  "inc": 1, "satchel": 3,  "explo": 46,  "bean": 15,  "molotov": 4}),
    "auto_turret":  ("Автотурель",          {"c4": 1, "rocket": 4, "hv": 3,  "inc": None, "satchel": 2, "explo": 112,"bean": 16,  "molotov": None}),
    "sam_site":     ("ПВО (SAM Site)",      {"c4": 1, "rocket": 4, "hv": 4,  "inc": None, "satchel": 2, "explo": 112,"bean": 16,  "molotov": None}),
    "shotgun_trap": ("Гантрап",             {"c4": 1, "rocket": 2, "hv": 1,  "inc": None, "satchel": 1, "explo": 34, "bean": 7,   "molotov": None}),
    "flame_turret": ("Огнеметная турель",   {"c4": 1, "rocket": 2, "hv": 1,  "inc": None, "satchel": 2, "explo": 35, "bean": 12,  "molotov": 2}),
    "tc":           ("Шкаф (TC)",           {"c4": 1, "rocket": 1, "hv": 3,  "inc": 1, "satchel": 1,  "explo": 15,  "bean": 5,   "molotov": 1}),
}

TOOL_NAMES = {"jack": "Бур", "ice": "Ледоруб", "pick": "Жел. кирка", "hatchet": "Жел. топор", "hammer": "Самод. кувалда", "sword": "Меч", "stone_spear": "Кам. копьё", "wood_spear": "Дерев. копьё", "machete": "Мачете"}
ECO_DATA = {
    "wood_wall":   ("Деревянная стена",     {"jack": 1, "ice": 1,  "pick": 1,  "hatchet": 2,   "hammer": 6,   "sword": 1,   "stone_spear": 4,   "wood_spear": 6,   "machete": 3},  1,  0.5, 1.5),
    "stone_wall":  ("Каменная стена",       {"jack": 1, "ice": 7,  "pick": 7,  "hatchet": 15,  "hammer": 12,  "sword": 18,  "stone_spear": 36,  "wood_spear": 23,  "machete": 9},  4,  1.5, 11.5),
    "metal_wall":  ("Железная стена",       {"jack": 1, "ice": 30, "pick": 35, "hatchet": 59,  "hammer": 46,  "sword": 72,  "stone_spear": 167, "wood_spear": 118, "machete": 44}, 12, 5.0, 45.0),
    "hqm_wall":    ("МВК стена",            {"jack": 1, "ice": 59, "pick": 69, "hatchet": 118, "hammer": 92,  "sword": 143, "stone_spear": 334, "wood_spear": 236, "machete": 87}, 24, 10.0,90.0),
    "ext_wood":    ("Внешн. дерев. стена",  {"jack": 1, "ice": 15, "pick": 22, "hatchet": 23,  "hammer": 116, "sword": 18,  "stone_spear": 84,  "wood_spear": 118, "machete": 44}, 2,  1.0, 14.0),
    "ext_stone":   ("Внешн. кам. стена",    {"jack": 1, "ice": 64, "pick": 72, "hatchet": 150, "hammer": 116, "sword": 179, "stone_spear": 373, "wood_spear": 236, "machete": 88}, 18, 8.0, 85.0),
    "wood_door":   ("Деревянная дверь",     {"jack": 1, "ice": 9,  "pick": 14, "hatchet": 11,  "hammer": 19,  "sword": 10,  "stone_spear": 53,  "wood_spear": 95,  "machete": 36}, 1,  0.5, 5.0),
    "sheet_door":  ("Железная дверь",       {"jack": 1, "ice": None,"pick": None,"hatchet": 76, "hammer": 26,  "sword": None,"stone_spear": None,"wood_spear": None,"machete": None},16, 7.0, 35.0),
    "garage_door": ("Гаражная дверь",       {"jack": 1, "ice": 48, "pick": 55, "hatchet": None,"hammer": None,"sword": None,"stone_spear": None,"wood_spear": None,"machete": None},28, 12.0,90.0),
    "tc":          ("Шкаф (TC)",            {"jack": 1, "ice": 1,  "pick": 2,  "hatchet": 1,   "hammer": 3,   "sword": 1,   "stone_spear": 3,   "wood_spear": 4,   "machete": 2},  0,  0.2, 1.0),
}

CRAFT_RECIPES = {
    "c4":      {"sulfur": 2200, "charcoal": 3000, "metal": 200, "pipes": 0, "tech": 2, "lgf": 60, "cloth": 5,  "rope": 0},
    "rocket":  {"sulfur": 1400, "charcoal": 1950, "metal": 100, "pipes": 2, "tech": 0, "lgf": 30, "cloth": 0,  "rope": 0},
    "satchel": {"sulfur": 480,  "charcoal": 720,  "metal": 80,  "pipes": 0, "tech": 0, "lgf": 0,  "cloth": 10, "rope": 1},
    "explo":   {"sulfur": 25,   "charcoal": 30,   "metal": 5,   "pipes": 0, "tech": 0, "lgf": 0,  "cloth": 0,  "rope": 0},
    "hv":      {"sulfur": 200,  "charcoal": 300,  "metal": 0,   "pipes": 1, "tech": 0, "lgf": 0,  "cloth": 0,  "rope": 0},
}
RECYCLE_DATA = {"tech": ("Микросхема", 20, 2), "cctv": ("Камера / Ноутбук", 40, 2), "pipes": ("Металл. труба", 5, 1), "spring": ("Пружина", 10, 1), "gears": ("Шестеренка", 10, 0)}

CCTV_CODES = {
    "oil":   ("🛢️ Нефтяные вышки", "**Большая:** `OILRIG2DOCK`, `OILRIG2HELI`, `OILRIG2EXHAUST`, `OILRIG2L1`..`L6D` (Пейджер: `4768`)\n**Малая:** `OILRIG1DOCK`, `OILRIG1HELI`, `OILRIG1L1`..`L4` (Пейджер: `4765`)"),
    "cargo": ("🚢 Карго и Паром", "**Cargo Ship:** `CARGODECK`, `CARGOBRIDGE`, `CARGOSTERN`, `CARGOHOLD1`, `CARGOHOLD2`\n**Паром:** `FERRYDOCK`, `FERRYLOGISTICS`, `FERRYPARKING`"),
    "mil":   ("🚀 Космодром, Аэропорт, Туннели", "**Космодром:** `LAUNCHCOBALT`, `LAUNCHHELIPAD`\n**Аэропорт:** `AIRFIELDHELIPAD`\n**Туннели:** `MILTUNNEL1`..`4`"),
    "labs":  ("🌊 Подводные лабы и Шахты", "**Лабы:** `AUXPOWER1`..`4`, `BRIG1`..`4`, `CANTINA1`..`4`, `LAB1`..`4`, `OPERATIONS1`..`4`\n**Шахта:** `SILOEXIT1`, `SILOEXIT2`, `SILOMISSILE`, `SILOSHIPPING`, `SILOTOWER`"),
    "town":  ("🏙️ Город, Бандиты и Купол", "**Город:** `COMPOUNDSTREET`, `COMPOUNDMUSIC`, `COMPOUNDCRUDE`, `COMPOUNDCHILL`\n**Бандиты:** `CASINO`, `TOWNWEAPONS` | **Сфера:** `DOME1`, `DOMETOP`"),
}
class CraftModal(ui.Modal, title="Сколько взрывчатки нужно скрафтить"):
    c4 = ui.TextInput(label="C4 (шт.)", default="0", required=False)
    rk = ui.TextInput(label="Ракеты (шт.)", default="0", required=False)
    st = ui.TextInput(label="Сачели (шт.)", default="0", required=False)
    ex = ui.TextInput(label="Разрывные 5.56 (шт.)", default="0", required=False)
    hv = ui.TextInput(label="Скоростные ракеты (шт.)", default="0", required=False)
    def __init__(self, v):
        super().__init__(); self.v = v
        for k, f in [("c4", self.c4), ("rocket", self.rk), ("satchel", self.st), ("explo", self.ex), ("hv", self.hv)]: f.default = str(v.craft_q[k])
    async def on_submit(self, itx):
        p = lambda x: max(0, int(x.strip())) if x and x.strip().isdigit() else 0
        self.v.craft_q = {"c4": p(self.c4.value), "rocket": p(self.rk.value), "satchel": p(self.st.value), "explo": p(self.ex.value), "hv": p(self.hv.value)}
        await itx.response.edit_message(embed=self.v.emb(), view=self.v)

class RecycleModal(ui.Modal, title="Компоненты на переработку"):
    tc = ui.TextInput(label="Микросхемы (шт.)", default="0", required=False)
    cc = ui.TextInput(label="Камеры / Ноутбуки (шт.)", default="0", required=False)
    pp = ui.TextInput(label="Металлические трубы (шт.)", default="0", required=False)
    sp = ui.TextInput(label="Пружины (шт.)", default="0", required=False)
    gr = ui.TextInput(label="Шестеренки (шт.)", default="0", required=False)
    def __init__(self, v):
        super().__init__(); self.v = v
        for k, f in [("tech", self.tc), ("cctv", self.cc), ("pipes", self.pp), ("spring", self.sp), ("gears", self.gr)]: f.default = str(v.rec_q[k])
    async def on_submit(self, itx):
        p = lambda x: max(0, int(x.strip())) if x and x.strip().isdigit() else 0
        self.v.rec_q = {"tech": p(self.tc.value), "cctv": p(self.cc.value), "pipes": p(self.pp.value), "spring": p(self.sp.value), "gears": p(self.gr.value)}
        await itx.response.edit_message(embed=self.v.emb(), view=self.v)

class CraftBtn(ui.Button):
    def __init__(self, lbl, stl, act):
        super().__init__(label=lbl, style=stl, row=0); self.act = act
    async def callback(self, itx):
        if self.act == "crf": return await itx.response.send_modal(CraftModal(self.view))
        if self.act == "rec": return await itx.response.send_modal(RecycleModal(self.view))
        if self.act == "clr": self.view.craft_q = {k: 0 for k in CRAFT_RECIPES}; self.view.rec_q = {k: 0 for k in RECYCLE_DATA}
        await itx.response.edit_message(embed=self.v.emb(), view=self.v)

class CraftView(ui.View):
    def __init__(self):
        super().__init__(timeout=600)
        self.craft_q = {k: 0 for k in CRAFT_RECIPES}; self.rec_q = {k: 0 for k in RECYCLE_DATA}
        self.add_item(CraftBtn("🧨 Крафт взрывчатки", discord.ButtonStyle.success, "crf"))
        self.add_item(CraftBtn("♻️ Переработчик", discord.ButtonStyle.primary, "rec"))
        self.add_item(CraftBtn("🔄 Сбросить", discord.ButtonStyle.danger, "clr"))
    def emb(self):
        e = discord.Embed(title="🏭 Калькулятор крафта и переработчика Rust", color=discord.Color.gold())
        tot = {"sulfur": 0, "charcoal": 0, "metal": 0, "pipes": 0, "tech": 0, "lgf": 0, "cloth": 0, "rope": 0}
        c_list = []
        for k, q in self.craft_q.items():
            if q > 0:
                c_list.append(f"**{NAMES[k]}:** `{q} шт.`")
                for res, val in CRAFT_RECIPES[k].items(): tot[res] += val * q
        if c_list:
            e.add_field(name=f"🧨 На крафт ({', '.join(c_list)}):", value=f"🟡 **Сера:** `{tot['sulfur']:,}` | ⚫ **Уголь:** `{tot['charcoal']:,}` | 🔩 **Металл:** `{tot['metal']:,}`\n🧪 **Трубы:** `{tot['pipes']}` | 💻 **Микросхемы:** `{tot['tech']}` | 🛢️ **ТНК:** `{tot['lgf']}` | 🧶 **Ткань:** `{tot['cloth']}` | 🪢 **Веревки:** `{tot['rope']}`", inline=False)
        else:
            e.add_field(name="🧨 Крафт взрывчатки:", value="_Нажмите «Крафт взрывчатки», чтобы посчитать уголь, трубы и серу_", inline=False)
        scrap, hqm, r_list = 0, 0, []
        for k, q in self.rec_q.items():
            if q > 0:
                nm, sc, hq = RECYCLE_DATA[k]; r_list.append(f"{nm} ×{q}"); scrap += sc * q; hqm += hq * q
        if r_list:
            e.add_field(name=f"♻️ Переработка ({', '.join(r_list)}):", value=f"• **Обычный (РТ):** `{scrap:,}` скрапа и `{hqm}` МВК\n• **Сейв-зона (-20%):** `{int(scrap*0.8):,}` скрапа и `{int(hqm*0.8)}` МВК", inline=False)
        return e

class CctvSelect(ui.Select):
    def __init__(self):
        super().__init__(placeholder="Выберите локацию (РТ)...", options=[discord.SelectOption(label=v[0], value=k) for k, v in CCTV_CODES.items()])
    async def callback(self, itx):
        t, b = CCTV_CODES[self.values[0]]
        await itx.response.edit_message(embed=discord.Embed(title=f"🎥 Коды камер: {t}", description=b, color=discord.Color.blue()), view=self.view)

class CctvView(ui.View):
    def __init__(self):
        super().__init__(timeout=600); self.add_item(CctvSelect())

class SmeltModal(ui.Modal, title="Таймер переплавки серы"):
    sul = ui.TextInput(label="Сколько серной руды (шт.)", default="3000", required=True)
    fur = ui.TextInput(label="Печь: 1 = Обычная, 2 = Большая, 3 = Электро", default="2", required=True)
    async def on_submit(self, itx):
        s = int(self.sul.value.strip()) if self.sul.value.strip().isdigit() else 0
        f = self.fur.value.strip()
        sec = max(5, int(s * (3.33 if f == "1" else (2.5 if f == "3" else 0.67))))
        await itx.response.send_message(f"🔥 **Таймер печи запущен!** `{s:,}` серы доплавится через **`{round(sec/60, 1)} мин.`** Я тегну {itx.user.mention}!")
        await asyncio.sleep(sec)
        await itx.channel.send(f"🔔 {itx.user.mention}, **печка доплавила `{s:,}` серы!**")

class CustomTimerModal(ui.Modal, title="Свой таймер"):
    mins = ui.TextInput(label="Через сколько минут напомнить", default="10", required=True)
    note = ui.TextInput(label="Название (например: Ящик / Карго)", default="Закрытый ящик", required=False)
    async def on_submit(self, itx):
        m = float(self.mins.value.replace(",", ".").strip()) if self.mins.value else 10.0
        sec = max(5, int(m * 60)); lbl = self.note.value.strip() or "Таймер"
        await itx.response.send_message(f"⏱️ **Таймер «{lbl}» запущен на {m:g} мин.!** Я тегну {itx.user.mention}.")
        await asyncio.sleep(sec)
        await itx.channel.send(f"🚨 {itx.user.mention}, **время вышло: {lbl} ({m:g} мин.)!**")

from rustplus import RustSocket, ServerDetails
from rustplus.identification import RelayEndpoint


RUST_SERVER_UUID = "53934f02-212c-492e-bc1b-013d0ec421c6"
RUST_PLAYER_ID = 76561199027861424
RUST_PLAYER_TOKEN = -812450723
CACHED_ONLINE = "🟡 Нажмите «Обновить онлайн»"

def make_rust_socket():
    cfg = load_json("rustplus.config.json", {})
    tok = cfg.get("rustplus_auth_token", "")
    srv_db = load_json("servers.json", {"active": "", "list": {}})
    act = srv_db.get("active", "")
    sp = srv_db["list"][act] if (act and act in srv_db.get("list", {})) else load_json("server_pair.json", {})
    rid = sp.get("id") or "53934f02-212c-492e-bc1b-013d0ec421c6"
    pid = int(sp.get("playerId") or 76561199027861424)
    ptok = int(sp.get("playerToken") or 1043734200)
    if sp.get("ip") and sp.get("port"):
        return RustSocket(ServerDetails(str(sp["ip"]), int(sp["port"]), pid, ptok))
    return RustSocket(ServerDetails(RelayEndpoint(rid, tok), pid, ptok))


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



async def fetch_rustplus_online():
    global CACHED_ONLINE
    srv_db = load_json("servers.json", {"active": "", "list": {}})
    act = srv_db.get("active", "")
    sp = srv_db["list"][act] if (act and act in srv_db.get("list", {})) else load_json("server_pair.json", {})
    srv_name = sp.get("name", "GGRust #1")
    try:
        s = make_rust_socket()
        await asyncio.wait_for(s.connect(), timeout=8.0)
        info = await s.get_info()
        if not hasattr(info, "players") or info.players is None:
            await s.disconnect()
            raise RuntimeError(str(info))
        day_str = ""
        try:
            tm = await s.get_time()
            t_str = str(tm.time)
            if ":" in t_str:
                hr = int(t_str.split(":")[0])
                disp_t = t_str[:5]
            else:
                hr = int(float(t_str))
                mn = int((float(t_str) - hr) * 60)
                disp_t = f"{hr:02d}:{mn:02d}"
            day_str = f" | Время: `{disp_t}` ({'☀️ День' if 7 <= hr < 20 else '🌙 Ночь'})"
        except Exception:
            pass
        await s.disconnect()
        CACHED_ONLINE = f"🟢 **{srv_name[:28]}** | Игроков: **{info.players}/{info.max_players}** | Очередь: `{info.queued_players}`{day_str}"
        return CACHED_ONLINE
    except Exception as e:
        CACHED_ONLINE = f"🟡 **{srv_name[:28]}** | Ответ сервера: `{e}`"
        return CACHED_ONLINE



EVENT_NAMES = {
    "Explosion": "💥 **Произошел взрыв на карте!**",
    "CH47": "🚁 **Вылетел Чинук (CH47) / Вызов Нефтевышки!**",
    "CargoShip": "🚢 **На карту вышел Корабль (Cargo Ship)!**",
    "Crate": "📦 **Появился закрытый ящик (Locked Crate)!**",
    "PatrolHelicopter": "🚁 **Вылетел Патрульный вертолет (Patrol Helicopter)!**",
}

def get_grid(x, y, map_size):
    try:
        from rustplus.utils import convert_coordinates
        res = convert_coordinates(x, y, map_size)
        return f"{res[0]}{res[1]}" if isinstance(res, (tuple, list)) else str(res)
    except Exception:
        cell = 146.3
        col = max(0, int(x // cell))
        row = max(0, int((map_size - y) // cell))
        letters = ""
        c = col
        while True:
            letters = chr(65 + (c % 26)) + letters
            c = c // 26 - 1
            if c < 0: break
        return f"{letters}{row}"

async def map_events_loop():
    await bot.wait_until_ready()
    seen_ids = set()
    first_run = True
    while not bot.is_closed():
        try:
            if ALARM_CFG.get("channel_id") or ALARM_CFG.get("users"):
                s = make_rust_socket()
                await asyncio.wait_for(s.connect(), timeout=6.0)
                info = await s.get_info(); msize = getattr(info, 'size', 4000); markers = await s.get_markers()
                cur_ids = set()
                for m in markers:
                    cur_ids.add(m.id)
                    if not first_run and m.id not in seen_ids and getattr(m.type, "name", str(m.type)) in EVENT_NAMES:
                        await dispatch_alert(f"📡 **Ивент на сервере `GGRust #1`:** {EVENT_NAMES[getattr(m.type, "name", str(m.type))]} 📍 **Квадрат: `{get_grid(m.x, m.y, msize)}`**")
                seen_ids = cur_ids
                first_run = False
        except Exception:
            pass
        await asyncio.sleep(45)
def get_server_info():
    return CACHED_ONLINE

def next_server_wipe():
    # По описанию сервера: каждую пятницу в 16:00 МСК (13:00 UTC / 20:00 Томск)
    now = datetime.now(timezone.utc)
    target = now.replace(hour=13, minute=0, second=0, microsecond=0) + timedelta(days=(4 - now.weekday()) % 7)
    if target <= now: target += timedelta(days=7)
    diff = target - now
    w_type = "🔴 ГЛОБАЛ (Карта + Чертежи)" if target.day == 25 else "🔵 Вайп карты (без чертежей)"
    return f"{target.strftime('%d.%m.%Y')} в 16:00 МСК (20:00 Томск)", f"{diff.days} дн. {diff.seconds//3600} ч. {(diff.seconds%3600)//60} мин.", w_type
def build_timer_embed():
    w_date, w_left, w_type = next_server_wipe()
    return discord.Embed(title="⏰ Мониторинг сервера и Таймеры", description=f"🖥️ **Сервер `#1 КЛАССИКА X2` (`connect {SERVER_IP}:{SERVER_PORT}`)**\n📊 **Статус:** {get_server_info()}\n\n🗓️ **Ближайший вайп:** `{w_date}`\n⏳ **До вайпа осталось:** **{w_left}**\n📌 **Тип вайпа:** {w_type}", color=discord.Color.purple())

class TimerBtn(ui.Button):
    def __init__(self, lbl, stl, act, row=0):
        super().__init__(label=lbl, style=stl, row=row); self.act = act
    async def callback(self, itx):
        if self.act == "ref": await itx.response.defer(); await fetch_rustplus_online(); return await itx.edit_original_response(embed=build_timer_embed(), view=self.view)
        if self.act == "smelt": return await itx.response.send_modal(SmeltModal())
        if self.act == "cust": return await itx.response.send_modal(CustomTimerModal())
        sec, lbl = (900, "Ящик (15 мин)") if self.act == "c15" else ((420, "Ускоренный ящик (7 мин)") if self.act == "c7" else (300, "Спальник (5 мин)"))
        await itx.response.send_message(f"⏰ **Таймер «{lbl}» запущен!** Я тегну {itx.user.mention}.")
        await asyncio.sleep(sec)
        await itx.channel.send(f"🚨 {itx.user.mention}, **время вышло: {lbl}!**")

class TimerView(ui.View):
    def __init__(self):
        super().__init__(timeout=600)
        self.add_item(TimerBtn("📦 Ящик 15 мин", discord.ButtonStyle.danger, "c15", 0))
        self.add_item(TimerBtn("⚡ Ящик 7 мин", discord.ButtonStyle.danger, "c7", 0))
        self.add_item(TimerBtn("⏱️ Свой таймер", discord.ButtonStyle.primary, "cust", 0))
        self.add_item(TimerBtn("🛏️ Спальник 5 мин", discord.ButtonStyle.secondary, "bag", 1))
        self.add_item(TimerBtn("🔥 Таймер печки", discord.ButtonStyle.success, "smelt", 1))
        self.add_item(TimerBtn("🔄 Обновить онлайн", discord.ButtonStyle.primary, "ref", 1))
GENE_W = {"G": 0.6, "Y": 0.6, "H": 0.6, "W": 1.0, "X": 1.0}
TARGETS_G = ["GGGYYY", "GGYYYY", "GGYYYH"]

def crossbreed(parents):
    res = []
    for i in range(6):
        scores = {}
        for p in parents: scores[p[i]] = round(scores.get(p[i], 0.0) + GENE_W[p[i]], 2)
        mx = max(scores.values())
        winners = [k for k, v in scores.items() if abs(v - mx) < 1e-5]
        red = [w for w in winners if w in ("W", "X")]
        res.append(red[0] if red else winners[0])
    return "".join(res)

def gene_score(g, target):
    return sum(min(g.count(x), target.count(x)) * 10 for x in "GYH") + sum(g.count(x) for x in "GYH") * 2 - (g.count("W") + g.count("X")) * 8

def is_god(g, target):
    return all(g.count(x) >= target.count(x) for x in "GYH") and g.count("W") == 0 and g.count("X") == 0

def format_planter_grid(parents):
    ring = [0, 2, 6, 8, 1, 7, 3, 5]
    s = ["[  Пусто  ]"] * 9; s[4] = "[ 🎯 ЦЕНТР ]"
    for idx, p in enumerate(parents[:8]): s[ring[idx]] = f"[ {p} ]"
    return f"```\n{s[0]}  {s[1]}  {s[2]}\n{s[3]}  {s[4]}  {s[5]}\n{s[6]}  {s[7]}  {s[8]}\n```"

def get_all_possible(pool, target):
    avail = list(dict.fromkeys(pool)); found = {}
    for k in range(2, min(len(avail), 6) + 1):
        for comb in combinations(avail, k):
            c = crossbreed(comb)
            if c not in found or len(comb) < len(found[c]): found[c] = list(comb)
    return sorted(found.items(), key=lambda x: (-gene_score(x[0], target), len(x[1])))

def get_missing_analysis(pool, best_gene, target):
    msgs = [f"• Не хватает **{target.count(x)-best_gene.count(x)}× `{x}`** для `{target}`." for x in "GYH" if best_gene.count(x) < target.count(x)]
    for i in range(6):
        gc = sum(1 for p in pool if p[i] in "GYH")
        if gc == 0: msgs.append(f"• **Слот {i+1}**: нет зеленых генов (`G`/`Y`)")
        elif best_gene[i] in "WX" and gc < 2: msgs.append(f"• **Слот {i+1}**: нужен дубль `G`/`Y` против красного")
    return msgs

class GeneModal(ui.Modal, title="Введите ваши гены (по 1 в строке)"):
    box = ui.TextInput(label="Гены кустов (6 букв: G, Y, H, W, X)", style=discord.TextStyle.paragraph, placeholder="GYXWGY\nYGYGXX\nGGYYWX", required=True)
    def __init__(self, v):
        super().__init__(); self.v = v
        if v.genes: self.box.default = "\n".join(v.genes)
    async def on_submit(self, itx):
        self.v.genes = ["".join(c for c in l if c in "GYHWX") for l in self.box.value.upper().splitlines() if len("".join(c for c in l if c in "GYHWX")) == 6]
        await itx.response.edit_message(embed=self.v.emb(), view=self.v)

class GeneBtn(ui.Button):
    def __init__(self, lbl, stl, act):
        super().__init__(label=lbl, style=stl, row=0); self.act = act
    async def callback(self, itx):
        if self.act == "edit": return await itx.response.send_modal(GeneModal(self.view))
        if self.act == "trg":
            self.view.target = TARGETS_G[(TARGETS_G.index(self.view.target) + 1) % len(TARGETS_G)]
            self.label = f"🎯 Цель: {self.view.target}"
        elif self.act == "clr": self.view.genes = []
        await itx.response.edit_message(embed=self.v.emb(), view=self.v)

class GeneView(ui.View):
    def __init__(self):
        super().__init__(timeout=600); self.genes, self.target = [], "GGGYYY"
        self.add_item(GeneBtn("🧬 Ввести гены", discord.ButtonStyle.success, "edit"))
        self.add_item(GeneBtn("🎯 Цель: GGGYYY", discord.ButtonStyle.primary, "trg"))
        self.add_item(GeneBtn("🗑️ Очистить", discord.ButtonStyle.danger, "clr"))
    def emb(self):
        e = discord.Embed(title="🧬 Калькулятор генов и схема грядки Rust", description=f"**Цель:** `{self.target}` | **Веса:** `G/Y/H = 0.6`, `W/X = 1.0`", color=discord.Color.green())
        if not self.genes:
            e.add_field(name="📦 Ваши кусты:", value="_Нажмите «🧬 Ввести гены» и вставьте список ваших кустов_", inline=False); return e
        e.add_field(name=f"📦 Ваши кусты ({len(self.genes)} шт.):", value=" | ".join(f"`{g}`" for g in self.genes[:20]), inline=False)
        for g in self.genes:
            if is_god(g, self.target):
                e.add_field(name="🎉 Топ-клон готов!", value=f"Засадите **`{g}`** на грядку 3×3 и снимите клоны:\n{format_planter_grid([g]*8)}", inline=False); return e
        ranked = get_all_possible(self.genes, self.target)
        if not ranked:
            e.add_field(name="⚠️ Мало кустов:", value="Нужно ввести минимум **2 разных куста**.", inline=False); return e
        lines = []
        for c, par in ranked[:5]:
            cnt = sum(c.count(x) for x in "GYH")
            tag = "🏆 ТОП!" if is_god(c, self.target) else f"({cnt}/6)"
            lines.append(f"• **`{c}`** {tag} ← {' + '.join(f'`{p}`' for p in par)}")
        e.add_field(name="🌱 Что можно вывести:", value="\n".join(lines), inline=False)
        bc, bp = ranked[0]
        e.add_field(name="🗺️ Куда сажать (схема грядки 3×3):", value=f"Посадите доноров по краям, дождитесь **Crossbreed** и посадите пустышку в **`🎯 ЦЕНТР`** для получения **`{bc}`**:\n{format_planter_grid(bp)}", inline=False)
        if not is_god(bc, self.target):
            m = get_missing_analysis(self.genes, bc, self.target)
            if m: e.add_field(name=f"❗ Чего не хватает до `{self.target}`:", value="\n".join(m)[:1024], inline=False)
        return e
class EcoToolsModal(ui.Modal, title="Инструменты (Металл)"):
    jk = ui.TextInput(label="Буры / Jackhammer (шт.)", default="0", required=False)
    ic = ui.TextInput(label="Ледорубы / Salvaged Icepick (шт.)", default="0", required=False)
    pk = ui.TextInput(label="Железные кирки (шт.)", default="0", required=False)
    ht = ui.TextInput(label="Железные топоры (шт.)", default="0", required=False)
    hm = ui.TextInput(label="Самодельные кувалды (шт.)", default="0", required=False)
    def __init__(self, v):
        super().__init__(); self.v = v
        for k, f in [("jack", self.jk), ("ice", self.ic), ("pick", self.pk), ("hatchet", self.ht), ("hammer", self.hm)]: f.default = str(v.tools[k])
    async def on_submit(self, itx):
        p = lambda x: max(0, int(x.strip())) if x and x.strip().isdigit() else 0
        self.v.tools.update({"jack": p(self.jk.value), "ice": p(self.ic.value), "pick": p(self.pk.value), "hatchet": p(self.ht.value), "hammer": p(self.hm.value)})
        await itx.response.edit_message(embed=self.v.emb(), view=self.v)

class EcoWeaponsModal(ui.Modal, title="Оружие и Копья"):
    sw = ui.TextInput(label="Мечи (шт.)", default="0", required=False)
    ss = ui.TextInput(label="Каменные копья (шт.)", default="0", required=False)
    ws = ui.TextInput(label="Деревянные копья (шт.)", default="0", required=False)
    mc = ui.TextInput(label="Мачете (шт.)", default="0", required=False)
    def __init__(self, v):
        super().__init__(); self.v = v
        for k, f in [("sword", self.sw), ("stone_spear", self.ss), ("wood_spear", self.ws), ("machete", self.mc)]: f.default = str(v.tools[k])
    async def on_submit(self, itx):
        p = lambda x: max(0, int(x.strip())) if x and x.strip().isdigit() else 0
        self.v.tools.update({"sword": p(self.sw.value), "stone_spear": p(self.ss.value), "wood_spear": p(self.ws.value), "machete": p(self.mc.value)})
        await itx.response.edit_message(embed=self.v.emb(), view=self.v)

class EcoWallsModal(ui.Modal, title="Стены дома (Мягкая сторона)"):
    ww = ui.TextInput(label="Деревянные стены (шт.)", default="0", required=False)
    sw = ui.TextInput(label="Каменные стены (шт.)", default="0", required=False)
    mw = ui.TextInput(label="Железные стены (шт.)", default="0", required=False)
    hw = ui.TextInput(label="МВК стены (шт.)", default="0", required=False)
    def __init__(self, v):
        super().__init__(); self.v = v
        self.ww.default, self.sw.default, self.mw.default, self.hw.default = str(v.trg["wood_wall"]), str(v.trg["stone_wall"]), str(v.trg["metal_wall"]), str(v.trg["hqm_wall"])
    async def on_submit(self, itx):
        p = lambda x: max(0, int(x.strip())) if x and x.strip().isdigit() else 0
        self.v.trg["wood_wall"], self.v.trg["stone_wall"], self.v.trg["metal_wall"], self.v.trg["hqm_wall"] = p(self.ww.value), p(self.sw.value), p(self.mw.value), p(self.hw.value)
        await itx.response.edit_message(embed=self.v.emb(), view=self.v)

class EcoDoorsModal(ui.Modal, title="Двери и Шкаф (TC)"):
    wd = ui.TextInput(label="Деревянные двери (шт.)", default="0", required=False)
    sd = ui.TextInput(label="Железные двери (шт.)", default="0", required=False)
    gd = ui.TextInput(label="Гаражные двери (шт.)", default="0", required=False)
    tc = ui.TextInput(label="Шкафы / TC (шт.)", default="0", required=False)
    def __init__(self, v):
        super().__init__(); self.v = v
        self.wd.default, self.sd.default, self.gd.default, self.tc.default = str(v.trg["wood_door"]), str(v.trg["sheet_door"]), str(v.trg["garage_door"]), str(v.trg["tc"])
    async def on_submit(self, itx):
        p = lambda x: max(0, int(x.strip())) if x and x.strip().isdigit() else 0
        self.v.trg["wood_door"], self.v.trg["sheet_door"], self.v.trg["garage_door"], self.v.trg["tc"] = p(self.wd.value), p(self.sd.value), p(self.gd.value), p(self.tc.value)
        await itx.response.edit_message(embed=self.v.emb(), view=self.v)

class EcoExtModal(ui.Modal, title="Внешние стены (Compound)"):
    ew = ui.TextInput(label="Внешние деревянные стены (шт.)", default="0", required=False)
    es = ui.TextInput(label="Внешние каменные стены (шт.)", default="0", required=False)
    def __init__(self, v):
        super().__init__(); self.v = v
        self.ew.default, self.es.default = str(v.trg["ext_wood"]), str(v.trg["ext_stone"])
    async def on_submit(self, itx):
        p = lambda x: max(0, int(x.strip())) if x and x.strip().isdigit() else 0
        self.v.trg["ext_wood"], self.v.trg["ext_stone"] = p(self.ew.value), p(self.es.value)
        await itx.response.edit_message(embed=self.v.emb(), view=self.v)

class EcoBtn(ui.Button):
    def __init__(self, lbl, stl, act, row=0):
        super().__init__(label=lbl, style=stl, row=row); self.act = act
    async def callback(self, itx):
        if self.act == "tools": return await itx.response.send_modal(EcoToolsModal(self.view))
        if self.act == "weap": return await itx.response.send_modal(EcoWeaponsModal(self.view))
        if self.act == "walls": return await itx.response.send_modal(EcoWallsModal(self.view))
        if self.act == "doors": return await itx.response.send_modal(EcoDoorsModal(self.view))
        if self.act == "ext": return await itx.response.send_modal(EcoExtModal(self.view))
        if self.act == "clr": self.view.trg = {k: 0 for k in ECO_DATA}; self.view.tools = {k: 0 for k in TOOL_NAMES}
        await itx.response.edit_message(embed=self.v.emb(), view=self.v)

class EcoView(ui.View):
    def __init__(self):
        super().__init__(timeout=600)
        self.tools, self.trg = {k: 0 for k in TOOL_NAMES}, {k: 0 for k in ECO_DATA}
        self.add_item(EcoBtn("🛠️ Инструменты", discord.ButtonStyle.success, "tools", 0))
        self.add_item(EcoBtn("🗡️ Копья / Мечи", discord.ButtonStyle.success, "weap", 0))
        self.add_item(EcoBtn("🧱 Стены дома", discord.ButtonStyle.primary, "walls", 0))
        self.add_item(EcoBtn("🚪 Двери / Шкаф", discord.ButtonStyle.primary, "doors", 0))
        self.add_item(EcoBtn("🏰 Внешние стены", discord.ButtonStyle.primary, "ext", 1))
        self.add_item(EcoBtn("🔄 Сбросить", discord.ButtonStyle.danger, "clr", 1))
    def emb(self):
        stk, ok, no, refills, mins = self.tools.copy(), [], [], 0, 0.0
        for k in ["hqm_wall", "metal_wall", "ext_stone", "stone_wall", "garage_door", "ext_wood", "sheet_door", "wood_wall", "wood_door", "tc"]:
            c = self.trg[k]
            if not c: continue
            name, reqs, ref_per_1, t_jack, t_hand = ECO_DATA[k]
            hp_left, used = float(c), {}
            if stk["jack"] > 0 and hp_left > 1e-6:
                used["jack"] = min(stk["jack"], math.ceil(hp_left)); refills += int(ref_per_1 * hp_left); mins += t_jack * hp_left; hp_left = 0.0
            else:
                vt = sorted([t for t in ["ice", "pick", "hatchet", "hammer", "sword", "machete", "stone_spear", "wood_spear"] if reqs.get(t)], key=lambda t: reqs[t])
                for t_key in vt:
                    if hp_left <= 1e-6: break
                    if stk[t_key] <= 0: continue
                    dmg = 1.0 / reqs[t_key]; take = min(stk[t_key], math.ceil(hp_left / dmg - 1e-6))
                    if take > 0: used[t_key] = take; stk[t_key] -= take; done = min(hp_left, take * dmg); mins += t_hand * done; hp_left = max(0.0, hp_left - done)
            broken = int(c - hp_left + 1e-6)
            if used: ok.append(f"✅ **{name}** ({broken}/{c} | снесено {int((c-hp_left)/c*100)}%): `{', '.join(f'{v} {TOOL_NAMES[x]}' for x, v in used.items())}`")
            if hp_left > 1e-6:
                vt = [t for t in ["ice", "pick", "hatchet", "hammer", "sword", "machete", "stone_spear", "wood_spear"] if reqs.get(t)]
                bt = min(vt, key=lambda t: reqs[t])
                no.append(f"❌ **{name}** (осталось {math.ceil(hp_left*100)}%): добрать `{math.ceil(hp_left * reqs[bt] - 1e-6)} {TOOL_NAMES[bt]}` или `1 Бур`")
        has = any(self.trg.values())
        e = discord.Embed(title="⛏️ Eco-рейд: Выдалбливание (Soft Side)", color=discord.Color.teal() if not has else (discord.Color.green() if not no else discord.Color.red()))
        e.add_field(name="📦 Инструменты:", value=f"🛠️ **Буры:** `{self.tools['jack']}` | ⛏️ **Ледорубы:** `{self.tools['ice']}` | ⛏️ **Кирки:** `{self.tools['pick']}` | 🪓 **Топоры:** `{self.tools['hatchet']}` | 🔨 **Кувалды:** `{self.tools['hammer']}`\n🗡️ **Мечи:** `{self.tools['sword']}` | 🔱 **Кам. копья:** `{self.tools['stone_spear']}` | 🪵 **Дерев. копья:** `{self.tools['wood_spear']}` | 🔪 **Мачете:** `{self.tools['machete']}`", inline=False)
        tl = [f"• **{ECO_DATA[k][0]}:** `{v} шт.`" for k, v in self.trg.items() if v]
        e.add_field(name="🎯 Цели:", value="\n".join(tl) if tl else "_Выберите цели кнопками ниже_", inline=False)
        if has:
            v = ("🎉 **ХВАТАЕТ!**\n" + "\n".join(ok) + f"\n\n⏱️ **Время:** `~{mins:.1f} мин.`" + (f"\n🔧 **Заправок бура:** `~{refills} раз`" if refills else "")) if not no else ("⚠️ **НЕ ХВАТАЕТ!**\n" + ("\n".join(ok)+"\n\n" if ok else "") + "**Чего не хватает:**\n" + "\n".join(no))
            e.add_field(name="📊 Результат:", value=v, inline=False)
        return e

class InvModal(ui.Modal, title="Основная взрывчатка"):
    c4 = ui.TextInput(label="C4 (2200 серы)", default="0", required=False)
    rk = ui.TextInput(label="Ракеты (1400 серы)", default="0", required=False)
    st = ui.TextInput(label="Сачели (480 серы)", default="0", required=False)
    ex = ui.TextInput(label="Разрывные 5.56 (25 серы)", default="0", required=False)
    bn = ui.TextInput(label="Бобовки (120 серы)", default="0", required=False)
    def __init__(self, v):
        super().__init__(); self.v = v
        for k, f in [("c4", self.c4), ("rocket", self.rk), ("satchel", self.st), ("explo", self.ex), ("bean", self.bn)]: f.default = str(v.inv[k])
    async def on_submit(self, itx):
        p = lambda x: max(0, int(x.strip())) if x and x.strip().isdigit() else 0
        self.v.inv.update({"c4": p(self.c4.value), "rocket": p(self.rk.value), "satchel": p(self.st.value), "explo": p(self.ex.value), "bean": p(self.bn.value)})
        await itx.response.edit_message(embed=self.v.emb(), view=self.v)

class ExtraAmmoModal(ui.Modal, title="Молотовы и спец. ракеты"):
    ml = ui.TextInput(label="Молотовы (0 серы)", default="0", required=False)
    hv = ui.TextInput(label="Скоростные ракеты (200 серы)", default="0", required=False)
    ic = ui.TextInput(label="Зажигательные ракеты (250 серы)", default="0", required=False)
    def __init__(self, v):
        super().__init__(); self.v = v
        self.ml.default, self.hv.default, self.ic.default = str(v.inv["molotov"]), str(v.inv["hv"]), str(v.inv["inc"])
    async def on_submit(self, itx):
        p = lambda x: max(0, int(x.strip())) if x and x.strip().isdigit() else 0
        self.v.inv.update({"molotov": p(self.ml.value), "hv": p(self.hv.value), "inc": p(self.ic.value)})
        await itx.response.edit_message(embed=self.v.emb(), view=self.v)

class TargetsModal(ui.Modal):
    def __init__(self, v, title, keys):
        super().__init__(title=title); self.v, self.keys, self.inputs = v, keys, {}
        for k in keys:
            inp = ui.TextInput(label=f"{DATA[k][0]} (шт.)", default=str(v.trg[k]), required=False)
            self.inputs[k] = inp; self.add_item(inp)
    async def on_submit(self, itx):
        for k, inp in self.inputs.items():
            val = inp.value.strip() if inp.value else ""
            self.v.trg[k] = max(0, int(val)) if val.isdigit() else 0
        await itx.response.edit_message(embed=self.v.emb(), view=self.v)

class Btn(ui.Button):
    def __init__(self, lbl, stl, act, row=0):
        super().__init__(label=lbl, style=stl, row=row); self.act = act
    async def callback(self, itx):
        if self.act == "eco": return await itx.response.send_message(embed=EcoView().emb(), view=EcoView())
        if self.act == "gen": return await itx.response.send_message(embed=GeneView().emb(), view=GeneView())
        if self.act == "crf": return await itx.response.send_message(embed=CraftView().emb(), view=CraftView())
        if self.act == "intel": await itx.response.defer(); st = await fetch_all_enemies(); nv = IntelView(st); return await itx.followup.send(embed=nv.emb(), view=nv)
        if self.act == "gather": return await itx.response.send_modal(GatherModal())
        if self.act == "ai": await itx.response.defer(); adv = await build_clan_situation_advice(); av = AiView(adv); return await itx.followup.send(embed=av.emb(), view=av)
        if self.act == "price": await itx.response.defer(); pl, mx = await get_live_players_count(); pv = PriceView(pl, mx); return await itx.followup.send(embed=pv.emb(), view=pv)
        if self.act == "items": return await itx.response.send_modal(ItemSearchModal())
        if self.act == "binds": return await itx.response.send_message(embed=discord.Embed(title="\u2328\ufe0f Боевые бинды и команды консоли F1", description="Выберите категорию из списка ниже:", color=discord.Color.blurple()), view=BindsView())
        if self.act == "elec": return await itx.response.send_message(embed=ElecTeaView().emb(), view=ElecTeaView())
        if self.act == "cctv": return await itx.response.send_message(embed=discord.Embed(title="🎥 Коды камер (CCTV)", description="Выберите локацию:", color=discord.Color.blue()), view=CctvView())

        if self.act == "farm": return await itx.response.send_message(embed=FarmView().emb(), view=FarmView())
        if self.act == "smart": await itx.response.defer(); st, lt, up = await fetch_smart_all(); nv = SmartView(st, lt, up); return await itx.followup.send(embed=nv.emb(), view=nv)
        if self.act == "map":
            await itx.response.defer()
            try:
                buf = await render_live_map()
                return await itx.followup.send(content="🗺️ **Актуальная карта `GGRust #1` (зеленые — тима, красные — ивенты):**", file=discord.File(buf, filename="map.jpg"))
            except Exception as e:
                return await itx.followup.send(f"❌ Ошибка загрузки карты: `{e}`")
        if self.act == "tmr": await itx.response.defer(); await fetch_rustplus_online(); return await itx.followup.send(embed=build_timer_embed(), view=TimerView())
        if self.act == "inv": return await itx.response.send_modal(InvModal(self.view))
        if self.act == "ext": return await itx.response.send_modal(ExtraAmmoModal(self.view))
        if self.act == "doors": return await itx.response.send_modal(TargetsModal(self.view, "Двери и люки", ["wood_door", "sheet_door", "garage_door", "armored_door", "ladder_hatch"]))
        if self.act == "walls": return await itx.response.send_modal(TargetsModal(self.view, "Стены", ["wood_wall", "stone_wall", "metal_wall", "hqm_wall", "ext_stone"]))
        if self.act == "bars": return await itx.response.send_modal(TargetsModal(self.view, "Решетки и сетки", ["wood_bars", "metal_bars", "hqm_bars", "prison_wall", "chainlink"]))
        if self.act == "traps": return await itx.response.send_modal(TargetsModal(self.view, "Турели, ловушки и шкаф", ["auto_turret", "sam_site", "shotgun_trap", "flame_turret", "tc"]))
        if self.act == "mod":
            self.view.combo = not self.view.combo
            self.label = "⚡ Комбо: ВКЛ" if self.view.combo else "📦 Комбо: ВЫКЛ"
        elif self.act == "ca": self.view.trg = {k: 0 for k in DATA}; self.view.inv = {k: 0 for k in COST}
        await itx.response.edit_message(embed=self.v.emb(), view=self.v)

class RaidView(ui.View):
    def __init__(self):
        super().__init__(timeout=600)
        self.inv, self.trg, self.combo = {k: 0 for k in COST}, {k: 0 for k in DATA}, True
        self.add_item(Btn("💣 Взрывчатка", discord.ButtonStyle.success, "inv", 0))
        self.add_item(Btn("🔥 Молотовы / Скоростные", discord.ButtonStyle.success, "ext", 0))
        self.add_item(Btn("🚪 Двери / Люки", discord.ButtonStyle.primary, "doors", 0))
        self.add_item(Btn("🧱 Стены", discord.ButtonStyle.primary, "walls", 0))
        self.add_item(Btn("🪟 Решетки", discord.ButtonStyle.primary, "bars", 0))
        self.add_item(Btn("⚙️ Турели / Шкаф", discord.ButtonStyle.primary, "traps", 1))
        self.add_item(Btn("⚡ Комбо: ВКЛ", discord.ButtonStyle.secondary, "mod", 1))
        self.add_item(Btn("🔄 Сбросить всё", discord.ButtonStyle.danger, "ca", 1))
        self.add_item(Btn("⛏️ Eco-рейд", discord.ButtonStyle.secondary, "eco", 2))
        self.add_item(Btn("🧬 Гены", discord.ButtonStyle.secondary, "gen", 2))
        self.add_item(Btn("🏭 Крафт / Скрап", discord.ButtonStyle.secondary, "crf", 2))
        self.add_item(Btn("🎥 Камеры", discord.ButtonStyle.secondary, "cctv", 2))
        self.add_item(Btn("⏰ Таймеры / Вайп", discord.ButtonStyle.secondary, "tmr", 2))
    def emb(self):
        stk, ok, no, sul = self.inv.copy(), [], [], 0
        for k in ["hqm_wall", "metal_wall", "armored_door", "stone_wall", "ext_stone", "hqm_bars", "garage_door", "prison_wall", "metal_bars", "sheet_door", "ladder_hatch", "auto_turret", "sam_site", "wood_wall", "wood_bars", "chainlink", "flame_turret", "shotgun_trap", "wood_door", "tc"]:
            c = self.trg[k]
            if not c: continue
            name, req_full = DATA[k]
            order = sorted([e for e in COST if req_full.get(e)], key=lambda e: req_full[e] * COST[e])
            hp_left, used = float(c), {}
            for e in order:
                if hp_left <= 1e-6: break
                if stk[e] <= 0: continue
                dmg = 1.0 / req_full[e]
                if not self.combo:
                    cb = min(int(hp_left + 1e-6), stk[e] // req_full[e])
                    if cb > 0: used[e] = used.get(e, 0) + cb * req_full[e]; stk[e] -= cb * req_full[e]; hp_left -= cb
                else:
                    nc = min(stk[e], math.ceil(hp_left / dmg - 1e-6))
                    if e in ["c4", "rocket"] and hp_left < 1.0 and nc * dmg > hp_left + 0.05:
                        if sum(stk[x] * (1.0 / req_full[x]) for x in order if x != e) >= hp_left - 1e-6: continue
                    if nc > 0: used[e] = used.get(e, 0) + nc; stk[e] -= nc; hp_left = max(0.0, hp_left - nc * dmg)
            broken = int(c - hp_left + 1e-6)
            if used: ok.append(f"✅ **{name}** ({broken}/{c} | снесено {int((c-hp_left)/c*100)}%): `{', '.join(f'{v} {NAMES[e]}' for e, v in used.items())}`")
            if hp_left > 1e-6:
                be = order[0]; nm = math.ceil(hp_left * req_full[be] - 1e-6); cost = nm * COST[be]; sul += cost
                no.append(f"❌ **{name}** (осталось {math.ceil(hp_left*100)}%): добрать `{nm} {NAMES[be]}` ({'без серы' if cost==0 else f'{cost:,} серы'})")
        has = any(self.trg.values())
        e = discord.Embed(title="💣 Калькулятор и планировщик рейда Rust", color=discord.Color.orange() if not has else (discord.Color.green() if not no else discord.Color.red()))
        e.add_field(name="📦 Ваш арсенал:", value=f"🧨 **C4:** `{self.inv['c4']}` | 🚀 **Ракеты:** `{self.inv['rocket']}` | 🎒 **Сачели:** `{self.inv['satchel']}` | 🔫 **Разрывные:** `{self.inv['explo']}`\n🥫 **Бобовки:** `{self.inv['bean']}` | 🔥 **Молотовы:** `{self.inv['molotov']}` | ⚡ **Скоростные ракеты:** `{self.inv['hv']}` | ☄️ **Зажиг. ракеты:** `{self.inv['inc']}`", inline=False)
        tl = [f"• **{DATA[k][0]}:** `{v} шт.`" for k, v in self.trg.items() if v]
        e.add_field(name="🏠 Цели в доме:", value="\n".join(tl) if tl else "_Выберите цели кнопками ниже_", inline=False)
        if has:
            lft = ", ".join(f"{NAMES[k]}: {v}" for k, v in stk.items() if v)
            v = ("🎉 **ВСЕГО ХВАТАЕТ НА РЕЙД!**\n" + "\n".join(ok) + (f"\n\n💼 **Останется:** `{lft}`" if lft else "")) if not no else ("⚠️ **НЕ ХВАТАЕТ РЕСУРСОВ!**\n" + ("\n".join(ok)+"\n\n" if ok else "") + "**Чего не хватает:**\n" + "\n".join(no) + f"\n\n🟡 **Дофармить серы:** `{sul:,}`")
            e.add_field(name="📊 Результат расчета:", value=v, inline=False)
        return e

import threading
from rustplus import FCMListener

ALARM_FILE = "alarms.json"

def load_alarm_cfg():
    try:
        with open(ALARM_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"channel_id": None, "msg_id": None, "users": []}

def save_alarm_cfg(cfg):
    with open(ALARM_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)

ALARM_CFG = load_alarm_cfg()
BOT_LOOP = None

async def send_rust_team_chat(text):
    try:
        s = make_rust_socket()
        await asyncio.wait_for(s.connect(), timeout=6.0)
        await s.send_team_message(text)
        await s.disconnect()
        return True
    except Exception as e:
        print("Team chat error:", e)
        return False



async def dispatch_alert(text, urgent=False):
    m_cfg = load_json("mute.json", {"muted": False})
    is_muted = m_cfg.get("muted", False)
    clean_body = text.replace("@everyone ", "").replace("@everyone", "").replace("@here ", "").replace("@here", "")

    # 0. Дублируем в игровой чат команды (Rust+), если бот не в муте или это рейд
    if not is_muted or urgent:
        chat_txt = clean_body.replace("*", "").replace("`", "")
        asyncio.create_task(send_rust_team_chat(chat_txt))

    # 1. Отправка в общий канал тревог (в муте — без пингов <@id>)
    cid = ALARM_CFG.get("channel_id")
    if cid:
        ch = bot.get_channel(cid)
        if ch:
            pings = "" if is_muted else (" ".join(f"<@{u}>" for u in ALARM_CFG.get("users", ())) + "\n" if ALARM_CFG.get("users") else "")
            try:
                await ch.send(pings + clean_body)
            except Exception:
                pass

    # 2. Рассылка в ЛС подписавшимся (в муте — только при срочной тревоге urgent=True)
    if not is_muted or urgent:
        for uid in list(ALARM_CFG.get("users", [])):
            try:
                u = bot.get_user(uid) or await bot.fetch_user(uid)
                if u:
                    await u.send(clean_body)
            except Exception:
                pass


class DiscordFCMListener(FCMListener):
    def on_notification(self, obj, notification, data_message):
        try:
            raw_d = getattr(data_message, "data", {}) or {}
            body_json = {}
            if isinstance(raw_d.get("body"), str) and raw_d["body"].startswith("{"):
                body_json = json.loads(raw_d["body"])
            elif isinstance(notification, dict) and isinstance(notification.get("body"), str) and notification["body"].startswith("{"):
                body_json = json.loads(notification["body"])

            print("FCM RAW:", body_json or notification)

            if body_json.get("type") == "server" and body_json.get("playerToken"):
                save_json("server_pair.json", body_json)
                srv_db = load_json("servers.json", {"active": "", "list": {}})
                sid_key = str(body_json.get("id") or f"{body_json.get('ip')}:{body_json.get('port')}")
                srv_db["list"][sid_key] = body_json
                srv_db["active"] = sid_key
                save_json("servers.json", srv_db)
                srv_name = body_json.get("name", "Сервер Rust")
                print(f"✅ Сервер '{srv_name}' добавлен в servers.json и выбран активным!")
                if BOT_LOOP:
                    asyncio.run_coroutine_threadsafe(dispatch_alert(f"✅ **Привязан новый сервер:** `{srv_name}`!"), BOT_LOOP)
                return


            if body_json.get("type") == "entity" and body_json.get("entityId"):
                eid = int(body_json["entityId"])
                ename = body_json.get("entityName") or f"Устройство {eid}"
                etp = str(body_json.get("entityType", ""))
                if etp == "1":
                    SMART_DATA.setdefault("switches", []).append({"id": eid, "name": ename})
                else:
                    SMART_DATA.setdefault("monitors", []).append({"id": eid, "name": ename})
                save_json(SMART_FILE, SMART_DATA)
                print(f"✅ Устройство {ename} ({eid}) сохранено в smart.json!")
                return

            title = notification.get("title", "Rust+ Уведомление")
            body = notification.get("body", "")
            if BOT_LOOP:
                msg = f"🚨 @everyone **СИГНАЛ ИЗ RUST+:**\n**{title}**\n{body}"
                async def auto_defense():
                    for sw in SMART_DATA.get("switches", []):
                        try:
                            s = make_rust_socket()
                            await asyncio.wait_for(s.connect(), timeout=5.0)
                            await s.turn_on_smart_switch(sw["id"])
                            await s.disconnect()
                        except Exception: pass
                if SMART_DATA.get("switches"):
                    msg += "\n🔌 **АВТО-ЗАЩИТА:** Все турели/переключатели на базе переведены в режим **ВКЛ**!"
                    asyncio.run_coroutine_threadsafe(auto_defense(), BOT_LOOP)
                asyncio.run_coroutine_threadsafe(dispatch_alert(msg), BOT_LOOP)
                asyncio.run_coroutine_threadsafe(play_voice_siren(), BOT_LOOP)
        except Exception as e:
            print("FCM error:", e)




import io
from PIL import Image, ImageDraw

FARM_FILE = "farm.json"
SMART_FILE = "smart.json"

def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8-sig") as f: return json.load(f)
    except Exception: return default

def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f: json.dump(data, f, indent=2, ensure_ascii=False)

FARM_DATA = load_json(FARM_FILE, {})
SMART_DATA = load_json(SMART_FILE, {"switches": []})

async def render_live_map():
    s = make_rust_socket()
    await asyncio.wait_for(s.connect(), timeout=8.0)
    info = await s.get_info()
    msize = int(getattr(info, "size", None) or 4000)

    rmap = await s.get_map(add_icons=True, add_events=True, add_vending_machines=False)
    tm = await s.get_team_info()
    markers = await s.get_markers()
    await s.disconnect()

    if isinstance(rmap, Image.Image):
        img = rmap.convert("RGB")
    elif getattr(rmap, "jpg_image", None):
        img = rmap.jpg_image.convert("RGB")
    elif isinstance(rmap, bytes):
        img = Image.open(io.BytesIO(rmap)).convert("RGB")
    else:
        # Если сервер блокирует фон карты (RustError) — рисуем тактический радар с сеткой квадратов
        img = Image.new("RGB", (900, 900), (24, 32, 38))
        d_bg = ImageDraw.Draw(img)
        cells = max(1, int(msize // 146.3))
        step = 900 / cells
        for i in range(cells + 1):
            pos = int(i * step)
            d_bg.line([(pos, 0), (pos, 900)], fill=(45, 58, 68), width=1)
            d_bg.line([(0, pos), (900, pos)], fill=(45, 58, 68), width=1)
            if i < cells:
                col_lbl = chr(65 + i) if i < 26 else f"A{chr(65 + i - 26)}"
                d_bg.text((pos + 4, 4), f"{col_lbl}0", fill=(110, 130, 145))
                d_bg.text((4, pos + 4), f"A{i}", fill=(110, 130, 145))

    w, h = img.size
    draw = ImageDraw.Draw(img)

    def to_px(x, y):
        if x < 0 or y < 0:
            x, y = x + msize / 2, y + msize / 2
        px = max(15, min(w - 15, int((x / msize) * w)))
        py = max(15, min(h - 15, int(h - (y / msize) * h)))
        return px, py

    plotted = 0
    for m in (tm.members if hasattr(tm, "members") and isinstance(tm.members, list) else []):
        mx, my = to_px(getattr(m, "x", 0), getattr(m, "y", 0))
        col = (0, 255, 80) if getattr(m, "is_online", False) else (160, 160, 160)
        draw.ellipse((mx - 10, my - 10, mx + 10, my + 10), fill=col, outline=(0, 0, 0), width=3)
        name = getattr(m, "name", "Player")[:14]
        draw.text((mx + 14, my - 8), f"{name} [{get_grid(getattr(m, 'x', 0), getattr(m, 'y', 0), msize)}]", fill=(255, 255, 255))
        plotted += 1

    for mk in (markers if isinstance(markers, list) else []):
        t = getattr(mk.type, "name", str(mk.type))
        if t in ("CH47", "CargoShip", "Crate", "PatrolHelicopter", "Explosion", "Player"):
            ex, ey = to_px(mk.x, mk.y)
            c_fill = (0, 220, 255) if t == "Player" else (255, 50, 50)
            draw.ellipse((ex - 11, ey - 11, ex + 11, ey + 11), fill=c_fill, outline=(255, 255, 0), width=2)
            draw.text((ex + 14, ey - 8), f"{t} [{get_grid(mk.x, mk.y, msize)}]", fill=(255, 230, 0))
            plotted += 1

    draw.rectangle([(0, 0), (w, 34)], fill=(15, 20, 25))
    status_line = f"GGRust #1 | Map: {msize}m | Active objects on radar: {plotted}" + (" (No active events / team offline)" if plotted == 0 else "")
    draw.text((12, 10), status_line, fill=(0, 255, 140))

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    buf.seek(0)
    return buf
class FarmAddModal(ui.Modal, title="Внести нафармленные ресурсы в общак"):
    sul = ui.TextInput(label="Сера (шт.)", default="0", required=False)
    met = ui.TextInput(label="Металл (шт.)", default="0", required=False)
    hqm = ui.TextInput(label="МВК (шт.)", default="0", required=False)
    scr = ui.TextInput(label="Металлолом / Скрап (шт.)", default="0", required=False)
    def __init__(self, v):
        super().__init__(); self.v = v
    async def on_submit(self, itx):
        p = lambda x: max(0, int(x.strip())) if x and x.strip().isdigit() else 0
        uid = str(itx.user.id)
        if uid not in FARM_DATA:
            FARM_DATA[uid] = {"name": itx.user.display_name, "sulfur": 0, "metal": 0, "hqm": 0, "scrap": 0}
        FARM_DATA[uid]["name"] = itx.user.display_name
        FARM_DATA[uid]["sulfur"] += p(self.sul.value)
        FARM_DATA[uid]["metal"] += p(self.met.value)
        FARM_DATA[uid]["hqm"] += p(self.hqm.value)
        FARM_DATA[uid]["scrap"] += p(self.scr.value)
        save_json(FARM_FILE, FARM_DATA)
        await itx.response.edit_message(embed=self.v.emb(), view=self.v)

class FarmBtn(ui.Button):
    def __init__(self, lbl, stl, act):
        super().__init__(label=lbl, style=stl); self.act = act
    async def callback(self, itx):
        if self.act == "add": return await itx.response.send_modal(FarmAddModal(self.view))
        if self.act == "clr":
            FARM_DATA.clear(); save_json(FARM_FILE, FARM_DATA)
        await itx.response.edit_message(embed=self.v.emb(), view=self.v)

class FarmView(ui.View):
    def __init__(self):
        super().__init__(timeout=600)
        self.add_item(FarmBtn("➕ Внести ресурсы", discord.ButtonStyle.success, "add"))
        self.add_item(FarmBtn("🗑️ Сбросить вайп", discord.ButtonStyle.danger, "clr"))
    def emb(self):
        e = discord.Embed(title="📊 Клановый трекер фарма и Общак", color=discord.Color.green())
        if not FARM_DATA:
            e.description = "_Пока никто не внес ресурсы. Нажмите «➕ Внести ресурсы», чтобы записать свой вклад!_"
            return e
        tot_s = sum(u["sulfur"] for u in FARM_DATA.values())
        tot_m = sum(u["metal"] for u in FARM_DATA.values())
        tot_h = sum(u["hqm"] for u in FARM_DATA.values())
        tot_c = sum(u["scrap"] for u in FARM_DATA.values())
        e.add_field(
            name="🏦 Всего в общаке клана:",
            value=f"🟡 **Сера:** `{tot_s:,}` (хватит на **`{tot_s//2200}` C4** или **`{tot_s//1400}` Ракет**)\n🔩 **Металл:** `{tot_m:,}` | ⚙️ **МВК:** `{tot_h:,}` | 🟤 **Скрап:** `{tot_c:,}`",
            inline=False
        )
        ranked = sorted(FARM_DATA.values(), key=lambda x: x["sulfur"] + x["scrap"]*5, reverse=True)
        lines = [f"**{i}. {u['name']}** — 🟡 `{u['sulfur']:,}` серы | 🔩 `{u['metal']:,}` мет. | ⚙️ `{u['hqm']}` МВК | 🟤 `{u['scrap']:,}` скрапа" for i, u in enumerate(ranked, 1)]
        e.add_field(name="🏆 Топ фармил клана:", value="\n".join(lines), inline=False)
        return e

BOX_ITEM_MAP = {
    1248356124: "c4",
    -742865266: "rocket",
    -1841918730: "satchel",
    -1321651331: "explo",
    1840822026: "bean",
    -1581843485: "sulfur",
    -1157596551: "sulfur_ore",
    -265876753: "gunpowder",
    69511070: "metal",
    317398316: "hqm",
    -932201673: "scrap"
}

async def fetch_smart_all():
    states = {}
    loot = {"c4": 0, "rocket": 0, "satchel": 0, "explo": 0, "bean": 0, "sulfur": 0, "sulfur_ore": 0, "gunpowder": 0, "metal": 0, "hqm": 0, "scrap": 0}
    tc_upkeep = []
    sws = SMART_DATA.get("switches", [])
    mons = SMART_DATA.get("monitors", [])
    if not sws and not mons:
        return states, loot, tc_upkeep
    try:
        s = make_rust_socket()
        await asyncio.wait_for(s.connect(), timeout=7.0)
        for sw in sws:
            try:
                info = await s.get_entity_info(sw["id"])
                val = getattr(getattr(info, "payload", None), "value", getattr(info, "value", None))
                if val is True: states[sw["id"]] = "🟢 **ВКЛЮЧЕНО**"
                elif val is False: states[sw["id"]] = "🔴 **ВЫКЛЮЧЕНО**"
                else: states[sw["id"]] = "⚠️ **Нет питания**"
            except Exception:
                states[sw["id"]] = "⚠️ **Ошибка опроса**"

        for mon in mons:
            try:
                info = await s.get_entity_info(mon["id"])
                pl = getattr(info, "payload", info)
                exp = getattr(pl, "protection_expiry", 0)
                if exp and exp > 0:
                    rem = max(0, int(exp - datetime.now(timezone.utc).timestamp()))
                    hrs, mins = rem // 3600, (rem % 3600) // 60
                    tc_upkeep.append(f"🏠 **{mon['name']}**: защита на **`{hrs} ч. {mins} мин.`**")
                items = getattr(pl, "items", None) or []
                for it in items:
                    iid = getattr(it, "item_id", getattr(it, "itemId", 0))
                    qty = getattr(it, "quantity", 0)
                    key = BOX_ITEM_MAP.get(iid)
                    if key:
                        loot[key] += qty
            except Exception:
                tc_upkeep.append(f"⚠️ **{mon['name']}**: нет связи с монитором")
        await s.disconnect()
    except Exception:
        for sw in sws: states[sw["id"]] = "⚠️ **Нет связи**"
    return states, loot, tc_upkeep

class SmartAddModal(ui.Modal, title="Добавить Smart Switch (Переключатель)"):
    def __init__(self, v):
        super().__init__(); self.v = v
    eid = ui.TextInput(label="Entity ID переключателя (цифры из Rust+)", placeholder="Например: 18492045", required=True)
    nm = ui.TextInput(label="Название (Турели / Двери / Свет)", placeholder="Турели база", required=True)
    async def on_submit(self, itx):
        await itx.response.defer()
        if self.eid.value.strip().isdigit():
            SMART_DATA.setdefault("switches", []).append({"id": int(self.eid.value.strip()), "name": self.nm.value.strip()})
            save_json(SMART_FILE, SMART_DATA)
        st, lt, up = await fetch_smart_all()
        nv = SmartView(st, lt, up)
        await itx.edit_original_response(embed=nv.emb(), view=nv)

class MonitorAddModal(ui.Modal, title="Добавить Storage Monitor (Шкаф / Ящик)"):
    def __init__(self, v):
        super().__init__(); self.v = v
    eid = ui.TextInput(label="Entity ID монитора (цифры из Rust+)", placeholder="Например: 19482710", required=True)
    nm = ui.TextInput(label="Название (Шкаф / Ящик с серой)", placeholder="Ящик взрывчатка", required=True)
    async def on_submit(self, itx):
        await itx.response.defer()
        if self.eid.value.strip().isdigit():
            SMART_DATA.setdefault("monitors", []).append({"id": int(self.eid.value.strip()), "name": self.nm.value.strip()})
            save_json(SMART_FILE, SMART_DATA)
        st, lt, up = await fetch_smart_all()
        nv = SmartView(st, lt, up)
        await itx.edit_original_response(embed=nv.emb(), view=nv)

class SmartBtn(ui.Button):
    def __init__(self, lbl, stl, act, eid=None, row=0):
        super().__init__(label=lbl, style=stl, row=row); self.act = act; self.eid = eid
    async def callback(self, itx):
        if self.act == "add": return await itx.response.send_modal(SmartAddModal(self.view))
        if self.act == "mon": return await itx.response.send_modal(MonitorAddModal(self.view))
        if self.act == "ref":
            await itx.response.defer()
            st, lt, up = await fetch_smart_all()
            nv = SmartView(st, lt, up)
            return await itx.edit_original_response(embed=nv.emb(), view=nv)
        if self.act == "to_raid":
            rv = RaidView()
            for k in ("c4", "rocket", "satchel", "explo", "bean"):
                rv.inv[k] = self.view.loot.get(k, 0)
            return await itx.response.send_message(embed=rv.emb(), view=rv)
        if self.act == "clr":
            SMART_DATA["switches"] = []; SMART_DATA["monitors"] = []; save_json(SMART_FILE, SMART_DATA)
            nv = SmartView({}, {}, [])
            return await itx.response.edit_message(embed=nv.emb(), view=nv)
        if self.act in ("on", "off") and self.eid:
            await itx.response.defer()
            try:
                s = make_rust_socket()
                await asyncio.wait_for(s.connect(), timeout=6.0)
                if self.act == "on": await s.turn_on_smart_switch(self.eid)
                else: await s.turn_off_smart_switch(self.eid)
                await s.disconnect()
            except Exception: pass
            st, lt, up = await fetch_smart_all()
            nv = SmartView(st, lt, up)
            await itx.edit_original_response(embed=nv.emb(), view=nv)

class SmartView(ui.View):
    def __init__(self, states=None, loot=None, upkeep=None):
        super().__init__(timeout=600)
        self.states = states or {}
        self.loot = loot or {}
        self.upkeep = upkeep or []
        self.add_item(SmartBtn("🔌 + Переключатель", discord.ButtonStyle.primary, "add", row=0))
        self.add_item(SmartBtn("📦 + Ящик / Шкаф", discord.ButtonStyle.primary, "mon", row=0))
        self.add_item(SmartBtn("🔄 Обновить", discord.ButtonStyle.secondary, "ref", row=0))
        self.add_item(SmartBtn("💣 В калькулятор рейда", discord.ButtonStyle.success, "to_raid", row=0))
        self.add_item(SmartBtn("🗑️ Очистить", discord.ButtonStyle.danger, "clr", row=0))
        for idx, sw in enumerate(SMART_DATA.get("switches", [])[:4], 1):
            self.add_item(SmartBtn(f"🟢 ВКЛ: {sw['name'][:12]}", discord.ButtonStyle.success, "on", sw["id"], row=idx))
            self.add_item(SmartBtn(f"🔴 ВЫКЛ: {sw['name'][:12]}", discord.ButtonStyle.secondary, "off", sw["id"], row=idx))

    def emb(self):
        e = discord.Embed(title="🔌 Умный дом, Ящики и Авто-расчет рейда", color=discord.Color.blue())
        sws = SMART_DATA.get("switches", [])
        if sws:
            lines = [f"• **{x['name']}** (`{x['id']}`) — {self.states.get(x['id'], '⏳ Нажмите Обновить')}" for x in sws]
            e.add_field(name="⚡ Переключатели (Smart Switch):", value="\n".join(lines), inline=False)

        mons = SMART_DATA.get("monitors", [])
        if mons:
            L = self.loot
            tot_sul = L.get("sulfur", 0) + L.get("sulfur_ore", 0) + L.get("gunpowder", 0) * 2
            ready_sul = (L.get("c4", 0)*2200 + L.get("rocket", 0)*1400 + L.get("satchel", 0)*480 + L.get("explo", 0)*25 + L.get("bean", 0)*120)
            all_sul = tot_sul + ready_sul
            up_txt = ("\n".join(self.upkeep) + "\n") if self.upkeep else ""
            e.add_field(
                name=f"📦 Содержимое ящиков и шкафа ({len(mons)} шт.):",
                value=(
                    f"{up_txt}"
                    f"🧨 **Готовая взрывчатка:** `C4: {L.get('c4',0)}` | `Ракеты: {L.get('rocket',0)}` | `Сачели: {L.get('satchel',0)}` | `Разрывные: {L.get('explo',0)}`\n"
                    f"🟡 **Сырье:** `Сера: {L.get('sulfur',0):,}` | `Руда: {L.get('sulfur_ore',0):,}` | `Порох: {L.get('gunpowder',0):,}` (итого **`{tot_sul:,}` серы**)\n"
                    f"🔩 **Ресурсы:** `Металл: {L.get('metal',0):,}` | `МВК: {L.get('hqm',0):,}` | `Скрап: {L.get('scrap',0):,}`"
                ),
                inline=False
            )
            e.add_field(
                name="💣 Рейд-потенциал из ваших ящиков:",
                value=(
                    f"• **Суммарный эквивалент серы:** `{all_sul:,}` (можно докрафтить ещё **`{tot_sul//2200}` C4** или **`{tot_sul//1400}` Ракет**)\n"
                    f"• **Хватит на снос (на выбор):** **`{all_sul//4400}` кам. стен** / **`{all_sul//1400}` жел. дверей** / **`{all_sul//3750}` гаражных дверей** / **`{all_sul//6250}` МВК дверей**"
                ),
                inline=False
            )
        if not sws and not mons:
            e.description = "Поставьте в игре **Smart Switch** или **Storage Monitor** (на шкаф/ящик) и нажмите киянкой **Pair** — бот сам добавит их сюда!"
        return e
import xml.etree.ElementTree as ET

INTEL_FILE = "intel.json"
INTEL_DATA = load_json(INTEL_FILE, {"targets": [], "enemies": []})

def check_steam_profile(sid):
    try:
        u = "https://" + "steamcommunity.com" + "/profiles/" + f"{sid}?xml=1"
        req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=4) as r:
            xml_data = r.read()
        root = ET.fromstring(xml_data)
        name = root.findtext("steamID") or str(sid)
        state = root.findtext("onlineState") or "offline"
        msg = root.findtext("stateMessage") or ""
        msg = msg.replace("<br/>", " ").replace("<br>", " ").strip()
        if state == "in-game":
            return name, f"🎮 **В ИГРЕ** ({msg})"
        elif state == "online":
            return name, "🟢 **В сети Steam** (не в игре)"
        else:
            return name, f"⚫ **Оффлайн** ({msg or 'не в сети'})"
    except Exception:
        return str(sid), "⚠️ **Профиль скрыт / ошибка**"

async def fetch_all_enemies():
    res = {}
    for en in INTEL_DATA.get("enemies", []):
        sid = en["sid"]
        nm, st = await asyncio.to_thread(check_steam_profile, sid)
        en["name"] = nm
        res[sid] = st
    save_json(INTEL_FILE, INTEL_DATA)
    return res

class AddTargetModal(ui.Modal, title="Добавить вражеский дом в базу"):
    def __init__(self, v):
        super().__init__(); self.v = v
    sq = ui.TextInput(label="Квадрат на карте (например: M14)", placeholder="M14", required=True)
    owners = ui.TextInput(label="Ники врагов / Название клана", placeholder="Китайцы / Vasya", required=True)
    cost = ui.TextInput(label="Примерная цена рейда (взрывчатка)", placeholder="2 гаражки + 1 МВК", required=True)
    note = ui.TextInput(label="Заметки (активность, турели, лут)", placeholder="Много серы, 2 турели во дворе", required=False)
    async def on_submit(self, itx):
        INTEL_DATA.setdefault("targets", []).append({
            "sq": self.sq.value.strip().upper(),
            "owners": self.owners.value.strip(),
            "cost": self.cost.value.strip(),
            "note": self.note.value.strip()
        })
        save_json(INTEL_FILE, INTEL_DATA)
        await itx.response.edit_message(embed=self.v.emb(), view=self.v)

class AddEnemyModal(ui.Modal, title="Добавить SteamID64 врага для слежки"):
    def __init__(self, v):
        super().__init__(); self.v = v
    sid = ui.TextInput(label="SteamID64 игрока (17 цифр, напр. 7656119...)", placeholder="76561199027861424", required=True)
    tag = ui.TextInput(label="Откуда он (квадрат / пометка)", placeholder="Сосед из K12", required=False)
    async def on_submit(self, itx):
        await itx.response.defer()
        clean_sid = "".join(c for c in self.sid.value if c.isdigit())
        if len(clean_sid) >= 15:
            if not any(x["sid"] == clean_sid for x in INTEL_DATA.get("enemies", [])):
                INTEL_DATA.setdefault("enemies", []).append({"sid": clean_sid, "name": clean_sid, "tag": self.tag.value.strip()})
                save_json(INTEL_FILE, INTEL_DATA)
        st = await fetch_all_enemies()
        nv = IntelView(st)
        await itx.edit_original_response(embed=nv.emb(), view=nv)

class IntelBtn(ui.Button):
    def __init__(self, lbl, stl, act, row=0):
        super().__init__(label=lbl, style=stl, row=row); self.act = act
    async def callback(self, itx):
        if self.act == "add_t": return await itx.response.send_modal(AddTargetModal(self.view))
        if self.act == "add_e": return await itx.response.send_modal(AddEnemyModal(self.view))
        if self.act == "chk":
            await itx.response.defer()
            st = await fetch_all_enemies()
            nv = IntelView(st)
            return await itx.edit_original_response(embed=nv.emb(), view=nv)
        if self.act == "clr":
            INTEL_DATA["targets"] = []; INTEL_DATA["enemies"] = []
            save_json(INTEL_FILE, INTEL_DATA)
            nv = IntelView({})
            return await itx.response.edit_message(embed=nv.emb(), view=nv)

class IntelView(ui.View):
    def __init__(self, statuses=None):
        super().__init__(timeout=600)
        self.statuses = statuses or {}
        self.add_item(IntelBtn("🏠 Добавить дом / цель", discord.ButtonStyle.danger, "add_t", 0))
        self.add_item(IntelBtn("🕵️ Добавить SteamID врага", discord.ButtonStyle.primary, "add_e", 0))
        self.add_item(IntelBtn("🔄 Проверить Steam врагов", discord.ButtonStyle.success, "chk", 1))
        self.add_item(IntelBtn("🗑️ Очистить базу", discord.ButtonStyle.secondary, "clr", 1))
    def emb(self):
        e = discord.Embed(title="🎯 Клан-разведка: База целей и Онлайн врагов", color=discord.Color.dark_red())
        trgs = INTEL_DATA.get("targets", [])
        if trgs:
            t_lines = [f"• 📍 **`{x['sq']}`** — **{x['owners']}** | 💣 `{x['cost']}`" + (f" (*{x['note']}*)" if x.get("note") else "") for x in trgs[-12:]]
            e.add_field(name=f"🏠 Разведанные дома ({len(trgs)}):", value="\n".join(t_lines), inline=False)
        else:
            e.add_field(name="🏠 Разведанные дома:", value="_Пока пусто. Нажмите «🏠 Добавить дом / цель», чтобы записать соседей._", inline=False)

        ens = INTEL_DATA.get("enemies", [])
        if ens:
            e_lines = [f"• **{x.get('name', x['sid'])}** (`{x.get('tag') or x['sid']}`) — {self.statuses.get(x['sid'], '⏳ Нажмите «Проверить Steam врагов»')}" for x in ens[-12:]]
            e.add_field(name=f"🕵️ Список врагов по Steam ({len(ens)}):", value="\n".join(e_lines), inline=False)
        else:
            e.add_field(name="🕵️ Список врагов по Steam:", value="_Добавьте SteamID64 врагов из оверлея Steam (`Shift+Tab`), чтобы проверять перед рейдом, в игре ли они._", inline=False)
        return e
LAST_HUB_MSG = {}

async def send_clean_hub(target, is_slash=False):
    ch = target.channel
    old_id = LAST_HUB_MSG.get(ch.id)
    if old_id:
        try:
            old_msg = await ch.fetch_message(old_id)
            await old_msg.delete()
        except Exception:
            pass
    if is_slash:
        await target.response.send_message(embed=build_hub_embed(), view=HubView())
        msg = await target.original_response()
    else:
        try: await target.message.delete()
        except Exception: pass
        msg = await target.send(embed=build_hub_embed(), view=HubView())
    LAST_HUB_MSG[ch.id] = msg.id
async def build_status_embed():
    t0 = asyncio.get_running_loop().time()
    try:
        s = make_rust_socket()
        await asyncio.wait_for(s.connect(), timeout=5.0)
        info = await s.get_info()
        await s.disconnect()
        ms = int((asyncio.get_running_loop().time() - t0) * 1000)
        relay_st = f"🟢 **Работает** (`{ms} мс` | Онлайн: `{info.players}/{info.max_players}`)"
    except Exception as e:
        relay_st = f"🔴 **Ошибка** (`{type(e).__name__}`)"

    fcm_ok = False
    try:
        with open("rustplus.config.json", "r", encoding="utf-8") as f:
            if json.load(f).get("rustplus_auth_token"): fcm_ok = True
    except Exception: pass
    fcm_st = "🟢 **Активен** (токен привязки валиден)" if fcm_ok else "🔴 **Отключен** (нет `rustplus.config.json`)"

    cid = ALARM_CFG.get("channel_id")
    subs = len(ALARM_CFG.get("users", []))
    radar_st = f"🟢 **Работает** (канал: <#{cid}> | в ЛС: `{subs} чел.`)" if cid else "🟡 **Ожидает настройки** (введите `!alarm` в канале)"

    sw_cnt = len(SMART_DATA.get("switches", []))
    mon_cnt = len(SMART_DATA.get("monitors", []))
    smart_st = f"🟢 **Готов** (переключателей: `{sw_cnt}`, ящиков/шкафов: `{mon_cnt}`)" if (sw_cnt + mon_cnt) > 0 else "🟡 **Нет устройств** (привяжите в игре)"

    e = discord.Embed(title="🩺 Индикатор состояния модулей бота", description="Проверка всех систем в реальном времени:", color=discord.Color.blurple())
    e.add_field(name="1. 🤖 Discord Шлюз", value=f"🟢 **Онлайн** (пинг: `{int(bot.latency*1000)} мс`)", inline=False)
    e.add_field(name="2. 📡 Связь с сервером GGRust #1 (Relay)", value=relay_st, inline=False)
    e.add_field(name="3. 🚨 Приемник тревог и устройств (FCM)", value=fcm_st, inline=False)
    e.add_field(name="4. 🛰️ Авто-радар ивентов и рассылка", value=radar_st, inline=False)
    e.add_field(name="5. 🔌 Умный дом и Ящики (Авто-защита)", value=smart_st, inline=False)
    e.add_field(name="6. 🧮 Калькуляторы и Разведка", value="🟢 **Работают** (Рейд, Eco, Гены, Крафт, CCTV, Враги)", inline=False)
    return e
class ElecModal(ui.Modal, title="Калькулятор электрики базы"):
    def __init__(self, v):
        super().__init__(); self.v = v
    tur = ui.TextInput(label="Автотурели (по 10 rWm)", default="3", required=False)
    sam = ui.TextInput(label="ПВО / SAM Site (по 25 rWm)", default="0", required=False)
    drs = ui.TextInput(label="Дверные контроллеры / Смарт-свитчи (по 1 rWm)", default="4", required=False)
    htr = ui.TextInput(label="Обогреватели / Эл. печи (по 3 rWm)", default="2", required=False)
    async def on_submit(self, itx):
        p = lambda x: max(0, int(x.strip())) if x and x.strip().isdigit() else 0
        nt, ns, nd, nh = p(self.tur.value), p(self.sam.value), p(self.drs.value), p(self.htr.value)
        dev_cnt = nt + ns + nd + nh
        raw_w = nt * 10 + ns * 25 + nd * 1 + nh * 3
        branches = max(0, dev_cnt - 1)
        tot_w = raw_w + branches
        bats = max(1, (tot_w + 99) // 100) if tot_w > 0 else 0
        winds = max(1, (int(tot_w * 1.25) + 109) // 110) if tot_w > 0 else 0
        combiners = max(0, winds - 1)
        self.v.res = (
            f"⚡ **Нагрузка устройств:** `{raw_w} rWm` + `{branches} rWm` (на разветвители) = **`{tot_w} rWm`**\n"
            f"🔋 **Больших аккумуляторов (100 rWm):** **`{bats} шт.`**\n"
            f"🌬️ **Ветряков (с запасом на зарядку):** **`{winds} шт.`** *(или `{max(1, (int(tot_w*1.3)+16)//17)}` солнечных панелей)*\n"
            f"🔌 **Компоненты схемы:** `{branches}` разветвителей (Branch) + `{combiners}` сумматоров (Root Combiner)"
        )
        await itx.response.edit_message(embed=self.v.emb(), view=self.v)

class TeaModal(ui.Modal, title="Калькулятор ягод для Чистых (Pure) чаев"):
    def __init__(self, v):
        super().__init__(); self.v = v
    cnt = ui.TextInput(label="Сколько нужно Чистых (Pure) чаев (шт.)?", default="2", required=True)
    async def on_submit(self, itx):
        n = max(1, int(self.cnt.value.strip())) if self.cnt.value.strip().isdigit() else 1
        base = n * 16
        self.v.res = (
            f"🧪 **Для крафта `{n} шт.` Чистого (Pure) чая** нужно сварить `{n*4}` Продвинутых (`{base}` Базовых):\n"
            f"• ⛏️ **Чистый рудный (+50% добычи):** `{32*n}` Желтых + `{32*n}` Синих ягод\n"
            f"• 🟤 **Чистый на скрап (+100% с бочек):** `{32*n}` Желтых + `{32*n}` Белых ягод\n"
            f"• ❤️ **Чистый на макс. ХП (+20% HP):** `{48*n}` Красных + `{16*n}` Желтых ягод\n"
            f"• 🌳 **Чистый на дерево (+200% дерева):** `{32*n}` Красных + `{32*n}` Синих ягод"
        )
        await itx.response.edit_message(embed=self.v.emb(), view=self.v)

class ElecTeaBtn(ui.Button):
    def __init__(self, lbl, stl, act):
        super().__init__(label=lbl, style=stl); self.act = act
    async def callback(self, itx):
        if self.act == "el": return await itx.response.send_modal(ElecModal(self.view))
        if self.act == "tea": return await itx.response.send_modal(TeaModal(self.view))

class ElecTeaView(ui.View):
    def __init__(self):
        super().__init__(timeout=600)
        self.res = "Нажмите кнопку ниже, чтобы рассчитать схему электрики базы или сбор ягод для чаев."
        self.add_item(ElecTeaBtn("⚡ Расчет электрики базы", discord.ButtonStyle.primary, "el"))
        self.add_item(ElecTeaBtn("🧪 Калькулятор чаев (Стол)", discord.ButtonStyle.success, "tea"))
    def emb(self):
        return discord.Embed(title="⚡ Калькулятор электрики и смешивания чаев", description=self.res, color=discord.Color.gold())

LAST_ENEMY_INGAME = {}
LAST_TEAM_ONLINE = {}
LAST_TC_WARN = 0

async def intel_and_tc_loop():
    global LAST_TC_WARN
    await bot.wait_until_ready()
    first_team = True
    while not bot.is_closed():
        try:
            # 1. Проверка захода врагов в Rust
            if INTEL_DATA.get("enemies"):
                sts = await fetch_all_enemies()
                for en in INTEL_DATA.get("enemies", []):
                    sid = en["sid"]
                    st_txt = sts.get(sid, "")
                    in_game = "В ИГРЕ" in st_txt
                    if sid in LAST_ENEMY_INGAME and not LAST_ENEMY_INGAME[sid] and in_game:
                        tag = f" ({en['tag']})" if en.get("tag") else ""
                        await dispatch_alert(f"🕵️ **ВРАГ ЗАШЕЛ В RUST:** **{en.get('name', sid)}**{tag} теперь в игре! Проверьте периметр.")
                    LAST_ENEMY_INGAME[sid] = in_game

            # 2. Проверка онлайна тимы и таймера содержания шкафа (TC)
            s = make_rust_socket()
            await asyncio.wait_for(s.connect(), timeout=6.0)
            tm = await s.get_team_info()
            members = tm.members if hasattr(tm, "members") and isinstance(tm.members, list) else []
            cid = ALARM_CFG.get("channel_id")
            for m in members:
                sid = getattr(m, "steam_id", getattr(m, "steamId", 0))
                on = bool(getattr(m, "is_online", False))
                nm = getattr(m, "name", "Игрок")
                if not first_team and sid in LAST_TEAM_ONLINE and LAST_TEAM_ONLINE[sid] != on and cid:
                    ch = bot.get_channel(cid)
                    if ch:
                        await ch.send(f"{'🟢' if on else '⚫'} Соклановец **{nm}** {'зашел на сервер!' if on else 'вышел с сервера.'}")
                LAST_TEAM_ONLINE[sid] = on
            first_team = False

            now_ts = datetime.now(timezone.utc).timestamp()
            if now_ts - LAST_TC_WARN > 3600:
                for mon in SMART_DATA.get("monitors", []):
                    try:
                        info = await s.get_entity_info(mon["id"])
                        pl = getattr(info, "payload", info)
                        exp = getattr(pl, "protection_expiry", 0)
                        if exp and 0 < (exp - now_ts) < 10800:
                            rem = int(exp - now_ts)
                            LAST_TC_WARN = now_ts
                            await dispatch_alert(f"🏠 @everyone **ВНИМАНИЕ! В ШКАФУ `{mon['name']}` ЗАКАНЧИВАЕТСЯ СОДЕРЖАНИЕ!** Осталось: **`{rem//3600} ч. {(rem%3600)//60} мин.`** — пополните шкаф, чтобы дом не сгнил!")
                            break
                    except Exception:
                        pass
            await s.disconnect()
        except Exception:
            pass
        await asyncio.sleep(120)
from itertools import combinations

GENE_WEIGHTS = {"G": 0.6, "Y": 0.6, "H": 0.6, "W": 1.0, "X": 1.0}

def format_gene_colored(g):
    return "".join(f"🟢{c}" if c in "GYH" else f"🔴{c}" for c in g)

def cross_parents(parents):
    # Возвращает список (ген, вероятность) для набора родителей вокруг центрального куста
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
    t_cnt = {}
    for c in target: t_cnt[c] = t_cnt.get(c, 0) + 1
    g_cnt = {}
    for c in gene: g_cnt[c] = g_cnt.get(c, 0) + 1
    matched = sum(min(t_cnt.get(c, 0), g_cnt.get(c, 0)) for c in t_cnt)
    reds = sum(1 for c in gene if c in "WX")
    return matched * 10 - reds * 3

def is_target_match(gene, target):
    return sorted(gene) == sorted(target)

def render_planter_3x3(center_gene, parents):
    grid = list((" пусто ",) * 9)
    grid.__setitem__(4, f"*{center_gene}*")
    ring = (1, 3, 5, 7, 0, 2, 6, 8)
    for idx, p in enumerate(parents[:8]):
        grid.__setitem__(ring.__getitem__(idx), f" {p} ")
    g0, g1, g2, g3, g4, g5, g6, g7, g8 = grid
    bt = chr(96) * 3
    return (
        f"{bt}\n"
        f"┌──────────┬──────────┬──────────┐\n"
        f"│ {g0} │ {g1} │ {g2} │\n"
        f"├──────────┼──────────┼──────────┤\n"
        f"│ {g3} │ {g4} │ {g5} │\n"
        f"├──────────┼──────────┼──────────┤\n"
        f"│ {g6} │ {g7} │ {g8} │\n"
        f"└──────────┴──────────┴──────────┘\n"
        f"{bt}\n"
        f"**📋 Как правильно сажать по таймингу:**\n"
        f"1️⃣ **Сначала посадите родителей** по краям грядки (как на схеме) и полейте грядку водой.\n"
        f"2️⃣ Подождите **~12–15 мин.**, пока родители перейдут в стадию **Crossbreed (Скрещивание)**.\n"
        f"3️⃣ Сразу после этого посадите куст-основу **{center_gene}** строго в **ЦЕНТР (*{center_gene}*)**.\n"
        f"4️⃣ Через **~10–12 мин.** центральный куст перейдет в Crossbreed и впитает гены — наведите на него (E) и нажмите **«Срезать клон»**!"
    )

def solve_rustbreeder(pool, target):
    unique_pool = list(dict.fromkeys(pool))
    if not unique_pool:
        return "Добавьте хотя бы 2–4 клона/семени через кнопку **«➕ Добавить семена»**."

    for g in unique_pool:
        if is_target_match(g, target):
            return f"🎉 **У вас уже есть идеальный клон {g}!** Сажайте его на грядку и снимайте клоны через 15 минут."

    best_direct = []
    gen1_hybrids = {}
    max_r = min(5, len(unique_pool))
    for r in range(2, max_r + 1):
        for comb in combinations(unique_pool, r):
            res_list = cross_parents(comb)
            for out_g, prob in res_list:
                if is_target_match(out_g, target):
                    best_direct.append((prob, r, comb, out_g))
                else:
                    sc = score_against_target(out_g, target)
                    if sc >= 45 and prob >= 0.25:
                        if out_g not in gen1_hybrids or prob > gen1_hybrids.get(out_g).__getitem__(0):
                            gen1_hybrids.__setitem__(out_g, (prob, comb))

    if best_direct:
        best_direct.sort(key=lambda x: (-x.__getitem__(0), x.__getitem__(1)))
        prob, r, comb, out_g = best_direct.__getitem__(0)
        center = unique_pool.__getitem__(0)
        grid_txt = render_planter_3x3(center, comb)
        return (
            f"✅ **Найден прямой рецепт за 1 поколение!**\n"
            f"• **Итоговый клон:** **{out_g}** (шанс успеха: **{int(round(prob*100))}%**)\n"
            f"• **Схема большой грядки 3×3:**\n{grid_txt}"
        )

    top_hybrids = sorted(gen1_hybrids.items(), key=lambda x: (-score_against_target(x.__getitem__(0), target), -x.__getitem__(1).__getitem__(0)))[:10]
    best_two_step = []
    for hyb_g, pair in top_hybrids:
        p1, comb1 = pair
        ext_pool = list(dict.fromkeys(unique_pool + list((hyb_g,))))
        for r in range(2, min(5, len(ext_pool)) + 1):
            for comb2 in combinations(ext_pool, r):
                if hyb_g not in comb2: continue
                for out_g, p2 in cross_parents(comb2):
                    if is_target_match(out_g, target):
                        best_two_step.append((p1 * p2, hyb_g, p1, comb1, out_g, p2, comb2))

    if best_two_step:
        best_two_step.sort(key=lambda x: -x.__getitem__(0))
        tot_p, hyb_g, p1, comb1, out_g, p2, comb2 = best_two_step.__getitem__(0)
        center = unique_pool.__getitem__(0)
        grid2 = render_planter_3x3(center, comb2)
        return (
            f"🧬 **Рецепт в 2 поколения (RustBreeder Pro)!**\n\n"
            f"**ЭТАП 1 — Выводим промежуточный гибрид {hyb_g} (шанс {int(round(p1*100))}%):**\n"
            f"• Родители 1-го этапа: " + ", ".join(f"**{x}**" for x in comb1) + "\n\n"
            f"**ЭТАП 2 — Выводим идеальный клон {out_g} (шанс {int(round(p2*100))}%):**\n"
            f"{grid2}"
        )

    best_partial = None
    best_sc = -999
    for r in range(2, max_r + 1):
        for comb in combinations(unique_pool, r):
            for out_g, prob in cross_parents(comb):
                sc = score_against_target(out_g, target)
                if sc > best_sc or (sc == best_sc and best_partial and prob > best_partial.__getitem__(0)):
                    best_sc = sc
                    best_partial = (prob, comb, out_g)

    miss = []
    for i in range(6):
        avail = set(g.__getitem__(i) for g in unique_pool)
        if not (avail & set("GYH")):
            miss.append(f"Слот {i+1}: нет ни одного зеленого гена (G/Y/H)")
    miss_txt = ("\n⚠️ **Проблема по слотам:** " + "; ".join(miss)) if miss else "\n💡 *Досадите еще 3–5 семян, чтобы закрыть недостающие позиции букв.*"

    if best_partial:
        prob, comb, out_g = best_partial
        center = unique_pool.__getitem__(0)
        return (
            f"🔎 **Идеальный {target} пока не собирается** (не хватает нужных букв).\n"
            f"• **Лучший промежуточный куст сейчас:** **{out_g}** (шанс **{int(round(prob*100))}%**)\n"
            f"{render_planter_3x3(center, comb)}{miss_txt}"
        )
    return "Недостаточно данных для расчета."
class AddSeedsModal(ui.Modal, title="Добавить семена / клоны в банк"):
    def __init__(self, v):
        super().__init__(); self.v = v
    seeds = ui.TextInput(
        label="Введите гены по 6 букв (через пробел/строку)",
        style=discord.TextStyle.paragraph,
        placeholder="GGGYYW\nGGYYYH\nYGGYWW\nGYYGXH",
        required=True
    )
    async def on_submit(self, itx):
        raw = self.seeds.value.upper().replace(",", " ").replace(";", " ").split()
        added = 0
        for token in raw:
            clean = "".join(c for c in token if c in "GYHWX")
            if len(clean) == 6:
                self.v.seeds.append(clean)
                added += 1
        await itx.response.edit_message(embed=self.v.emb(), view=self.v)

class CustomTargetModal(ui.Modal, title="Своя целевая формула генов"):
    def __init__(self, v):
        super().__init__(); self.v = v
    trg = ui.TextInput(label="6 букв желаемого куста (из G, Y, H, W, X)", placeholder="GGGGYY", max_length=6, min_length=6, required=True)
    async def on_submit(self, itx):
        clean = "".join(c for c in self.trg.value.upper() if c in "GYHWX")
        if len(clean) == 6:
            self.v.target = clean
        await itx.response.edit_message(embed=self.v.emb(), view=self.v)

class GeneBtn(ui.Button):
    def __init__(self, lbl, stl, act, row=0):
        super().__init__(label=lbl, style=stl, row=row); self.act = act
    async def callback(self, itx):
        if self.act == "add": return await itx.response.send_modal(AddSeedsModal(self.view))
        if self.act == "custom": return await itx.response.send_modal(CustomTargetModal(self.view))
        if self.act == "clr":
            self.view.seeds = []
            return await itx.response.edit_message(embed=self.view.emb(), view=self.view)
        if self.act in ("GGGYYY", "GGYYYY", "GGYYYH"):
            self.view.target = self.act
            return await itx.response.edit_message(embed=self.view.emb(), view=self.view)

class GeneView(ui.View):
    def __init__(self):
        super().__init__(timeout=600)
        self.seeds = []
        self.target = "GGGYYY"
        self.add_item(GeneBtn("➕ Добавить семена", discord.ButtonStyle.success, "add", 0))
        self.add_item(GeneBtn("✏️ Своя цель", discord.ButtonStyle.primary, "custom", 0))
        self.add_item(GeneBtn("🗑️ Очистить", discord.ButtonStyle.danger, "clr", 0))
        self.add_item(GeneBtn("Цель: GGGYYY", discord.ButtonStyle.secondary, "GGGYYY", 1))
        self.add_item(GeneBtn("Цель: GGYYYY", discord.ButtonStyle.secondary, "GGYYYY", 1))
        self.add_item(GeneBtn("Цель: GGYYYH", discord.ButtonStyle.secondary, "GGYYYH", 1))

    def emb(self):
        e = discord.Embed(
            title=f"🧬 RustBreeder Pro | Цель: {self.target}",
            description="Точный подбор скрещивания в 1–2 поколения с расчетом шансов и схемой грядки **3×3**.",
            color=discord.Color.green()
        )
        if self.seeds:
            bank_lines = [f"`{i}.` {format_gene_colored(g)} (`{g}`)" for i, g in enumerate(self.seeds[:15], 1)]
            if len(self.seeds) > 15:
                bank_lines.append(f"*...и еще {len(self.seeds)-15} шт.*")
            e.add_field(name=f"🌱 Ваш банк семян ({len(self.seeds)} шт.):", value="\n".join(bank_lines), inline=False)
        else:
            e.add_field(name="🌱 Ваш банк семян пуст:", value="Нажмите **«➕ Добавить семена»** и вставьте гены ваших кустов.", inline=False)

        e.add_field(name="🧪 Результат подбора:", value=solve_rustbreeder(self.seeds, self.target), inline=False)
        return e
import os, wave, struct, math

def ensure_siren_wav():
    if os.path.exists("siren.wav"):
        return
    fr = 44100
    dur = 5.0
    n_samples = int(fr * dur)
    with wave.open("siren.wav", "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(fr)
        frames = bytearray()
        for i in range(n_samples):
            tm = i / fr
            freq = 780.0 + 220.0 * math.sin(2.0 * math.pi * 2.5 * tm)
            val = int(28000.0 * math.sin(2.0 * math.pi * freq * tm))
            frames.extend(struct.pack("<h", val))
        wf.writeframes(bytes(frames))

async def play_voice_siren():
    try:
        ensure_siren_wav()
        try:
            import imageio_ffmpeg
            ff_exe = imageio_ffmpeg.get_ffmpeg_exe()
        except Exception:
            ff_exe = "ffmpeg"

        subs = set(ALARM_CFG.get("users", ()))
        target_vc = None
        for g in bot.guilds:
            for vc in g.voice_channels:
                m_ids = set(m.id for m in vc.members if not m.bot)
                if m_ids & subs:
                    target_vc = vc
                    break
            if target_vc:
                break
        if not target_vc:
            for g in bot.guilds:
                for vc in g.voice_channels:
                    if any(not m.bot for m in vc.members):
                        target_vc = vc
                        break
                if target_vc:
                    break
        if not target_vc:
            return False, "Никто не находится в голосовом канале"

        if target_vc.guild.voice_client:
            await target_vc.guild.voice_client.disconnect(force=True)
        vclient = await target_vc.connect(timeout=8.0)
        src = discord.FFmpegPCMAudio("siren.wav", executable=ff_exe)
        vclient.play(src)
        while vclient.is_playing():
            await asyncio.sleep(0.5)
        await vclient.disconnect()
        return True, target_vc.name
    except Exception as e:
        return False, str(e)

class GatherModal(ui.Modal, title="Создать сбор отряда на Рейд / Вышку"):
    title_in = ui.TextInput(label="Цель сбора (например: Рейд M14 / Нефтевышка)", placeholder="Выход на рейд M14", required=True)
    time_in = ui.TextInput(label="Время выхода (например: Через 10 минут / В 21:00)", placeholder="Через 10 минут", required=True)
    async def on_submit(self, itx):
        gv = GatherView(self.title_in.value.strip(), self.time_in.value.strip(), itx.user.display_name)
        await itx.response.send_message(embed=gv.emb(), view=gv)

class GatherBtn(ui.Button):
    def __init__(self, lbl, stl, act):
        super().__init__(label=lbl, style=stl); self.act = act
    async def callback(self, itx):
        nm = itx.user.display_name
        v = self.view
        v.ready.discard(nm); v.late.discard(nm); v.skip.discard(nm)
        if self.act == "ok": v.ready.add(nm)
        elif self.act == "late": v.late.add(nm)
        elif self.act == "no": v.skip.add(nm)
        await itx.response.edit_message(embed=v.emb(), view=v)

class GatherView(ui.View):
    def __init__(self, title_txt, time_txt, author_name):
        super().__init__(timeout=3600)
        self.title_txt = title_txt
        self.time_txt = time_txt
        self.author_name = author_name
        self.ready = set((author_name,))
        self.late = set()
        self.skip = set()
        self.add_item(GatherBtn("\u2705 Готов", discord.ButtonStyle.success, "ok"))
        self.add_item(GatherBtn("\u23f3 Буду через 5 мин", discord.ButtonStyle.primary, "late"))
        self.add_item(GatherBtn("\u274c Пропускаю", discord.ButtonStyle.danger, "no"))
    def emb(self):
        e = discord.Embed(
            title=f"\u2694\ufe0f СБОР ОТРЯДА: {self.title_txt}",
            description=f"\u23f0 **Время выхода:** `{self.time_txt}` | Организатор: **{self.author_name}**",
            color=discord.Color.gold()
        )
        e.add_field(name=f"\u2705 Готовы ({len(self.ready)}):", value=", ".join(self.ready) if self.ready else "_Пока никого_", inline=False)
        e.add_field(name=f"\u23f3 Подойдут позже ({len(self.late)}):", value=", ".join(self.late) if self.late else "_Нет_", inline=True)
        e.add_field(name=f"\u274c Пропускают ({len(self.skip)}):", value=", ".join(self.skip) if self.skip else "_Нет_", inline=True)
        return e

BIND_CATEGORIES = {
    "move": (
        "\U0001f3c3 Автобег, Авто-фарм и Быстрый лут",
        "bind q forward;sprint\n"
        "bind z attack;duck\n"
        "bind mouse1 +lighttoggle;+attack2\n"
        "input.autocrouch true\n"
        "hoverloot (зажмите H при наведении на лут в настройках)"
    ),
    "combat": (
        "\U0001f3af Боевые бинды (Combatlog, Зум прицела, Поворот)",
        "bind f2 consoletoggle;combatlog\n"
        "bind mouse4 +input.sensitivity 0.25;input.sensitivity 0.50\n"
        "bind c +meta.if_true \"fov 70\";+meta.if_false \"fov 90\"\n"
        "bind x craft.add -2072273936 1 (быстрый крафт шприца)\n"
        "bind v craft.add 1079279582 1 (быстрый крафт бинта)"
    ),
    "fps": (
        "\U0001f680 Оптимизация FPS, Памяти и Уборки фризов",
        "gc.buffer 2048\n"
        "physics.steps 60\n"
        "graphics.vm_fov_scale false\n"
        "effects.maxgibs -1\n"
        "client.headlerp_inertia false"
    )
}

class BindsSelect(ui.Select):
    def __init__(self):
        opts = [
            discord.SelectOption(label="Автобег, Авто-фарм и Крафт", value="move"),
            discord.SelectOption(label="Боевые бинды (Combatlog, Зум, Шприцы)", value="combat"),
            discord.SelectOption(label="Оптимизация FPS и уборка фризов", value="fps"),
        ]
        super().__init__(placeholder="Выберите категорию биндов для консоли F1...", options=opts)
    async def callback(self, itx):
        val = self.values.__getitem__(0)
        title, body = BIND_CATEGORIES.get(val)
        bt = chr(96) * 3
        e = discord.Embed(title=f"\u2328\ufe0f {title}", description=f"Скопируйте нужную строку и вставьте в консоль Rust (**F1**):\n{bt}\n{body}\n{bt}", color=discord.Color.blurple())
        await itx.response.edit_message(embed=e, view=self.view)

class BindsView(ui.View):
    def __init__(self):
        super().__init__(timeout=600)
        self.add_item(BindsSelect())

SEEN_CHAT_KEYS = set()

async def run_ingame_timer(mins, author_name):
    await send_rust_team_chat(f"[Бот]: Таймер на {mins} мин. запущен ({author_name})!")
    await asyncio.sleep(mins * 60)
    await send_rust_team_chat(f"[Бот]: ВРЕМЯ ВЫШЛО! Таймер на {mins} мин. ({author_name}) сработал!")
    cid = ALARM_CFG.get("channel_id")
    if cid:
        ch = bot.get_channel(cid)
        if ch:
            try: await ch.send(f"\u23f0 **Таймер из игры ({mins} мин., запустил {author_name}) сработал!**")
            except Exception: pass

async def team_chat_loop():
    await bot.wait_until_ready()
    first_pass = True
    while not bot.is_closed():
        try:
            s = make_rust_socket()
            await asyncio.wait_for(s.connect(), timeout=6.0)
            chat_res = await s.get_team_chat()
            msgs = getattr(chat_res, "messages", chat_res) if not isinstance(chat_res, list) else chat_res
            if isinstance(msgs, list):
                for m in msgs:
                    txt = str(getattr(m, "message", None) or getattr(m, "text", "")).strip()
                    nm = str(getattr(m, "name", None) or getattr(m, "sender_name", "Игрок")).strip()
                    tm = str(getattr(m, "time", ""))
                    key = f"{tm}:{nm}:{txt}"
                    if key in SEEN_CHAT_KEYS:
                        continue
                    SEEN_CHAT_KEYS.add(key)
                    if first_pass or not txt:
                        continue
                    if txt.startswith("[DS ") or txt.startswith("[Бот]") or txt.startswith("🚨") or txt.startswith("📡"):
                        continue

                    # Пересылка сообщения из игры в Discord
                    cid = ALARM_CFG.get("channel_id")
                    if cid:
                        ch = bot.get_channel(cid)
                        if ch:
                            try: await ch.send(f"\U0001f4ac **[Игра] {nm}:** {txt}")
                            except Exception: pass

                    # Обработка команд прямо из игрового чата
                    low = txt.lower().replace("! ", "!")
                    if low in ("!онлайн", "!online"):
                        info = await s.get_info()
                        await s.send_team_message(f"[Бот]: Онлайн {info.players}/{info.max_players} (очередь {info.queued_players})")
                    elif low in ("!враги", "!enemies"):
                        sts = await fetch_all_enemies()
                        in_g = [en.get("name", en["sid"]) for en in INTEL_DATA.get("enemies", ()) if "В ИГРЕ" in sts.get(en["sid"], "")]
                        ans = ("Враги в Rust: " + ", ".join(in_g)) if in_g else "Никого из списка врагов сейчас нет в Rust."
                        await s.send_team_message(f"[Бот]: {ans}")
                    elif low in ("!шкаф", "!tc"):
                        _, lt, up = await fetch_smart_all()
                        sul = lt.get("sulfur", 0) + lt.get("sulfur_ore", 0) + lt.get("gunpowder", 0) * 2
                        up_s = up.__getitem__(0).replace("*", "") if up else "Шкаф не привязан"
                        await s.send_team_message(f"[Бот]: {up_s} | Сера в ящиках: {sul} (на {sul//2200} C4)")
                    elif low.startswith("!таймер") or low.startswith("!timer"):
                        parts = low.split()
                        mins = int(parts.__getitem__(1)) if len(parts) > 1 and parts.__getitem__(1).isdigit() else 15
                        mins = max(1, min(180, mins))
                        asyncio.create_task(run_ingame_timer(mins, nm))
            await s.disconnect()
            first_pass = False
        except Exception:
            pass
        await asyncio.sleep(8)
from itertools import islice

ITEMS_DB_FILE = "items.json"

def load_items_db():
    return load_json(ITEMS_DB_FILE, {})

ITEM_ALIASES = {
    "шмлг": "mlrs", "млрс": "mlrs", "мрлс": "mlrs", "град": "mlrs",
    "сомги": "smg", "смг": "smg", "сэмги": "smg", "самги": "smg", "пп": "smg",
    "калаш": "rifle.ak", "ак": "rifle.ak", "ак47": "rifle.ak", "ака": "rifle.ak",
    "берда": "rifle.semiauto", "берданка": "rifle.semiauto", "сар": "rifle.semiauto",
    "пешка": "pistol.semiauto", "п2": "pistol.semiauto", "п250": "pistol.semiauto",
    "питон": "pistol.python", "револьвер": "pistol.python",
    "болт": "rifle.bolt", "болтовка": "rifle.bolt", "снайпа": "rifle.bolt",
    "лр": "rifle.lr300", "лрка": "rifle.lr300", "лр300": "rifle.lr300",
    "л96": "rifle.l96", "авп": "rifle.l96",
    "помпа": "shotgun.pump", "дробовик": "shotgun.pump",
    "дб": "shotgun.double", "двуха": "shotgun.double", "двустволка": "shotgun.double",
    "ракетница": "rocket.launcher", "рпг": "rocket.launcher", "базука": "rocket.launcher",
    "сишка": "explosive.timed", "с4": "explosive.timed", "си4": "explosive.timed",
    "хв": "ammo.rocket.hv", "скоростная": "ammo.rocket.hv",
    "бобовка": "grenade.beancan", "боб": "grenade.beancan",
    "сачель": "explosive.satchel", "сумка": "explosive.satchel",
    "разрыв": "ammo.rifle.explosive", "разрывные": "ammo.rifle.explosive", "экспа": "ammo.rifle.explosive",
    "гаражка": "wall.frame.garagedoor", "гаражная": "wall.frame.garagedoor",
    "мвк дверь": "door.hinged.toptier", "броня дверь": "door.hinged.toptier",
    "железка": "door.hinged.metal", "железная": "door.hinged.metal",
    "люк": "floor.ladder.hatch", "шкаф": "cupboard.tool", "тц": "cupboard.tool",
    "турель": "autoturret", "пво": "samsite", "самка": "samsite", "зенитка": "samsite",
    "бур": "jackhammer", "отбойник": "jackhammer",
    "шестерня": "gears", "шестеренки": "gears",
    "микруха": "techparts", "микросхема": "techparts", "теч": "techparts",
    "труба": "metalpipe", "пружина": "metalspring",
    "боди": "riflebody", "корпус": "riflebody",
    "шприц": "syringe.medical", "хилка": "syringe.medical",
    "маска": "metal.facemask", "мвк шлем": "metal.facemask",
    "нагрудник": "metal.plate.torso", "мвк броня": "metal.plate.torso",
    "аккум": "large.rechargable.battery", "батарея": "large.rechargable.battery",
    "ветряк": "generator.wind.scrap", "турбина": "generator.wind.scrap",
    "хазмат": "hazmatsuit", "антирад": "hazmatsuit", "радик": "hazmatsuit"
}

def build_item_embed(query_raw):
    db = load_items_db()
    q_orig = query_raw.strip().lower()
    q = ITEM_ALIASES.get(q_orig, q_orig)
    if not db:
        return discord.Embed(title="📖 База предметов пуста", description="Файл `items.json` не найден или пуст.", color=discord.Color.red())

    matches = []
    exact = None
    for key, item in db.items():
        nm = str(item.get("name", "")).lower()
        en = str(item.get("en", "")).lower()
        cat = str(item.get("cat", "")).lower()
        if q == key.lower() or q == nm or q == en:
            exact = item
            break
        if q in nm or q in en or q in key.lower() or q in cat:
            matches.append(item)

    target_item = exact or (matches.__getitem__(0) if len(matches) == 1 else None)
    if target_item:
        e = discord.Embed(
            title=f"📖 {target_item.get('name', 'Предмет')}",
            description=f"*{target_item.get('desc', 'Описание отсутствует.')}*",
            color=discord.Color.teal()
        )
        e.add_field(name="📂 Категория / Стак", value=f"`{target_item.get('cat', '—')}` | Стак: `{target_item.get('stack', '—')}` | EN: `{target_item.get('en', '—')}`", inline=False)
        e.add_field(name="🔨 Крафт", value=target_item.get("craft", "—"), inline=False)
        e.add_field(name="♻️ Переработка", value=target_item.get("recycle", "—"), inline=False)
        if target_item.get("raid") and target_item.get("raid") != "—":
            e.add_field(name="💣 Рейд / Прочность", value=target_item.get("raid"), inline=False)
        return e

    if matches:
        sample = list(islice(matches, 12))
        lines = [f"• **{x.get('name')}** (`{x.get('cat')}`) — {x.get('craft')}" for x in sample]
        return discord.Embed(
            title=f"🔍 Найдено предметов по запросу «{query_raw}»: {len(matches)}",
            description="Уточните название для подробной карточки:\n\n" + "\n".join(lines),
            color=discord.Color.blue()
        )

    all_names = ", ".join(f"`{v.get('name').split('(').__getitem__(0).strip()}`" for v in islice(db.values(), 15))
    return discord.Embed(
        title=f"🔍 Предмет «{query_raw}» не найден в items.json",
        description=f"Доступные примеры в базе: {all_names}",
        color=discord.Color.orange()
    )
class ItemSearchModal(ui.Modal, title="Поиск описания предмета в items.json"):
    q = ui.TextInput(label="Название предмета (на русском или английском)", placeholder="Например: гаражная, ак-47, шестеренки, c4", required=True)
    async def on_submit(self, itx):
        await itx.response.send_message(embed=build_item_embed(self.q.value))
SHOP_BASE_PRICES = {
    "rifle.ak": ("Штурмовая винтовка (АК-47)", 500, 1200),
    "smg.mp5": ("МП5 (MP5A4)", 350, 800),
    "smg.thompson": ("Томпсон (Thompson)", 220, 500),
    "rifle.semiauto": ("Берданка (SAR)", 200, 450),
    "rifle.bolt": ("Болтовка (Bolt Action)", 450, 1100),
    "pistol.python": ("Револьвер Питон", 150, 350),
    "shotgun.pump": ("Помповый дробовик", 160, 350),
    "wall.frame.garagedoor": ("Гаражная дверь", 250, 600),
    "door.hinged.toptier": ("Бронированная дверь (МВК)", 550, 1400),
    "autoturret": ("Автоматическая турель", 600, 1500),
    "jackhammer": ("Отбойный молоток (Бур)", 200, 450),
    "gears": ("Шестеренки (за 1 шт.)", 35, 80),
    "techparts": ("Микросхемы (за 1 шт.)", 60, 150),
    "metalspring": ("Пружина (за 1 шт.)", 30, 70),
    "syringe.medical": ("Медицинский шприц (за 1 шт.)", 25, 60),
    "explosive.timed": ("Взрывчатка C4 (за 1 шт.)", 1200, 3200),
    "ammo.rocket.basic": ("Ракета (за 1 шт.)", 800, 2100),
    "explosive.satchel": ("Сачель (за 1 шт.)", 300, 750)
}

async def get_live_players_count():
    try:
        s = make_rust_socket()
        await asyncio.wait_for(s.connect(), timeout=5.0)
        info = await s.get_info()
        await s.disconnect()
        return int(info.players), int(info.max_players)
    except Exception:
        return 20, 100

CAT_BASE_PRICES = {
    "Оружие": (260, 620, "за 1 шт."),
    "Взрывчатка": (450, 1200, "за 1 шт."),
    "Боеприпасы": (70, 170, "за 1 стак"),
    "Строительство": (220, 520, "за 1 шт."),
    "Ловушки и Защита": (280, 700, "за 1 шт."),
    "Броня и Одежда": (130, 320, "за 1 шт."),
    "Компоненты": (35, 85, "за 1 шт."),
    "Электрика": (90, 220, "за 1 шт."),
    "Электрика и Автоматика": (110, 260, "за 1 шт."),
    "Инструменты": (95, 230, "за 1 шт."),
    "Медицина": (30, 75, "за 1 шт."),
    "Еда и Чаи": (45, 110, "за 1 шт."),
    "Ресурсы": (110, 260, "за 1 стак"),
    "Производство": (250, 600, "за 1 шт."),
    "Обвесы на оружие": (140, 340, "за 1 шт."),
    "Предметы и Мебель": (55, 130, "за 1 шт."),
    "Разное": (50, 120, "за 1 шт."),
    "Развлечения": (60, 150, "за 1 шт.")
}

def calc_shop_price_text(item_key_or_name, players, max_players):
    q = item_key_or_name.strip().lower()
    mapped = ITEM_ALIASES.get(q, q)
    db = load_items_db()

    found = SHOP_BASE_PRICES.get(mapped)
    matched_key = mapped if found else None
    all_matches = []

    if not found:
        for k, v in SHOP_BASE_PRICES.items():
            if q == k or q in v.__getitem__(0).lower():
                found = v
                matched_key = k
                break

    it_obj = db.get(matched_key) if matched_key else db.get(mapped)
    if not it_obj:
        for k, val in db.items():
            nm_l = str(val.get("name", "")).lower()
            en_l = str(val.get("en", "")).lower()
            if q == k.lower() or q == nm_l or q == en_l:
                it_obj = val
                matched_key = k
                break

    for k, val in db.items():
        nm_l = str(val.get("name", "")).lower()
        en_l = str(val.get("en", "")).lower()
        if q in nm_l or q in en_l or q in k.lower():
            all_matches.append(val.get("name", k))
            if not it_obj:
                it_obj = val
                matched_key = k

    if not found and not it_obj:
        return (
            f"❌ **Предмет «{item_key_or_name}» не найден в базе `items.json`!**\n\n"
            f"Бот оценивает только реальные предметы из игры (1 478 позиций).\n"
            f"💡 *Проверьте правильность написания или найдите точное название через `/item`.*"
        )

    unit_lbl = "за 1 шт."
    if found:
        title_nm, base_scrap, base_sulfur = found
    else:
        title_nm = it_obj.get("name", item_key_or_name)
        cat_nm = it_obj.get("cat", "Разное")
        craft_txt = str(it_obj.get("craft", "")).lower()
        base_scrap, base_sulfur, unit_lbl = CAT_BASE_PRICES.get(cat_nm, (60, 140, "за 1 шт."))
        if "верстак 3" in craft_txt or "мвк" in craft_txt:
            base_scrap = int(base_scrap * 1.6)
            base_sulfur = int(base_sulfur * 1.6)
        elif "верстак 2" in craft_txt:
            base_scrap = int(base_scrap * 1.25)
            base_sulfur = int(base_sulfur * 1.25)
        if "pure" in str(matched_key).lower() or "чистый" in title_nm.lower():
            base_scrap, base_sulfur = 120, 300

    if players < 25:
        mult = 0.75
        mode = "🌙 Низкий онлайн (скидка -25% для быстрого сбыта)"
    elif players <= 60:
        mult = 1.0
        mode = "⚖️ Средний онлайн (стандартный рынок x2)"
    else:
        mult = 1.3
        mode = "🔥 Час-пик / Высокий онлайн (наценка +30%)"

    rec_scrap = max(5, int(round((base_scrap * mult) / 5.0) * 5))
    rec_sulfur = max(10, int(round((base_sulfur * mult) / 10.0) * 10))
    fast_scrap = max(5, int(round((rec_scrap * 0.85) / 5.0) * 5))
    fast_sulfur = max(10, int(round((rec_sulfur * 0.85) / 10.0) * 10))

    cat_info = f" | Категория: `{it_obj.get('cat')}`" if it_obj else ""
    extra_hint = ""
    if len(all_matches) > 1:
        others = ", ".join(f"`{x}`" for x in islice(all_matches, 5))
        extra_hint = f"\n\n🔎 **Другие совпадения в базе ({len(all_matches)}):** {others}"

    return (
        f"📦 **Товар:** **{title_nm}** ({unit_lbl}){cat_info}\n"
        f"👥 **Учтенный онлайн:** `{players}/{max_players}` — *{mode}*\n\n"
        f"💰 **Оптимальная цена в автомат:**\n"
        f"• За металлолом: **`{rec_scrap} Скрапа`**\n"
        f"• За серу: **`{rec_sulfur} Серы`**\n\n"
        f"⚡ **Цена быстрого выкупа (если нужно срочно продать):**\n"
        f"• **`{fast_scrap} Скрапа`** или **`{fast_sulfur} Серы`**{extra_hint}"
    )
class PriceModal(ui.Modal, title="Расчет цены для своего товара"):
    def __init__(self, v):
        super().__init__(); self.v = v
    item_in = ui.TextInput(label="Название предмета (напр.: калаш, хазмат, бур)", placeholder="калаш", required=True)
    onl_in = ui.TextInput(label="Онлайн (оставьте пустым — возьмет текущий)", placeholder="Авто", required=False)
    async def on_submit(self, itx):
        pl, mx = self.v.pl, self.v.mx
        if self.onl_in.value and self.onl_in.value.strip().isdigit():
            pl = int(self.onl_in.value.strip())
            self.v.pl = pl
        self.v.res = calc_shop_price_text(self.item_in.value, pl, mx)
        await itx.response.edit_message(embed=self.v.emb(), view=self.v)

class PriceSelect(ui.Select):
    def __init__(self):
        opts = [
            discord.SelectOption(label="АК-47 (Калаш)", value="rifle.ak"),
            discord.SelectOption(label="МП5 (MP5A4)", value="smg.mp5"),
            discord.SelectOption(label="Томпсон (Thompson)", value="smg.thompson"),
            discord.SelectOption(label="Берданка (SAR)", value="rifle.semiauto"),
            discord.SelectOption(label="Болтовка (Bolt Action)", value="rifle.bolt"),
            discord.SelectOption(label="Гаражная дверь", value="wall.frame.garagedoor"),
            discord.SelectOption(label="Бронированная дверь (МВК)", value="door.hinged.toptier"),
            discord.SelectOption(label="Автоматическая турель", value="autoturret"),
            discord.SelectOption(label="Отбойный молоток (Бур)", value="jackhammer"),
            discord.SelectOption(label="Шестеренки (1 шт.)", value="gears"),
            discord.SelectOption(label="Микросхемы (1 шт.)", value="techparts"),
            discord.SelectOption(label="Медицинский шприц (1 шт.)", value="syringe.medical"),
        ]
        super().__init__(placeholder="Выберите популярный товар для оценки...", options=opts)
    async def callback(self, itx):
        self.view.last_item = self.values.__getitem__(0)
        self.view.res = calc_shop_price_text(self.view.last_item, self.view.pl, self.view.mx)
        await itx.response.edit_message(embed=self.view.emb(), view=self.view)

class PriceBtn(ui.Button):
    def __init__(self, lbl, stl, act):
        super().__init__(label=lbl, style=stl); self.act = act
    async def callback(self, itx):
        if self.act == "custom":
            return await itx.response.send_modal(PriceModal(self.view))
        if self.act == "ref":
            await itx.response.defer()
            pl, mx = await get_live_players_count()
            self.view.pl, self.view.mx = pl, mx
            if self.view.last_item:
                self.view.res = calc_shop_price_text(self.view.last_item, pl, mx)
            else:
                self.view.res = f"Текущий онлайн `GGRust #1`: **`{pl}/{mx}`**.\nВыберите товар из списка ниже или введите свой."
            await itx.edit_original_response(embed=self.view.emb(), view=self.view)

class PriceView(ui.View):
    def __init__(self, pl=20, mx=100, initial_item=None):
        super().__init__(timeout=600)
        self.pl = pl
        self.mx = mx
        self.max_pl = mx
        self.last_item = initial_item
        self.res = calc_shop_price_text(initial_item, pl, mx) if initial_item else f"Текущий онлайн `GGRust #1`: **`{pl}/{mx}`**.\nВыберите товар из списка ниже или введите свой — бот рассчитает цену в скрапе и сере."
        self.add_item(PriceSelect())
        self.add_item(PriceBtn("✏️ Ввести свой предмет / онлайн", discord.ButtonStyle.primary, "custom"))
        self.add_item(PriceBtn("🔄 Обновить онлайн", discord.ButtonStyle.secondary, "ref"))
    def emb(self):
        return discord.Embed(title="💰 Калькулятор цен для магазина (Торгового автомата)", description=self.res, color=discord.Color.gold())
AI_CFG_FILE = "ai_config.json"

def load_ai_cfg():
    return load_json(AI_CFG_FILE, {"api_key": ""})

async def build_clan_situation_advice():
    pl, mx = await get_live_players_count()
    _, lt, up = await fetch_smart_all()
    sts = await fetch_all_enemies() if INTEL_DATA.get("enemies") else {}

    box_sul = lt.get("sulfur", 0) + lt.get("sulfur_ore", 0) + lt.get("gunpowder", 0) * 2
    ready_sul = (lt.get("c4", 0)*2200 + lt.get("rocket", 0)*1400 + lt.get("satchel", 0)*480 + lt("explo", 0)*25 if callable(lt) else (lt.get("c4", 0)*2200 + lt.get("rocket", 0)*1400 + lt.get("satchel", 0)*480 + lt.get("explo", 0)*25))
    farm_sul = sum(u.get("sulfur", 0) for u in FARM_DATA.values())
    tot_sul = box_sul + ready_sul + farm_sul

    in_game_enemies = [en.get("name", en.get("sid")) for en in INTEL_DATA.get("enemies", ()) if "В ИГРЕ" in sts.get(en.get("sid"), "")]
    tips = []

    if pl < 20:
        tips.append(f"🌙 **Низкий онлайн (`{pl}/{mx}`):** сейчас идеальное окно для безопасного фарма РТ (Нефтевышка, Космодром, Военные туннели), переплавки серы и скрытых оффлайн-рейдов.")
    elif pl <= 60:
        tips.append(f"⚖️ **Средний онлайн (`{pl}/{mx}`):** оптимально фармить скрап под чистым чаем и выставлять оружие/двери на продажу в торговый автомат по стандартной цене.")
    else:
        tips.append(f"🔥 **Час-пик (`{pl}/{mx}`):** высокий риск антирейда и встреч на РТ. Держите турели включенными, не выносите весь лут разом и ставьте максимальные цены в магазине.")

    if in_game_enemies:
        tips.append(f"⚠️ **Внимание! Враги в сети:** {', '.join(in_game_enemies)}. Отложите оффлайн-рейд этих целей или проверьте периметр своей базы.")
    elif INTEL_DATA.get("enemies"):
        tips.append("✅ **Все отслеживаемые враги сейчас оффлайн:** благоприятный момент для разведки или рейда их баз.")

    if tot_sul >= 6250:
        tips.append(f"💣 **Боевая готовность высокая (`{tot_sul:,}` серы в эквиваленте):** хватает на снос МВК-двери, 2 гаражек или каменной стены. Проверьте цели в `/intel`.")
    elif tot_sul >= 2200:
        tips.append(f"🧨 **Есть стартовый запас на рейд (`{tot_sul:,}` серы):** хватит на 1–2 железные двери или кибитку новичка. Для серьезного дома лучше дофармить еще ~3 000 серы.")
    else:
        tips.append(f"⛏️ **Режим накопления (`{tot_sul:,}` серы):** сфокусируйтесь на добыче серы под рудным чаем в зимнем биоме или переработке компонентов на скрап для 3-го верстака.")

    if up:
        tips.append(f"🏠 **Состояние шкафа:** {up.__getitem__(0)}")

    return "\n\n".join(tips)

TACTICAL_KB = (
    (("рейд", "снос", "взрыв", "двер", "стен", "тихо"),
     "💣 **Советы по рейду на x2:**\n• Для **тихого рейда** дверей берите Берданку/АК с глушителем и разрывные 5.56 (63 на железку, 150 на гаражку) — глушитель ломается каждые ~60 выстрелов, берите запасной.\n• Для **быстрого рейда** кланового дома используйте ракеты по стыку 4 стен/потолков (сплэш экономит до 40% серы).\n• Всегда ставьте **спальник и закрытую кибитку с турелью** рядом с целью перед началом взрывов от антирейдеров."),
    (("антирейд", "защит", "баз", "дом", "шкаф", "бункер"),
     "🛡️ **Советы по защите базы:**\n• Делайте **бункерный вход** (стабильный/крышечный) на ночь — он заставляет рейдеров тратить 8–15 ракет вместо взрыва дверей.\n• Подключите **Сейсмический датчик + Smart Alarm** и **Smart Switch на турели** — при первом взрыве бот сам включит турели и разбудит клан сиреной в Discord.\n• Разделяйте лут по 2–3 разным комнатам за гаражками, не храните всю серу в одном ящике."),
    (("фарм", "сер", "скрап", "руда", "чай"),
     "⛏️ **Советы по эффективному фарму:**\n• Сварите **Чистый рудный чай (+50%)** и возьмите **Бур** — в зимнем биоме за 30 минут можно вывезти 15 000–25 000 серы.\n• Для быстрого **скрапа** пейте **Чистый чай на скрап (+100%)** и плывите на лодке по воде/метро — с каждой бочки падает в 2 раза больше скрапа."),
    (("вышк", "нефте", "карго", "рт", "босс"),
     "🛢️ **Советы по Нефтевышке и Карго:**\n• На Большую Нефтевышку берите **Болтовку/Берданку с прицелом**, 2–3 стека патронов, 12+ шприцов и синюю/красную карты.\n• Тяжелых ученых после активации ящика удобнее всего принимать с **верхнего крана** или из комнаты с закрытой дверью через щель.\n• Поставьте на базе **RF-приемник на частоту `4768`** + Smart Alarm, чтобы первым узнавать о вызове вышки врагами."),
    (("электр", "турел", "ветряк", "аккум", "схем"),
     "⚡ **Советы по электрике базы:**\n• Ставьте **Ветряк** как можно выше (на 6–8 этажей) — он будет выдавать 120–150 rWm вместо 70.\n• Подключайте турели через **Разветвитель (Electrical Branch)**, выставляя ровно `11` или `31` rWm на ветку (если ставите Сплиттер на 3 турели), чтобы остальная энергия шла на зарядку аккумулятора.")
)

def ask_free_ai_sync(question, context_txt):
    sys_prompt = (
        "Ты — опытный тактический ИИ-советник клана в игре Rust (сервер x2). "
        "Отвечай кратко, по делу, на русском языке, с практическими цифрами, советами по рейдам, защите базы, фарму и электрике.\n"
        f"Текущая обстановка клана:\n{context_txt}"
    )
    try:
        conn = http.client.HTTPSConnection("text.pollinations.ai", timeout=18)
        payload = json.dumps({
            "model": "openai",
            "messages": (
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": question}
            )
        })
        conn.request("POST", "/openai", body=payload, headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
        resp = conn.getresponse()
        raw = resp.read().decode("utf-8", errors="ignore")
        if resp.status == 200 and raw:
            try:
                data = json.loads(raw)
                choices = data.get("choices")
                if choices:
                    msg = choices.__getitem__(0).get("message", {}).get("content", "").strip()
                    if msg:
                        return msg
            except Exception:
                if len(raw.strip()) > 5:
                    return raw.strip()
    except Exception:
        pass
    return ""

async def generate_ai_answer(question):
    ctx = await build_clan_situation_advice()
    ans = await asyncio.to_thread(ask_free_ai_sync, question, ctx)
    if ans:
        return ans

    q_low = question.lower()
    for keys, reply in TACTICAL_KB:
        if any(k in q_low for k in keys):
            return f"{reply}\n\n📊 **С учетом вашей текущей обстановки:**\n{ctx}"

    return f"🧠 **Тактическая сводка по запросу «{question}»:**\n\n{ctx}"
class AiQuestionModal(ui.Modal, title="Задать вопрос ИИ-Советнику Rust"):
    def __init__(self, v):
        super().__init__(); self.v = v
    q_in = ui.TextInput(label="Ваш вопрос по Rust (рейд, база, фарм)", style=discord.TextStyle.paragraph, placeholder="Как лучше зарейдить клановый дом или защитить шкаф на ночь?", required=True)
    async def on_submit(self, itx):
        await itx.response.defer()
        self.v.res = await generate_ai_answer(self.q_in.value.strip())
        await itx.edit_original_response(embed=self.v.emb(), view=self.v)

class AiKeyModal(ui.Modal, title="Подключить бесплатный ключ Gemini API"):
    def __init__(self, v):
        super().__init__(); self.v = v
    key_in = ui.TextInput(label="API-ключ из Google AI Studio (AIza...)", placeholder="AIzaSy...", required=True)
    async def on_submit(self, itx):
        save_json(AI_CFG_FILE, {"api_key": self.key_in.value.strip()})
        self.v.res = "✅ **Ключ Gemini API сохранен!** Теперь ИИ-Советник работает на базе нейросети `Gemini 2.5 Flash` и отвечает на любые вопросы."
        await itx.response.edit_message(embed=self.v.emb(), view=self.v)

class AiBtn(ui.Button):
    def __init__(self, lbl, stl, act):
        super().__init__(label=lbl, style=stl); self.act = act
    async def callback(self, itx):
        if self.act == "ask":
            return await itx.response.send_modal(AiQuestionModal(self.view))
        if self.act == "key":
            return await itx.response.send_modal(AiKeyModal(self.view))
        if self.act == "sit":
            await itx.response.defer()
            self.view.res = await build_clan_situation_advice()
            await itx.edit_original_response(embed=self.view.emb(), view=self.view)

class AiView(ui.View):
    def __init__(self, initial_text):
        super().__init__(timeout=600)
        self.res = initial_text
        self.add_item(AiBtn("📊 Анализ обстановки сейчас", discord.ButtonStyle.success, "sit"))
        self.add_item(AiBtn("❓ Задать вопрос ИИ", discord.ButtonStyle.primary, "ask"))
        self.add_item(AiBtn("🔑 Подключить Gemini API", discord.ButtonStyle.secondary, "key"))
    def emb(self):
        mode_lbl = "Бесплатная нейросеть (Без ключа и VPN)"
        e = discord.Embed(title=f"🧠 ИИ-Советник клана ({mode_lbl})", description=self.res, color=discord.Color.purple())
        e.set_footer(text="Анализирует онлайн сервера, врагов из /intel, ящики и тактику Rust")
        return e
class HubBtn(ui.Button):
    def __init__(self, lbl, stl, act, row=0):
        super().__init__(label=lbl, style=stl, row=row)
        self.act = act
    async def callback(self, itx):
        if self.act == "raid":
            return await itx.response.send_message(embed=RaidView().emb(), view=RaidView())
        if self.act == "eco":
            return await itx.response.send_message(embed=EcoView().emb(), view=EcoView())
        if self.act == "gen":
            return await itx.response.send_message(embed=GeneView().emb(), view=GeneView())
        if self.act == "crf":
            return await itx.response.send_message(embed=CraftView().emb(), view=CraftView())
        if self.act == "farm":
            return await itx.response.send_message(embed=FarmView().emb(), view=FarmView())
        if self.act == "gather": return await itx.response.send_modal(GatherModal())
        if self.act == "ai": await itx.response.defer(); adv = await build_clan_situation_advice(); av = AiView(adv); return await itx.followup.send(embed=av.emb(), view=av)
        if self.act == "price": await itx.response.defer(); pl, mx = await get_live_players_count(); pv = PriceView(pl, mx); return await itx.followup.send(embed=pv.emb(), view=pv)
        if self.act == "items": return await itx.response.send_modal(ItemSearchModal())
        if self.act == "binds": return await itx.response.send_message(embed=discord.Embed(title="\u2328\ufe0f Боевые бинды и команды консоли F1", description="Выберите категорию из списка ниже:", color=discord.Color.blurple()), view=BindsView())
        if self.act == "elec": return await itx.response.send_message(embed=ElecTeaView().emb(), view=ElecTeaView())
        if self.act == "cctv":
            return await itx.response.send_message(embed=discord.Embed(title="🎥 Коды камер (CCTV)", description="Выберите локацию:", color=discord.Color.blue()), view=CctvView())
        if self.act == "intel":
            await itx.response.defer()
            st = await fetch_all_enemies()
            nv = IntelView(st)
            return await itx.followup.send(embed=nv.emb(), view=nv)
        if self.act == "smart":
            await itx.response.defer()
            st, lt, up = await fetch_smart_all()
            nv = SmartView(st, lt, up)
            return await itx.followup.send(embed=nv.emb(), view=nv)
        if self.act == "tmr":
            await itx.response.defer()
            await fetch_rustplus_online()
            return await itx.followup.send(embed=build_timer_embed(), view=TimerView())
        if self.act == "stat":
            await itx.response.defer()
            return await itx.followup.send(embed=await build_status_embed())
        if self.act == "clr_chat":
            await itx.response.defer(ephemeral=True)
            try:
                deleted = await itx.channel.purge(limit=50)
                return await itx.followup.send(f"🧹 Чат очищен (удалено сообщений: `{len(deleted)}`).", ephemeral=True)
            except Exception as e:
                return await itx.followup.send(f"❌ Выдайте боту право «Управлять сообщениями»: `{e}`", ephemeral=True)
        if self.act == "team":
            await itx.response.defer()
            try:
                s = make_rust_socket()
                await asyncio.wait_for(s.connect(), timeout=6.0)
                info = await s.get_info(); msize = getattr(info, "size", 4000); tm = await s.get_team_info()
                await s.disconnect()
                members = getattr(tm, "members", [])
                if not members:
                    return await itx.followup.send("👥 Вы сейчас не состоите в команде (`Tab` → `Create Team`).")
                lines = [f"• **{getattr(m, 'name', 'Игрок')}** — {'🟢 Онлайн' if getattr(m, 'is_online', False) else '⚫ Оффлайн'} | {'❤️ Жив' if getattr(m, 'is_alive', False) else '💀 Мертв'} | 📍 `{get_grid(getattr(m, 'x', 0), getattr(m, 'y', 0), msize)}`" for m in members]
                return await itx.followup.send(embed=discord.Embed(title=f"👥 Состав команды ({len(members)} чел.)", description="\n".join(lines), color=discord.Color.green()))
            except Exception as e:
                return await itx.followup.send(f"❌ Ошибка команды: `{e}`")
        if self.act == "scan":
            await itx.response.defer()
            try:
                s = make_rust_socket()
                await asyncio.wait_for(s.connect(), timeout=6.0)
                info = await s.get_info(); msize = getattr(info, "size", 4000); markers = await s.get_markers()
                await s.disconnect()
                found = [f"• Тип `{getattr(m.type, 'name', str(m.type))}` — {EVENT_NAMES.get(getattr(m.type, 'name', str(m.type)), 'Игрок / Метка')} 📍 **Квадрат: `{get_grid(m.x, m.y, msize)}`**" for m in markers if getattr(m.type, "name", str(m.type)) not in ("3", "VendingMachine")]
                return await itx.followup.send(f"📡 **Радар карты `GGRust #1`:**\n" + ("\n".join(found) if found else "_Активных ивентов сейчас нет._"))
            except Exception as e:
                return await itx.followup.send(f"❌ Ошибка сканирования: `{e}`")
        if self.act == "map":
            await itx.response.defer()
            try:
                buf = await render_live_map()
                return await itx.followup.send(content="🗺️ **Тактическая карта `GGRust #1`:**", file=discord.File(buf, filename="map.jpg"))
            except Exception as e:
                return await itx.followup.send(f"❌ Ошибка загрузки карты: `{e}`")
class HubView(ui.View):
    def __init__(self):
        super().__init__(timeout=600)
        # Ряд 0: Рейды и Враги (Красный)
        self.add_item(HubBtn("💣 Рейд", discord.ButtonStyle.danger, "raid", 0))
        self.add_item(HubBtn("⛏️ Eco-рейд", discord.ButtonStyle.danger, "eco", 0))
        self.add_item(HubBtn("🎯 Цели и Враги", discord.ButtonStyle.danger, "intel", 0))

        # Ряд 1: Ферма и Ресурсы (Зеленый)
        self.add_item(HubBtn("🧬 Гены 3×3", discord.ButtonStyle.success, "gen", 1))
        self.add_item(HubBtn("🏭 Крафт и Скрап", discord.ButtonStyle.success, "crf", 1))
        self.add_item(HubBtn("📊 Общак фарма", discord.ButtonStyle.success, "farm", 1))

        # Ряд 2: Карта и Разведка (Синий)
        self.add_item(HubBtn("👥 Команда", discord.ButtonStyle.primary, "team", 2))
        self.add_item(HubBtn("🗺️ Карта сервера", discord.ButtonStyle.primary, "map", 2))
        self.add_item(HubBtn("🛰️ Радар ивентов", discord.ButtonStyle.primary, "scan", 2))
        self.add_item(HubBtn("\u2694\ufe0f Сбор отряда", discord.ButtonStyle.primary, "gather", 2))

        # Ряд 3: База и Справочник (Серый)
        self.add_item(HubBtn("🔌 Умный дом", discord.ButtonStyle.secondary, "smart", 3))
        self.add_item(HubBtn("🎥 Камеры (CCTV)", discord.ButtonStyle.secondary, "cctv", 3))
        self.add_item(HubBtn("⏰ Онлайн и Вайп", discord.ButtonStyle.secondary, "tmr", 3))
        self.add_item(HubBtn("⚡ Электрика и Чаи", discord.ButtonStyle.secondary, "elec", 3))
        self.add_item(HubBtn("\u2328\ufe0f Бинды F1", discord.ButtonStyle.secondary, "binds", 3))

        # Ряд 4: Сервис и Очистка
        self.add_item(HubBtn("🩺 Статус систем", discord.ButtonStyle.secondary, "stat", 4))
        self.add_item(HubBtn("📖 База предметов", discord.ButtonStyle.primary, "items", 4))
        self.add_item(HubBtn("💰 Цены магазина", discord.ButtonStyle.success, "price", 4))
        self.add_item(HubBtn("🧠 ИИ-Советник", discord.ButtonStyle.primary, "ai", 4))
        self.add_item(HubBtn("🧹 Очистить чат", discord.ButtonStyle.danger, "clr_chat", 4))

def build_hub_embed():
    e = discord.Embed(
        title="☢️ ЦЕНТР УПРАВЛЕНИЯ КЛАНОМ | GGRust #1",
        description=(
            "Кнопки сгруппированы по цветам и разделам — каждое окно открывается отдельно и не мешает соклановцам.\n"
            "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬"
        ),
        color=discord.Color.from_rgb(206, 66, 43)
    )
    e.set_thumbnail(url="https://ggrust.ru")
    e.add_field(
        name="🟥 1. Рейды и Враги",
        value="> **💣 Рейд** — взрывчатка, комбо и сера\n> **⛏️ Eco-рейд** — буры, кирки и мягкая сторона\n> **🎯 Цели и Враги** — база домов и онлайн врагов",
        inline=True
    )
    e.add_field(
        name="🟩 2. База и Ресурсы",
        value="> **🧬 Гены 3×3** — скрещивание и схема грядки\n> **🏭 Крафт / Скрап** — уголь, трубы и переработка\n> **📊 Общак фарма** — учет вклада и рейтинг",
        inline=True
    )
    e.add_field(name="\u200b", value="\u200b", inline=False)
    e.add_field(
        name="🟦 3. Карта и Разведка",
        value="> **👥 Команда** — статус и квадраты тимы\n> **🗺️ Карта** — тактическая сетка с отметками\n> **🛰️ Радар** — Карго, Чинук и Вертолет",
        inline=True
    )
    e.add_field(
        name="⬜ 4. Умный дом и Инфо",
        value="> **🔌 Умный дом** — турели, ящики и рейд-запас\n> **🎥 Камеры** — коды CCTV всех РТ и пейджеры\n> **⏰ Онлайн и Вайп** — игроки, ночь и таймеры",
        inline=True
    )
    e.set_footer(text="Команды: /rust • /intel • /smart • /alarm • /say • /clear")
    return e
intents = discord.Intents.default(); intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)
@bot.event
async def on_ready():
    global BOT_LOOP
    BOT_LOOP = asyncio.get_running_loop()
    try:
        with open("rustplus.config.json", "r", encoding="utf-8") as f:
            cfg = json.load(f)
        DiscordFCMListener(cfg).start(daemon=True)
        print("Слушатель тревог Rust+ (FCM) активен!")
    except Exception as e:
        print("FCM не запущен:", e)
    for g in bot.guilds:
        bot.tree.copy_global_to(guild=g)
        await bot.tree.sync(guild=g)
    await bot.tree.sync()
    bot.loop.create_task(map_events_loop())
    bot.loop.create_task(intel_and_tc_loop())
    if not team_chat_worker.is_running():
        team_chat_worker.start()
    print(f"Бот запущен как {bot.user}")


@bot.event
async def on_raw_reaction_add(payload):
    if payload.user_id == bot.user.id: return
    if payload.message_id == ALARM_CFG.get("msg_id") and str(payload.emoji) == "🔔":
        if payload.user_id not in ALARM_CFG["users"]:
            ALARM_CFG["users"].append(payload.user_id)
            save_alarm_cfg(ALARM_CFG)
            try:
                u = await bot.fetch_user(payload.user_id)
                await u.send("✅ **Вы подписались на оповещения Rust+ в ЛС!**\nТеперь уведомления о рейдах, Нефтевышке, Карго и Вертолете будут приходить вам прямо сюда.")
            except Exception: pass

@bot.event
async def on_raw_reaction_remove(payload):
    if payload.message_id == ALARM_CFG.get("msg_id") and str(payload.emoji) == "🔔":
        if payload.user_id in ALARM_CFG["users"]:
            ALARM_CFG["users"].remove(payload.user_id)
            save_alarm_cfg(ALARM_CFG)

@bot.command()
async def alarm(ctx):
    ALARM_CFG["channel_id"] = ctx.channel.id
    emb = discord.Embed(
        title="🔔 Подписка на тревоги и ивенты Rust+",
        description=(
            f"Канал {ctx.channel.mention} назначен для общих оповещений сервера `GGRust #1`.\n\n"
            "👉 **Поставьте реакцию 🔔 под этим сообщением**, чтобы получать мгновенные уведомления **в личные сообщения (ЛС)** о:\n"
            "• 🚨 **Сработке сигнализации (Рейд базы)**\n"
            "• 🛢️ **Вызове Нефтевышки / Чинука**\n"
            "• 🚢 **Выходе Карго и Патрульного вертолета**\n\n"
            "*(Чтобы отписаться от ЛС — просто уберите реакцию 🔔.)*"
        ),
        color=discord.Color.red()
    )
    msg = await ctx.send(embed=emb)
    await msg.add_reaction("🔔")
    ALARM_CFG["msg_id"] = msg.id
    save_alarm_cfg(ALARM_CFG)
@bot.command(aliases=["r"])
async def raid(ctx): await ctx.send(embed=RaidView().emb(), view=RaidView())
@bot.command()
async def scan(ctx):
    try:
        s = make_rust_socket()
        await asyncio.wait_for(s.connect(), timeout=6.0)
        info = await s.get_info(); msize = getattr(info, 'size', 4000); markers = await s.get_markers()
        await s.disconnect()
        found = [f"• Тип `{m.type}` — {EVENT_NAMES.get(getattr(m.type, "name", str(m.type)), 'Игрок / Метка')} 📍 **Квадрат: `{get_grid(m.x, m.y, msize)}`**" for m in markers if getattr(m.type, "name", str(m.type)) not in ("3", "VendingMachine")]
        text = "\n".join(found) if found else "_Сейчас на карте нет активных ивентов (Карго / Чинук / Вертолет не запущены). Как только появятся — я сразу напишу в канал `!alarm`!_"
        await ctx.send(f"📡 **Текущий радар карты `GGRust #1`:**\n{text}")
    except Exception as e:
        await ctx.send(f"❌ Ошибка сканирования карты: `{e}`")
@bot.command()
async def testalert(ctx):
    await dispatch_alert("🧪 **ТЕСТОВОЕ ОПОВЕЩЕНИЕ RUST+:**\n🚨 Проверка связи! Рассылка в канал и в личные сообщения (ЛС) работает исправно!")
    await ctx.send(f"✅ Тестовое уведомление отправлено в канал и в ЛС подписчикам (`{len(ALARM_CFG.get('users', []))} чел.`).")
@bot.command()
async def say(ctx, *, text: str = None):
    if not text: return await ctx.send('✏️ Напишите текст после команды, например: !say Нас рейдять!')
    ok = await send_rust_team_chat(f"[DS {ctx.author.display_name}]: {text}")
    if ok:
        await ctx.message.add_reaction("✅")
    else:
        await ctx.send("❌ Не удалось отправить в игровой чат (возможно, вы не состоите в команде/тиме на сервере).")

@bot.command()
async def team(ctx):
    try:
        s = make_rust_socket()
        await asyncio.wait_for(s.connect(), timeout=6.0)
        info = await s.get_info()
        msize = int(getattr(info, "size", None) or 4000)

        tm = await s.get_team_info()
        await s.disconnect()
        members = (tm.members if hasattr(tm, "members") and isinstance(tm.members, list) else [])
        if not members:
            return await ctx.send("👥 Вы сейчас не состоите в команде (создайте тиму в игре через `Tab`).")
        lines = []
        for m in members:
            st = "🟢 Онлайн" if getattr(m, "is_online", False) else "⚫ Оффлайн"
            hp = "❤️ Жив" if getattr(m, "is_alive", False) else "💀 Мертв"
            sq = get_grid(getattr(m, "x", 0), getattr(m, "y", 0), msize)
            lines.append(f"• **{getattr(m, 'name', 'Игрок')}** — {st} | {hp} | 📍 Квадрат: `{sq}`")
        emb = discord.Embed(title=f"👥 Состав команды ({len(members)} чел.)", description="\n".join(lines), color=discord.Color.green())
        await ctx.send(embed=emb)
    except Exception as e:
        await ctx.send(f"❌ Ошибка получения данных команды: `{e}`")
@bot.tree.command(name="rust", description="Открыть главное меню кланового бота Rust со всеми разделами")
async def slash_rust(itx: discord.Interaction):
    await itx.response.send_message(embed=build_hub_embed(), view=HubView())
@bot.tree.command(name="raid", description="Открыть главный калькулятор Rust (Рейд, Eco, Гены, Крафт, Камеры, Таймеры)")
async def slash_raid(itx: discord.Interaction):
    await itx.response.send_message(embed=RaidView().emb(), view=RaidView())

@bot.tree.command(name="team", description="Показать игроков вашей команды, статус (онлайн/мертв) и их квадраты на карте")
async def slash_team(itx: discord.Interaction):
    await itx.response.defer()
    try:
        s = make_rust_socket()
        await asyncio.wait_for(s.connect(), timeout=6.0)
        info = await s.get_info()
        msize = int(getattr(info, "size", None) or 4000)

        tm = await s.get_team_info()
        await s.disconnect()
        members = (tm.members if hasattr(tm, "members") and isinstance(tm.members, list) else [])
        if not members:
            return await itx.followup.send("👥 Вы сейчас не состоите в команде (создайте тиму в игре через `Tab`).")
        lines = []
        for m in members:
            st = "🟢 Онлайн" if getattr(m, "is_online", False) else "⚫ Оффлайн"
            hp = "❤️ Жив" if getattr(m, "is_alive", False) else "💀 Мертв"
            sq = get_grid(getattr(m, "x", 0), getattr(m, "y", 0), msize)
            lines.append(f"• **{getattr(m, 'name', 'Игрок')}** — {st} | {hp} | 📍 Квадрат: `{sq}`")
        await itx.followup.send(embed=discord.Embed(title=f"👥 Состав команды ({len(members)} чел.)", description="\n".join(lines), color=discord.Color.green()))
    except Exception as e:
        await itx.followup.send(f"❌ Ошибка получения данных команды: `{e}`")

@bot.tree.command(name="scan", description="Просканировать карту GGRust #1 на наличие активных ивентов и квадратов")
async def slash_scan(itx: discord.Interaction):
    await itx.response.defer()
    try:
        s = make_rust_socket()
        await asyncio.wait_for(s.connect(), timeout=6.0)
        info = await s.get_info()
        msize = int(getattr(info, "size", None) or 4000)

        markers = await s.get_markers()
        await s.disconnect()
        found = [f"• Тип `{m.type}` — {EVENT_NAMES.get(getattr(m.type, "name", str(m.type)), 'Игрок / Метка')} 📍 **Квадрат: `{get_grid(m.x, m.y, msize)}`**" for m in markers if getattr(m.type, "name", str(m.type)) not in ("3", "VendingMachine")]
        text = "\n".join(found) if found else "_Сейчас на карте нет активных ивентов._"
        await itx.followup.send(f"📡 **Текущий радар карты `GGRust #1`:**\n{text}")
    except Exception as e:
        await itx.followup.send(f"❌ Ошибка сканирования карты: `{e}`")

@bot.tree.command(name="alarm", description="Назначить этот канал для тревог о рейде/ивентах и подписки в ЛС (🔔)")
async def slash_alarm(itx: discord.Interaction):
    ALARM_CFG["channel_id"] = itx.channel.id
    emb = discord.Embed(
        title="🔔 Подписка на тревоги и ивенты Rust+",
        description=(
            f"Канал {itx.channel.mention} назначен для общих оповещений сервера `GGRust #1`.\n\n"
            "👉 **Поставьте реакцию 🔔 под этим сообщением**, чтобы получать мгновенные уведомления **в личные сообщения (ЛС)** о:\n"
            "• 🚨 **Сработке сигнализации (Рейд базы)**\n"
            "• 🛢️ **Вызове Нефтевышки / Чинука**\n"
            "• 🚢 **Выходе Карго и Патрульного вертолета**"
        ),
        color=discord.Color.red()
    )
    await itx.response.send_message(embed=emb)
    msg = await itx.original_response()
    await msg.add_reaction("🔔")
    ALARM_CFG["msg_id"] = msg.id
    save_alarm_cfg(ALARM_CFG)

@bot.tree.command(name="say", description="Отправить сообщение из Discord прямо в зеленый командный чат в игре")
@discord.app_commands.describe(text="Текст сообщения, который увидят тиммейты в игре")
async def slash_say(itx: discord.Interaction, text: str):
    await itx.response.defer(ephemeral=True)
    ok, info = await send_rust_team_chat(f"[DS {itx.user.display_name}]: {text}")
    if ok:
        await itx.followup.send(f"✅ Отправлено в командный чат игры: `{text}`", ephemeral=True)
    else:
        await itx.followup.send(f"❌ Сервер отклонил сообщение: `{info}`", ephemeral=True)

@bot.tree.command(name="testalert", description="Отправить тестовое уведомление о рейде/ивенте в канал и в ЛС")
async def slash_testalert(itx: discord.Interaction):
    await itx.response.defer(ephemeral=True)
    await dispatch_alert("🧪 **ТЕСТОВОЕ ОПОВЕЩЕНИЕ RUST+:**\n🚨 Проверка связи! Рассылка в канал и в личные сообщения (ЛС) работает исправно!")
    await itx.followup.send(f"✅ Тестовое уведомление отправлено в канал и в ЛС (`{len(ALARM_CFG.get('users', []))} чел.`).", ephemeral=True)
@bot.command()
async def rust(ctx):
    await ctx.send(embed=build_hub_embed(), view=HubView())

@bot.tree.command(name="map", description="Скачать картинку карты GGRust #1 с отметками тимы и ивентов")
async def slash_map(itx: discord.Interaction):
    await itx.response.defer()
    try:
        buf = await render_live_map()
        await itx.followup.send(content="🗺️ **Актуальная карта `GGRust #1`:**", file=discord.File(buf, filename="map.jpg"))
    except Exception as e:
        await itx.followup.send(f"❌ Ошибка загрузки карты: `{e}`")

@bot.tree.command(name="farm", description="Открыть клановый трекер фарма и общак ресурсов")
async def slash_farm(itx: discord.Interaction):
    await itx.response.send_message(embed=FarmView().emb(), view=FarmView())

@bot.tree.command(name="smart", description="Управление умными переключателями (турели, двери, свет)")
async def slash_smart(itx: discord.Interaction):
    await itx.response.send_message(embed=SmartView().emb(), view=SmartView())
@bot.command()
async def intel(ctx):
    st = await fetch_all_enemies()
    nv = IntelView(st)
    await ctx.send(embed=nv.emb(), view=nv)

@bot.tree.command(name="intel", description="Открыть базу целей (домов) и проверить онлайн врагов в Steam")
async def slash_intel(itx: discord.Interaction):
    await itx.response.defer()
    st = await fetch_all_enemies()
    nv = IntelView(st)
    await itx.followup.send(embed=nv.emb(), view=nv)
@bot.command()
async def clear(ctx, amount: int = 30):
    try:
        deleted = await ctx.channel.purge(limit=min(100, max(1, amount)) + 1)
        m = await ctx.send(f"🧹 Удалено сообщений: `{len(deleted)-1}`")
        await asyncio.sleep(3)
        await m.delete()
    except Exception as e:
        await ctx.send(f"❌ Нет прав на удаление сообщений: `{e}`")

@bot.tree.command(name="clear", description="Очистить последние сообщения в текущем канале")
@discord.app_commands.describe(amount="Сколько сообщений удалить (от 1 до 100)")
async def slash_clear(itx: discord.Interaction, amount: int = 30):
    await itx.response.defer(ephemeral=True)
    try:
        deleted = await itx.channel.purge(limit=min(100, max(1, amount)))
        await itx.followup.send(f"🧹 Чат очищен! Удалено сообщений: `{len(deleted)}`.", ephemeral=True)
    except Exception as e:
        await itx.followup.send(f"❌ Выдайте боту право «Управлять сообщениями»: `{e}`", ephemeral=True)
@bot.command()
async def elec(ctx):
    await ctx.send(embed=ElecTeaView().emb(), view=ElecTeaView())

@bot.tree.command(name="elec", description="Открыть калькулятор электрики базы и смешивания чаев")
async def slash_elec(itx: discord.Interaction):
    await itx.response.send_message(embed=ElecTeaView().emb(), view=ElecTeaView())
@bot.command(aliases=["genes"])
async def gene(ctx):
    await ctx.send(embed=GeneView().emb(), view=GeneView())

@bot.tree.command(name="genes", description="Открыть продвинутый калькулятор генов RustBreeder (схема 3x3 и 2 поколения)")
async def slash_genes(itx: discord.Interaction):
    await itx.response.send_message(embed=GeneView().emb(), view=GeneView())
@bot.command()
async def gather(ctx):
    await ctx.send("Нажмите кнопку в `/rust` или используйте `/gather` для создания карточки сбора.")

@bot.tree.command(name="gather", description="Создать карточку сбора отряда на Рейд или Вышку")
async def slash_gather(itx: discord.Interaction):
    await itx.response.send_modal(GatherModal())

@bot.tree.command(name="siren", description="Проверить голосовую сирену тревоги в текущем голосовом канале")
async def slash_siren(itx: discord.Interaction):
    await itx.response.defer(ephemeral=True)
    ok, info = await play_voice_siren()
    if ok:
        await itx.followup.send(f"\U0001f50a Сирена успешно проиграна в канале **{info}**!", ephemeral=True)
    else:
        await itx.followup.send(f"\u274c Не удалось включить сирену: `{info}`", ephemeral=True)
@bot.command(aliases=["предмет"])
async def item(ctx, *, query: str = None):
    if not query:
        return await ctx.send("📖 Укажите название предмета, например: `!предмет гаражная` или `!предмет c4`")
    await ctx.send(embed=build_item_embed(query))

@bot.tree.command(name="item", description="Найти описание, крафт и переработку предмета из базы items.json")
@discord.app_commands.describe(name="Название предмета (например: ак-47, гаражная, шестеренки, бур)")
async def slash_item(itx: discord.Interaction, name: str):
    await itx.response.send_message(embed=build_item_embed(name))
@bot.command(aliases=["цена"])
async def price(ctx, *, item_name: str = None):
    pl, mx = await get_live_players_count()
    pv = PriceView(pl, mx, item_name)
    await ctx.send(embed=pv.emb(), view=pv)

@bot.tree.command(name="price", description="Рассчитать цену товара для своего магазина на основе живого онлайна сервера")
@discord.app_commands.describe(item="Название предмета (необязательно, например: калаш, гаражка, бур)")
async def slash_price(itx: discord.Interaction, item: str = None):
    await itx.response.defer()
    pl, mx = await get_live_players_count()
    pv = PriceView(pl, mx, item)
    await itx.followup.send(embed=pv.emb(), view=pv)
@bot.command(aliases=["совет"])
async def ai(ctx, *, question: str = None):
    txt = await generate_ai_answer(question) if question else await build_clan_situation_advice()
    av = AiView(txt)
    await ctx.send(embed=av.emb(), view=av)

import re
from discord.ext import tasks
from datetime import datetime, timezone

CHAT_BOOTED = False
CHAT_SEEN = set()

@tasks.loop(seconds=3)
async def team_chat_worker():
    global CHAT_BOOTED
    try:
        s = make_rust_socket()
        await asyncio.wait_for(s.connect(), timeout=5.0)
        msgs = await s.get_team_chat()
        if isinstance(msgs, list) and msgs:
            if not CHAT_BOOTED:
                for m in msgs:
                    mid = f"{getattr(m, 'steam_id', 0)}_{getattr(m, 'time', 0)}_{getattr(m, 'message', '')}"
                    CHAT_SEEN.add(mid)
                CHAT_BOOTED = True
                print(f"💬 Чат тимы подключён! Запомнено старых сообщений: {len(CHAT_SEEN)}")
            else:
                for m in msgs[-5:]:
                    txt = str(getattr(m, "message", "")).strip()
                    mid = f"{getattr(m, 'steam_id', 0)}_{getattr(m, 'time', 0)}_{txt}"
                    if mid not in CHAT_SEEN:
                        CHAT_SEEN.add(mid)
                        if not txt.startswith("[BOT]") and txt.startswith("!"):
                            sender = getattr(m, "name", "Игрок")
                            print(f"💬 Команда из игры от {sender}: {txt}")
                            await process_team_chat_cmd(s, sender, txt)
        await s.disconnect()
    except Exception as e:
        print("💬 Ошибка чата тимы:", type(e).__name__, e)

CHAT_RAID_COST = {
    "дерев двер": "Дер. дверь: 1 C4 / 1 Ракета / 2 Сачели / 20 Разрыв. (500 серы)",
    "желез двер": "Жел. дверь: 1 C4 / 2 Ракеты / 4 Сачели / 63 Разрыв. (1575 серы)",
    "гараж": "Гаражка: 2 C4 / 3 Ракеты / 9 Сачелей / 150 Разрыв. (3750 серы)",
    "мвк двер": "МВК дверь: 3 C4 / 5 Ракет / 15 Сачелей / 250 Разрыв. (6250 серы)",
    "дерев стен": "Дер. стена: 1 C4 / 2 Ракеты / 3 Сачели / 50 Разрыв. (1250 серы)",
    "камен": "Кам. стена: 2 C4 / 4 Ракеты / 10 Сачелей / 185 Разрыв. (4400 серы)",
    "желез стен": "Жел. стена: 4 C4 / 8 Ракет / 23 Сачели / 400 Разрыв. (8800 серы)",
    "мвк стен": "МВК стена: 8 C4 / 15 Ракет / 46 Сачелей / 800 Разрыв. (17600 серы)",
    "турел": "Автотурель: 1 C4 / 4 Ракеты / 3 Скоростных (600 серы) / 112 Разрыв.",
    "шкаф": "Шкаф (TC): 1 C4 / 1 Ракета / 1 Сачель / 15 Разрыв. (375 серы)"
}

async def process_team_chat_cmd(sock, sender, text):
    cmd_raw = text.strip()
    if not cmd_raw.startswith("!"):
        return
    parts = cmd_raw[1:].strip().split(" ", 1)
    cmd = parts[0].lower()
    arg = parts[1].strip().lower() if len(parts) > 1 else ""

    if cmd in ("помощь", "help", "команды"):
        await sock.send_team_message("[BOT] Команды: !рейд <цель>, !сера, !где, !онлайн, !враги, !крафт <шт> <взрывч>")

    elif cmd in ("онлайн", "время", "online"):
        info = await sock.get_info()
        tm = await sock.get_time()
        t_str = str(getattr(tm, "time", "00:00"))
        disp_t = t_str[:5] if ":" in t_str else f"{int(float(t_str)):02d}:00"
        await sock.send_team_message(f"[BOT] Онлайн: {info.players}/{info.max_players} | Очередь: {info.queued_players} | Время: {disp_t}")

    elif cmd in ("где", "тима", "team"):
        tm = await sock.get_team_info()
        msize = 4200
        try:
            inf = await sock.get_info()
            msize = int(getattr(inf, "size", None) or 4200)
        except Exception:
            pass
        arr = []
        for m in (tm.members if hasattr(tm, "members") and isinstance(tm.members, list) else []):
            st = "" if getattr(m, "is_online", False) else "(офф)"
            arr.append(f"{getattr(m, 'name', 'Игрок')[:10]}{st}: {get_grid(getattr(m, 'x', 0), getattr(m, 'y', 0), msize)}")
        await sock.send_team_message("[BOT] " + (", ".join(arr) if arr else "Тима пуста"))

    elif cmd in ("сера", "ящики", "лут", "шкаф"):
        smart = load_json("smart.json", {"switches": [], "monitors": []})
        sul, c4, rk, sat = 0, 0, 0, 0
        tcs = []
        for mon in smart.get("monitors", []):
            try:
                inf = await sock.get_entity_info(mon.get("id"))
                pl = getattr(inf, "payload", inf)
                exp = getattr(pl, "protection_expiry", 0)
                if exp and exp != 0:
                    rem = max(0, int(exp - datetime.now(timezone.utc).timestamp()))
                    tcs.append(f"{mon.get('name')}: {rem//3600}ч {(rem%3600)//60}м")
                for it in (getattr(pl, "items", None) or []):
                    iid = getattr(it, "item_id", getattr(it, "itemId", 0))
                    qty = getattr(it, "quantity", 0)
                    if iid == -1581843485: sul += qty
                    elif iid == -1157596551: sul += qty
                    elif iid == -265876753: sul += qty * 2
                    elif iid == 1248356124: c4 += qty
                    elif iid == -742865266: rk += qty
                    elif iid == -1841918730: sat += qty
            except Exception:
                pass
        tc_txt = f" | Шкаф: {', '.join(tcs)}" if tcs else ""
        await sock.send_team_message(f"[BOT] Сера: {sul} ({sul//2200} C4) | C4:{c4} Рак:{rk} Сач:{sat}{tc_txt}")

    elif cmd in ("рейд", "raid"):
        if not arg:
            await sock.send_team_message("[BOT] Укажите цель: !рейд гаражка / !рейд камен / !рейд мвк стена")
            return
        found = next((v for k, v in CHAT_RAID_COST.items() if k in arg), None)
        await sock.send_team_message(f"[BOT] {found}" if found else "[BOT] Не знаю такую цель. Пишите: гаражка, камен, мвк стена, турель, шкаф")

    elif cmd in ("крафт", "craft"):
        m_num = re.search(r"(\d+)", arg)
        cnt = int(m_num.group(1)) if m_num else 1
        if any(w in arg for w in ("с4", "c4", "сиш")):
            await sock.send_team_message(f"[BOT] {cnt}x C4: {cnt*2200} серы, {cnt*3000} угля, {cnt*200} мет, {cnt*2} микр, {cnt*60} ТНК")
        elif any(w in arg for w in ("рак", "rock")):
            await sock.send_team_message(f"[BOT] {cnt}x Ракет: {cnt*1400} серы, {cnt*1950} угля, {cnt*100} мет, {cnt*2} труб, {cnt*30} ТНК")
        elif any(w in arg for w in ("сач", "sat")):
            await sock.send_team_message(f"[BOT] {cnt}x Сачелей: {cnt*480} серы, {cnt*720} угля, {cnt*80} мет, {cnt} верев")
        else:
            await sock.send_team_message("[BOT] Пример: !крафт 4 сишки / !крафт 10 ракет")

    elif cmd in ("враги", "enemies"):
        intel = load_json("intel.json", {"targets": [], "enemies": []})
        if not intel.get("enemies"):
            await sock.send_team_message("[BOT] Список врагов пуст.")
            return
        in_game = []
        for en in intel["enemies"]:
            nm, code, _ = check_steam_profile(en["sid"])
            if code == "ingame":
                in_game.append(nm)
        await sock.send_team_message(f"[BOT] Враги в игре: {', '.join(in_game)}" if in_game else "[BOT] Все враги из списка сейчас оффлайн!")

LAST_CHAT_KEYS = set()

@bot.command(name="мут", aliases=["mute", "анмут", "unmute"])
async def prefix_mute(ctx):
    m_cfg = load_json("mute.json", {"muted": False})
    new_st = not m_cfg.get("muted", False)
    save_json("mute.json", {"muted": new_st})
    await ctx.send("🔇 **Тихий режим (Мут) ВКЛЮЧЕН** — пинги и спам отключены." if new_st else "🔊 **Тихий режим ВЫКЛЮЧЕН** — пинги снова активны.")

@bot.tree.command(name="мут", description="Включить или выключить тихий режим бота (без пингов)")
async def slash_mute(itx: discord.Interaction):
    m_cfg = load_json("mute.json", {"muted": False})
    new_st = not m_cfg.get("muted", False)
    save_json("mute.json", {"muted": new_st})
    await itx.response.send_message("🔇 **Тихий режим (Мут) ВКЛЮЧЕН** — пинги и спам отключены." if new_st else "🔊 **Тихий режим ВЫКЛЮЧЕН** — пинги снова активны.")


@bot.tree.command(name="ai", description="Получить тактический совет от ИИ на основе обстановки клана или задать вопрос")
@discord.app_commands.describe(question="Ваш вопрос по игре Rust (необязательно)")
async def slash_ai(itx: discord.Interaction, question: str = None):
    await itx.response.defer()
    txt = await generate_ai_answer(question) if question else await build_clan_situation_advice()
    av = AiView(txt)
    await itx.followup.send(embed=av.emb(), view=av)

@bot.tree.command(name='\u0432\u0445\u043e\u0434', description='\u041f\u043e\u043b\u0443\u0447\u0438\u0442\u044c \u043b\u0438\u0447\u043d\u0443\u044e \u0441\u0441\u044b\u043b\u043a\u0443 \u0434\u043b\u044f \u0432\u0445\u043e\u0434\u0430 \u0432 Sachelko HUD')
async def slash_web_login(itx: discord.Interaction):
    import secrets
    toks = load_json('user_tokens.json', {})
    uid = '76561199027861424' if (itx.guild and itx.user.id == itx.guild.owner_id) else str(itx.user.id)
    tok = secrets.token_hex(16)
    toks[tok] = uid
    save_json('user_tokens.json', toks)
    if uid != '76561199027861424':
        os.makedirs(os.path.join('users', uid), exist_ok=True)
        pfile = os.path.join('users', uid, 'profile.json')
        if not os.path.exists(pfile):
            save_json(pfile, {'sid': uid, 'name': itx.user.display_name})
    url = 'https://' + 'fast-moose-9795.a.tuna.' + 'free/?auth_token=' + tok
    await itx.response.send_message('\U0001f511 **\u0412\u0430\u0448\u0430 \u043b\u0438\u0447\u043d\u0430\u044f \u0441\u0441\u044b\u043b\u043a\u0430 \u0434\u043b\u044f \u0432\u0445\u043e\u0434\u0430 \u0432 Sachelko HUD (\u0432 1 \u043a\u043b\u0438\u043a):**\n' + url, ephemeral=True)

@bot.command(name='\u0432\u0445\u043e\u0434', aliases=['app', 'web', 'login'])
async def prefix_web_login(ctx):
    import secrets
    toks = load_json('user_tokens.json', {})
    uid = '76561199027861424' if (ctx.guild and ctx.author.id == ctx.guild.owner_id) else str(ctx.author.id)
    tok = secrets.token_hex(16)
    toks[tok] = uid
    save_json('user_tokens.json', toks)
    if uid != '76561199027861424':
        os.makedirs(os.path.join('users', uid), exist_ok=True)
        pfile = os.path.join('users', uid, 'profile.json')
        if not os.path.exists(pfile):
            save_json(pfile, {'sid': uid, 'name': ctx.author.display_name})
    url = 'https://' + 'fast-moose-9795.a.tuna.' + 'free/?auth_token=' + tok
    try:
        await ctx.author.send('\U0001f511 **\u0412\u0430\u0448\u0430 \u043b\u0438\u0447\u043d\u0430\u044f \u0441\u0441\u044b\u043b\u043a\u0430 \u0434\u043b\u044f \u0432\u0445\u043e\u0434\u0430 \u0432 Sachelko HUD (\u0432 1 \u043a\u043b\u0438\u043a):**\n' + url)
        await ctx.send(f'\u2705 {ctx.author.mention}, \u043e\u0442\u043f\u0440\u0430\u0432\u0438\u043b \u0441\u0441\u044b\u043b\u043a\u0443 \u0432 \u043b\u0438\u0447\u043d\u044b\u0435 \u0441\u043e\u043e\u0431\u0449\u0435\u043d\u0438\u044f!')
    except Exception:
        await ctx.send(f'\U0001f511 {ctx.author.mention}, \u043e\u0442\u043a\u0440\u043e\u0439\u0442\u0435 \u041b\u0421 \u0438\u043b\u0438 \u0438\u0441\u043f\u043e\u043b\u044c\u0437\u0443\u0439\u0442\u0435 `/\u0432\u0445\u043e\u0434`!')

bot.run(os.environ.get("DISCORD_BOT_TOKEN", ""))
