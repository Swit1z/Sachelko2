import os
import re
import json
import time
import numpy as np
from PIL import Image, ImageGrab, ImageOps

try:
    from rapidocr_onnxruntime import RapidOCR
    OCR_ENGINE = RapidOCR()
except Exception:
    OCR_ENGINE = None

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def scan_rust_loot_box():
    if OCR_ENGINE is None:
        return {"ok": False, "err": "?????????? rapidocr-onnxruntime: py -m pip install rapidocr-onnxruntime"}

    img = ImageGrab.grab()
    w, h = img.size
    box_crop = img.crop((int(w * 0.55), int(h * 0.12), int(w * 0.96), int(h * 0.88)))
    box_crop.save(os.path.join(BASE_DIR, "last_scan_debug.png"))
    rgb_crop = np.array(box_crop.convert("RGB"))

    up = box_crop.resize((box_crop.width * 2, box_crop.height * 2), Image.Resampling.LANCZOS)
    gray = ImageOps.grayscale(up)
    bw = gray.point(lambda p: 255 if p > 195 else 0)
    arr = np.array(bw.convert("RGB"))

    res, _ = OCR_ENGINE(arr)
    est_sulfur = 0
    est_gunpowder = 0
    est_explosives = 0
    raw_texts = []
    has_powder_word = False

    if res:
        for item in res:
            txt = str(item[1]).strip().lower()
            raw_texts.append(txt)
            if "powder" in txt or "?????" in txt:
                has_powder_word = True

        for item in res:
            pts = item[0]
            txt = str(item[1]).strip().lower()
            m = re.search(r"[x??]?\s*(\d{1,6})", txt)
            if not m:
                continue
            val = int(m.group(1))
            if not (0 < val <= 100000):
                continue

            if val < 200:
                est_explosives += val
                continue

            # ??????????? ???? ?????? ???/????? ?????? ?????????? ? ????? ?????
            cx = int(sum(p[0] for p in pts) / 8.0)
            cy = int(sum(p[1] for p in pts) / 8.0)
            y1 = max(0, cy - 42)
            y2 = max(y1 + 4, cy - 8)
            x1 = max(0, cx - 36)
            x2 = min(rgb_crop.shape[1], cx + 10)
            patch = rgb_crop[y1:y2, x1:x2]

            is_gp = False
            is_coal = False
            if patch.size > 0:
                mean_rgb = patch.mean(axis=(0, 1))
                r_m, g_m, b_m = float(mean_rgb[0]), float(mean_rgb[1]), float(mean_rgb[2])
                sat = max(r_m, g_m, b_m) - min(r_m, g_m, b_m)
                lum = (r_m + g_m + b_m) / 3.0
                # ?????? ???? ????? ??????? ???????????? (r > b + 28 ? g > b + 20)
                is_yellow_sulfur = (r_m > b_m + 25 and g_m > b_m + 18 and sat > 28)
                if not is_yellow_sulfur:
                    if lum < 46:
                        is_coal = True
                    elif 46 <= lum <= 145 and sat < 36:
                        is_gp = True

            if is_gp or (has_powder_word and not is_coal and val in (1000, 500, 250)):
                est_gunpowder += val
            elif not is_coal:
                est_sulfur += val

    total_sulfur_eq = est_sulfur + (est_gunpowder * 2)
    craftable_c4 = total_sulfur_eq // 2200
    craftable_rockets = total_sulfur_eq // 1400

    stash_path = os.path.join(BASE_DIR, "stash.json")
    stash = {
        "sulfur": est_sulfur,
        "gunpowder": est_gunpowder,
        "total_sulfur_eq": total_sulfur_eq,
        "c4": 0,
        "rockets": 0,
        "satchels": 0,
        "explosives_cnt": est_explosives,
        "raw": raw_texts[:25],
        "ts": time.time()
    }
    with open(stash_path, "w", encoding="utf-8") as f:
        json.dump(stash, f, ensure_ascii=False, indent=2)

    summary = (
        f"?? ????: ???? ~{est_sulfur:,} | ????? ~{est_gunpowder:,} (= {est_gunpowder*2:,} ????) | "
        f"?????: {total_sulfur_eq:,} ???? ({craftable_c4} C4 / {craftable_rockets} ?????) | ??????????: {est_explosives} ??."
    ).replace(",", " ")

    ov_path = os.path.join(BASE_DIR, "overlay_msg.json")
    with open(ov_path, "w", encoding="utf-8") as f:
        json.dump({"ts": time.time(), "text": summary}, f, ensure_ascii=False)

    return {"ok": True, "summary": summary, "stash": stash}

