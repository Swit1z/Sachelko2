import os, re, glob, json, socket, struct, time, winreg

_A2S_CACHE = {"ts": 0, "key": "", "data": None}

def get_steam_history_by_lastplayed():
    # ?????? ??????? ??????????? Steam (serverbrowser_hist.vdf) ? ????????? ?????? ?? ??????? ?????????? ????? LastPlayed
    bases = [
        os.path.expandvars(r"%ProgramFiles(x86)%\Steam\userdata"),
        os.path.expandvars(r"%ProgramFiles%\Steam\userdata"),
        r"D:\Steam\userdata",
        r"D:\SteamLibrary\userdata",
        r"E:\Steam\userdata",
    ]
    try:
        k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam")
        sp, _ = winreg.QueryValueEx(k, "SteamPath")
        if sp:
            bases.insert(0, os.path.join(sp.replace("/", "\\"), "userdata"))
    except Exception:
        pass

    entries = []
    seen_vdf = set()
    for base in bases:
        if not os.path.isdir(base):
            continue
        for vdf in glob.glob(os.path.join(base, "*", "7", "remote", "serverbrowser_hist.vdf")):
            ap = os.path.abspath(vdf)
            if ap in seen_vdf:
                continue
            seen_vdf.add(ap)
            try:
                txt = open(ap, encoding="utf-8", errors="ignore").read()
                for blk in re.findall(r'"\d+"\s*\{([^}]+)\}', txt):
                    m_addr = re.search(r'"address"\s+"(\d+\.\d+\.\d+\.\d+):(\d+)"', blk)
                    m_time = re.search(r'"LastPlayed"\s+"(\d+)"', blk)
                    if m_addr:
                        ts = int(m_time.group(1)) if m_time else 0
                        entries.append((ts, m_addr.group(1), int(m_addr.group(2))))
            except Exception:
                pass

    entries.sort(key=lambda x: x[0], reverse=True)
    res = []
    seen = set()
    for ts, ip, port in entries:
        k = f"{ip}:{port}"
        if k not in seen:
            seen.add(k)
            res.append({"ip": ip, "port": port, "last_played": ts})
    return res[:10]

def detect_live_rust_udp():
    return get_steam_history_by_lastplayed()

def query_a2s_info(ip, port, timeout=1.5):
    key = f"{ip}:{port}"
    now = time.time()
    if _A2S_CACHE["key"] == key and (now - _A2S_CACHE["ts"]) < 8 and _A2S_CACHE["data"]:
        return _A2S_CACHE["data"]

    payload = b"\xff\xff\xff\xffTSource Engine Query\x00"
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(timeout)
    try:
        sock.sendto(payload, (ip, int(port)))
        data, _ = sock.recvfrom(4096)
        if len(data) >= 9 and data[4] == 0x41:
            challenge = data[5:9]
            sock.sendto(payload + challenge, (ip, int(port)))
            data, _ = sock.recvfrom(4096)

        if len(data) < 10 or data[4] != 0x49:
            return None

        idx = 6
        def read_str(buf, pos):
            end = buf.find(b"\x00", pos)
            if end == -1:
                return "", len(buf)
            return buf[pos:end].decode("utf-8", errors="ignore"), end + 1

        name, idx = read_str(data, idx)
        map_name, idx = read_str(data, idx)
        folder, idx = read_str(data, idx)
        game, idx = read_str(data, idx)
        if idx + 7 > len(data):
            return None

        tail_txt = data[idx:].decode("utf-8", errors="ignore")
        players = int(data[idx+2])
        max_players = int(data[idx+3])

        m_cp = re.search(r"\bcp(\d+)\b", tail_txt)
        m_mp = re.search(r"\bmp(\d+)\b", tail_txt)
        if m_cp: players = int(m_cp.group(1))
        if m_mp: max_players = int(m_mp.group(1))

        size = 4250
        m_sz = re.search(r"size=(\d+)", tail_txt)
        if m_sz:
            size = int(m_sz.group(1))

        if folder.lower() != "rust" and "rust" not in game.lower():
            return None

        m_born = re.search(r"\bborn(\d+)\b", tail_txt)
        wipe_age = ""
        if m_born:
            diff_sec = max(0, int(time.time()) - int(m_born.group(1)))
            days = diff_sec // 86400
            hrs = (diff_sec % 86400) // 3600
            wipe_age = f"{days}? {hrs}?" if days > 0 else f"{hrs}?"

        res = {
            "ip": ip,
            "port": int(port),
            "name": name or key,
            "map": map_name or "Procedural Map",
            "players": players,
            "max": max_players,
            "size": size,
            "wipe_age": wipe_age,
            "app_id": 252490
        }
        _A2S_CACHE.update({"ts": now, "key": key, "data": res})
        return res
    except Exception:
        return None
    finally:
        sock.close()