from itertools import combinations

GENE_WEIGHT = {"G": 3, "Y": 3, "H": 1, "W": -4, "X": -4}

def cross_genes(clone_list):
    # В Rust каждый из 6 слотов наследует ген с наибольшим весом (G/Y/H = 0.6, W/X = 1.0)
    res = []
    for pos in range(6):
        scores = {}
        for cl in clone_list:
            g = cl[pos]
            w = 1.0 if g in ("W", "X") else 0.6
            scores[g] = scores.get(g, 0.0) + w
        best_g = max(scores.items(), key=lambda x: x[1])[0]
        res.append(best_g)
    return "".join(res)

def score_genotype(geno):
    return sum(GENE_WEIGHT.get(c, 0) for c in geno)

def reset_rust_genes():
    genes_path = os.path.join(BASE_DIR, "genes.json")
    with open(genes_path, "w", encoding="utf-8") as f:
        json.dump({"clones": [], "best_child": "", "parents": [], "ts": time.time()}, f, ensure_ascii=False, indent=2)
    with open(os.path.join(BASE_DIR, "overlay_msg.json"), "w", encoding="utf-8") as f:
        json.dump({"ts": time.time(), "text": "🧬 База генов очищена! Кликайте по новым клонам и жмите Alt+2."}, f, ensure_ascii=False)

def scan_rust_genes():
    if OCR_ENGINE is None:
        return {"ok": False, "err": "Установите rapidocr-onnxruntime"}

    img = ImageGrab.grab()
    w, h = img.size
    crop = img.crop((int(w * 0.32), int(h * 0.12), int(w * 0.96), int(h * 0.88)))
    crop.save(os.path.join(BASE_DIR, "last_genes_debug.png"))

    up = crop.resize((crop.width * 2, crop.height * 2), Image.Resampling.LANCZOS)
    arr = np.array(up.convert("RGB"))
    res, _ = OCR_ENGINE(arr)

    genes_path = os.path.join(BASE_DIR, "genes.json")
    old_clones = []
    if os.path.exists(genes_path):
        try:
            with open(genes_path, "r", encoding="utf-8") as f:
                old_data = json.load(f)
            if time.time() - float(old_data.get("ts", 0)) < 600:
                old_clones = list(old_data.get("clones", []))
        except Exception:
            pass

    clones = list(old_clones)
    added = []
    if res:
        for item in res:
            raw = str(item[1]).upper().replace(" ", "")
            for m in re.findall(r"[GYHWX]{6}", raw):
                if m not in clones:
                    clones.append(m)
                if m not in added:
                    added.append(m)

    if not added and not clones:
        msg = "🧬 Гены не найдены. Кликните по клону в ящике (чтобы открылись кружки генов) и нажмите Alt+2."
        with open(os.path.join(BASE_DIR, "overlay_msg.json"), "w", encoding="utf-8") as f:
            json.dump({"ts": time.time(), "text": msg}, f, ensure_ascii=False)
        return {"ok": False, "err": msg}

    best_child = max(clones, key=score_genotype)
    best_parents = [best_child]
    best_sc = score_genotype(best_child)

    for k in range(2, min(5, len(clones) + 1)):
        for comb in combinations(clones, k):
            child = cross_genes(comb)
            sc = score_genotype(child)
            if sc > best_sc:
                best_sc = sc
                best_child = child
                best_parents = list(comb)

    genes_data = {"clones": clones, "best_child": best_child, "parents": best_parents, "ts": time.time()}
    with open(genes_path, "w", encoding="utf-8") as f:
        json.dump(genes_data, f, ensure_ascii=False, indent=2)

    if len(best_parents) > 1:
        summary = f"🧬 База ({len(clones)} шт.): Лучший кросс ➔ {best_child} ({best_sc}/18) | Скрестить: {' + '.join(best_parents)}"
    else:
        summary = f"🧬 Добавлен: {', '.join(added)} | Всего в базе: {len(clones)} шт. (кликайте след. клон + Alt+2, сброс: Alt+3)"

    with open(os.path.join(BASE_DIR, "overlay_msg.json"), "w", encoding="utf-8") as f:
        json.dump({"ts": time.time(), "text": summary}, f, ensure_ascii=False)

    return {"ok": True, "summary": summary, "data": genes_data}
def show_events_now():
    import asyncio
    from rust_logic import make_sock, get_grid
    from app import EVENT_NAMES_RU, format_event_grid

    async def fetch():
        s = make_sock()
        await asyncio.wait_for(s.connect(), timeout=5.0)
        inf = await s.get_info()
        msz = int(getattr(inf, "size", None) or 4200)
        mks = await s.get_markers()
        await s.disconnect()
        evs = []
        for mk in (mks if isinstance(mks, list) else []):
            tp = getattr(mk.type, "name", str(mk.type))
            if "Player" not in tp and "Vending" not in tp:
                nm = EVENT_NAMES_RU.get(tp, tp)
                evs.append(f"{nm} ➔ {format_event_grid(getattr(mk,'x',0), getattr(mk,'y',0), msz)}")
        return "🛰️ Ивенты на карте: " + (" | ".join(evs) if evs else "сейчас активных нет")

    try:
        msg = asyncio.run(fetch())
    except Exception as e:
        msg = f"⚠️ Ошибка ивентов: {e}"

    with open(os.path.join(BASE_DIR, "overlay_msg.json"), "w", encoding="utf-8") as f:
        json.dump({"ts": time.time(), "text": msg}, f, ensure_ascii=False)
import cv2
import threading

def pixels_to_rust_grid(px, py, box_w, box_h):
    # В Rust на экране 16:9 карта занимает центральный квадрат высотой ~82% экрана
    # Сетка A0..Z26 (приблизительно 28x28 квадратов для карты 4250)
    cols = 28
    rows = 28
    col_idx = max(0, min(cols - 1, int((px / max(1, box_w)) * cols)))
    row_idx = max(0, min(rows - 1, int((py / max(1, box_h)) * rows)))
    if col_idx < 26:
        col_str = chr(ord("A") + col_idx)
    else:
        col_str = "A" + chr(ord("A") + (col_idx - 26))
    return f"{col_str}{row_idx}"

def detect_map_events_opencv():
    img = ImageGrab.grab()
    w, h = img.size
    # Квадрат карты в центре экрана при нажатой клавише G (16:9)
    side = int(h * 0.82)
    x1 = (w - side) // 2
    y1 = (h - side) // 2
    map_crop = img.crop((x1, y1, x1 + side, y1 + side))
    map_crop.save(os.path.join(BASE_DIR, "last_map_scan.png"))

    bgr = cv2.cvtColor(np.array(map_crop), cv2.COLOR_RGB2BGR)
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)

    # Маска ярко-красных и красно-оранжевых иконок событий на карте Rust (Карго, Вертолёт, Чинук, Аирдроп)
    mask1 = cv2.inRange(hsv, np.array([0, 165, 150]), np.array([10, 255, 255]))
    mask2 = cv2.inRange(hsv, np.array([170, 165, 150]), np.array([180, 255, 255]))
    mask = cv2.bitwise_or(mask1, mask2)

    # Убираем одиночный шум и ищем контуры иконок
    kernel = np.ones((3, 3), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    found_grids = []
    for cnt in contours:
        area = cv2.contourArea(cnt)
        # Иконка события на карте Rust обычно имеет площадь от 25 до 900 пикселей
        if 25 <= area <= 950:
            x, y, cw, ch = cv2.boundingRect(cnt)
            cx = x + cw // 2
            cy = y + ch // 2
            sq = pixels_to_rust_grid(cx, cy, side, side)
            if sq not in found_grids:
                found_grids.append(sq)

    return found_grids

def show_events_now():
    import asyncio
    from rust_logic import make_sock
    from app import EVENT_NAMES_RU, format_event_grid

    evs = []
    try:
        async def fetch():
            s = make_sock()
            await asyncio.wait_for(s.connect(), timeout=4.0)
            inf = await s.get_info()
            msz = int(getattr(inf, "size", None) or 4200)
            mks = await s.get_markers()
            await s.disconnect()
            res = []
            for mk in (mks if isinstance(mks, list) else []):
                tp = getattr(mk.type, "name", str(mk.type))
                if "Player" not in tp and "Vending" not in tp:
                    nm = EVENT_NAMES_RU.get(tp, tp)
                    res.append(f"{nm} ➔ {format_event_grid(getattr(mk,'x',0), getattr(mk,'y',0), msz)}")
            return res
        evs = asyncio.run(fetch())
    except Exception:
        pass

    if evs:
        msg = "🛰️ Ивенты Rust+: " + " | ".join(evs)
    else:
        # Если сервер скрывает маркеры в Rust+ — сканируем красные иконки на открытой карте (G)
        grids = detect_map_events_opencv()
        if grids:
            msg = f"🗺️ Скан карты: обнаружены маркеры событий в квадратах ➔ {', '.join(grids[:5])}"
        else:
            msg = "🛰️ Ивенты не найдены. Если сервер скрывает Rust+, откройте карту (G) и нажмите Alt+4!"

    with open(os.path.join(BASE_DIR, "overlay_msg.json"), "w", encoding="utf-8") as f:
        json.dump({"ts": time.time(), "text": msg}, f, ensure_ascii=False)

CRATE_TIMER_ID = 0
CRATE_LAST_PRESS = 0.0
CRATE_MODE = 0  # 0 = выкл, 15 = 15 мин, 10 = 10 мин

def cycle_crate_timer():
    global CRATE_LAST_PRESS, CRATE_MODE
    now = time.time()
    # Если нажали повторно в течение 6 секунд — переключаем режим (15 -> 10 -> Сброс)
    if now - CRATE_LAST_PRESS <= 6.0:
        if CRATE_MODE == 15:
            CRATE_MODE = 10
            CRATE_LAST_PRESS = now
            start_crate_timer(10)
        elif CRATE_MODE == 10:
            CRATE_MODE = 0
            CRATE_LAST_PRESS = 0
            stop_crate_timer()
        else:
            CRATE_MODE = 15
            CRATE_LAST_PRESS = now
            start_crate_timer(15)
    else:
        CRATE_MODE = 15
        CRATE_LAST_PRESS = now
        start_crate_timer(15)

def stop_crate_timer():
    global CRATE_TIMER_ID
    CRATE_TIMER_ID += 1
    with open(os.path.join(BASE_DIR, "overlay_msg.json"), "w", encoding="utf-8") as f:
        json.dump({"ts": time.time(), "text": "⏹️ Таймер закрытого ящика остановлен."}, f, ensure_ascii=False)

def start_crate_timer(minutes=15):
    global CRATE_TIMER_ID, CRATE_MODE
    CRATE_MODE = minutes
    CRATE_TIMER_ID += 1
    tid = CRATE_TIMER_ID

    def post_hud(text):
        with open(os.path.join(BASE_DIR, "overlay_msg.json"), "w", encoding="utf-8") as f:
            json.dump({"ts": time.time(), "text": text}, f, ensure_ascii=False)

    def runner():
        post_hud(f"⏳ Таймер крейта: {minutes}:00 (нажмите Alt+5 ещё раз для 10:00 или сброса)")
        total_sec = minutes * 60
        checkpoints = {
            180: f"⚠️ [{minutes}м] Осталось 3:00 до открытия закрытого ящика!",
            60: f"🔥 [{minutes}м] Осталась 1:00 до открытия ящика — готовьтесь к луту!",
            0: "🎁 ЗАКРЫТЫЙ ЯЩИК ОТКРЫТ! Забирайте лут!"
        }
        for rem in range(total_sec - 1, -1, -1):
            time.sleep(1)
            if tid != CRATE_TIMER_ID:
                return
            if rem in checkpoints:
                post_hud(checkpoints[rem])

    threading.Thread(target=runner, daemon=True).start()
SEEN_SCREEN_EVENTS = []
SCREEN_WATCH_ACTIVE = True

EVENT_KEYWORDS = {
    "карго": "🚢 КАРГО (Грузовой корабль)",
    "cargo": "🚢 КАРГО (Грузовой корабль)",
    "корабль": "🚢 КАРГО (Грузовой корабль)",
    "аирдроп": "✈️ АИРДРОП / СБРОС ГРУЗА",
    "airdrop": "✈️ АИРДРОП / СБРОС ГРУЗА",
    "груз сброшен": "✈️ АИРДРОП / СБРОС ГРУЗА",
    "глубокое море": "🌊 ГЛУБОКОЕ МОРЕ",
    "deep sea": "🌊 ГЛУБОКОЕ МОРЕ",
    "паром": "⛴️ ПАРОМ / ГЛУБОКОЕ МОРЕ",
    "торговец": "🌊 БРОДЯЧИЙ ТОРГОВЕЦ",
    "вертолет": "🚁 ПАТРУЛЬНЫЙ ВЕРТОЛЁТ",
    "вертолёт": "🚁 ПАТРУЛЬНЫЙ ВЕРТОЛЁТ",
    "patrol": "🚁 ПАТРУЛЬНЫЙ ВЕРТОЛЁТ",
    "чинук": "🪖 ЧИНУК (CH47)",
    "chinook": "🪖 ЧИНУК (CH47)",
    "брэдли": "🚜 ТАНК БРЭДЛИ (Космодром)",
    "bradley": "🚜 ТАНК БРЭДЛИ (Космодром)",
}

def screen_event_watcher_loop():
    global SEEN_SCREEN_EVENTS
    while True:
        time.sleep(3.5)
        if not SCREEN_WATCH_ACTIVE or OCR_ENGINE is None:
            continue
        try:
            # Проверяем, не включен ли тихий режим (!мут)
            mute_path = os.path.join(BASE_DIR, "mute.json")
            if os.path.exists(mute_path):
                with open(mute_path, "r", encoding="utf-8") as f:
                    if json.load(f).get("muted", False):
                        continue

            img = ImageGrab.grab()
            w, h = img.size
            # Вырезаем 2 зоны: левый нижний чат (x: 0..38%, y: 52..88%) и верхний баннер (x: 20..80%, y: 2..18%)
            chat_crop = img.crop((0, int(h * 0.52), int(w * 0.38), int(h * 0.88)))
            top_crop = img.crop((int(w * 0.20), int(h * 0.02), int(w * 0.80), int(h * 0.18)))

            for zone in (chat_crop, top_crop):
                res, _ = OCR_ENGINE(np.array(zone.convert("RGB")))
                if not res:
                    continue
                for item in res:
                    line = str(item[1]).strip()
                    low = line.lower()
                    # Пропускаем наши собственные сообщения от [BOT]
                    if "[bot]" in low or len(low) < 5:
                        continue
                    for kw, title in EVENT_KEYWORDS.items():
                        if kw in low:
                            # Ищем квадрат в сообщении (например, K15, O14, AA12)
                            sq_m = re.search(r"\b([A-ZА-Я]{1,2}\d{1,2})\b", line.upper())
                            sq_txt = f" ➔ квадрат {sq_m.group(1)}" if sq_m else ""
                            sig = f"{kw}_{sq_m.group(1) if sq_m else line[:25]}"
                            if sig not in SEEN_SCREEN_EVENTS:
                                SEEN_SCREEN_EVENTS.append(sig)
                                if len(SEEN_SCREEN_EVENTS) > 30:
                                    SEEN_SCREEN_EVENTS.pop(0)
                                alert = f"{title}{sq_txt} ({line[:55]})"
                                with open(os.path.join(BASE_DIR, "overlay_msg.json"), "w", encoding="utf-8") as f:
                                    json.dump({"ts": time.time(), "text": alert}, f, ensure_ascii=False)
                            break
        except Exception:
            pass
