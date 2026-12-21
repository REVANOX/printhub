import json
import os
import re
import ssl
import subprocess
import urllib.request
from urllib.parse import urlparse

from printhub.config import HOST_RE, PRINTER_ID_RE, get_data_dir
from printhub.security import clean_text


def cups_queue_name(printer_id: str) -> str:
    safe = re.sub(r"[^a-zA-Z0-9_]", "_", printer_id)
    return f"ph_{safe[:24]}"


def normalize_and_validate_uri(raw: str) -> str:
    raw = clean_text(raw, 200)
    if not raw or any(ch.isspace() for ch in raw):
        return ""
    if "://" not in raw:
        if not HOST_RE.fullmatch(raw):
            return ""
        return f"ipp://{raw}:631/ipp/print"
    parsed = urlparse(raw)
    if parsed.scheme not in ("ipp", "ipps", "fichero"):
        return ""
    if not parsed.hostname or not HOST_RE.fullmatch(parsed.hostname):
        return ""
    if parsed.port is not None and not (1 <= parsed.port <= 65535):
        return ""
    return raw


def resolve_printer_image(name: str = "", model: str = "", ptype: str = "standard") -> str:
    hay = f"{name} {model}".lower()
    if any(k in hay for k in ("brother", "ql-", "ql8", "hl-", "dcp-", "mfc-", "td-")):
        return "/static/img/brother-ql820nwb.png"
    if any(k in hay for k in ("zebra", "zd2", "zd4", "zp", "gk", "gx")) or ptype == "thermal":
        return "/static/img/zebra-zd220.png"
    if any(k in hay for k in ("epson", "ecotank", "et-", "xp-", "wf-", "l3", "l8")):
        return "/static/img/epson-ecotank.png"
    return "/static/img/printer-ready.png"


def get_cached_printer_icon_path(printer_id: str) -> str:
    if not printer_id or not PRINTER_ID_RE.fullmatch(printer_id):
        return ""
    return os.path.join(get_data_dir(), "printer_icons", f"{printer_id}.png")


def _cache_ipp_icon(printer_id: str, printer_uri: str, raw_icons: str) -> str:
    cache_path = get_cached_printer_icon_path(printer_id)
    if not cache_path:
        return ""
    if os.path.isfile(cache_path) and os.path.getsize(cache_path) > 32:
        return f"/printers/{printer_id}/icon"
    if not raw_icons:
        return ""
    printer_host = (urlparse(printer_uri).hostname or "").lower()
    urls = [u.strip() for u in raw_icons.split(",") if u.strip()]
    for u in reversed(urls):
        pu = urlparse(u)
        if pu.scheme not in ("http", "https") or not pu.hostname or pu.hostname.lower() != printer_host:
            continue
        try:
            ctx = ssl._create_unverified_context() if pu.scheme == "https" else None
            req = urllib.request.Request(u, headers={"User-Agent": "PrintHub/1.0"})
            with urllib.request.urlopen(req, timeout=2, context=ctx) as resp:
                data = resp.read(512 * 1024 + 1)
                if len(data) <= 512 * 1024 and data.startswith(b"\x89PNG\r\n\x1a\n"):
                    os.makedirs(os.path.dirname(cache_path), exist_ok=True)
                    with open(cache_path, "wb") as f:
                        f.write(data)
                    return f"/printers/{printer_id}/icon"
        except Exception:
            continue
    return ""


def register_cups_printer(printer_id: str, uri: str):
    if not PRINTER_ID_RE.fullmatch(printer_id) or not normalize_and_validate_uri(uri):
        return
    if uri.startswith("fichero://"):
        return
    q = cups_queue_name(printer_id)
    try:
        subprocess.run(["lpadmin", "-p", q, "-E", "-v", uri, "-m", "everywhere"], capture_output=True, timeout=10)
    except Exception:
        pass


def unregister_cups_printer(printer_id: str):
    if not PRINTER_ID_RE.fullmatch(printer_id):
        return
    try:
        subprocess.run(["lpadmin", "-x", cups_queue_name(printer_id)], capture_output=True, timeout=5)
    except Exception:
        pass


def discover_printers():
    found = []
    try:
        res = subprocess.run(["ippfind", "-T", "3", "--literal-name"], capture_output=True, text=True, timeout=6)
        for line in res.stdout.splitlines():
            u = normalize_and_validate_uri(line.strip())
            if u:
                host = urlparse(u).hostname or "printer"
                found.append({"name": host, "uri": u})
    except Exception:
        pass
    return found


def query_printer_status(printer: dict):
    if not printer:
        return {
            "ok": False, "online": False, "state": "none", "label": "No printer",
            "inks": [], "paper": "unknown", "model": "", "image": "/static/img/printer-ready.png",
        }
    pid = printer.get("id", "")
    uri = printer.get("uri", "")
    if uri.startswith("fichero://"):
        parsed = urlparse(uri)
        port = parsed.port or 8096
        base = f"http://{parsed.hostname}:{port}"
        try:
            with urllib.request.urlopen(f"{base}/status", timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            online = bool(data.get("online"))
            bat = data.get("battery")
            inks_ble = []
            if isinstance(bat, int) and 0 <= bat <= 100:
                color = "#22c55e" if bat >= 40 else ("#f59e0b" if bat >= 20 else "#ef4444")
                inks_ble.append({"name": "Akku", "color": color, "level": bat})
            return {
                "id": pid,
                "name": printer.get("name"),
                "model": clean_text(data.get("model") or "FICHERO_6181", 60),
                "type": "thermal",
                "image": resolve_printer_image(printer.get("name", ""), "FICHERO_6181", "thermal"),
                "ok": online,
                "online": online,
                "state": "idle" if online else "offline",
                "label": printer.get("name"),
                "inks": inks_ble,
                "paper": data.get("paper", "ok"),
            }
        except Exception:
            return {
                "id": pid,
                "name": printer.get("name"),
                "model": "FICHERO_6181",
                "type": "thermal",
                "image": resolve_printer_image(printer.get("name", ""), "FICHERO_6181", "thermal"),
                "ok": False,
                "online": False,
                "state": "offline",
                "label": printer.get("name"),
                "inks": [],
                "paper": "unknown",
            }
    ok = False
    state = "offline"
    label = printer["name"]
    model = ""
    inks = []
    paper = "ok"
    raw_icons = ""
    try:
        res = subprocess.run(["ipptool", "-tv", uri, "get-printer-attributes.test"], capture_output=True, text=True, timeout=4)
        txt = res.stdout
        if "printer-state (enum) = idle" in txt:
            ok, state = True, "idle"
        elif "printer-state (enum) = processing" in txt:
            ok, state = True, "printing"
        elif "printer-state (enum) = stopped" in txt:
            ok, state, label = False, "stopped", "Stopped"

        m_model = re.search(r"printer-make-and-model.*?=\s*(.+)", txt)
        if m_model:
            model = clean_text(m_model.group(1), 60)

        m_icons = re.search(r"printer-icons.*?=\s*(.+)", txt)
        if m_icons:
            raw_icons = m_icons.group(1).strip()

        reasons_m = re.search(r"printer-state-reasons.*?=\s*(.+)", txt)
        if reasons_m:
            reasons = reasons_m.group(1).lower()
            if "media-empty" in reasons:
                paper = "empty"
            elif "media-low" in reasons:
                paper = "low"

        m_names = re.search(r"marker-names.*?=\s*(.+)", txt)
        m_colors = re.search(r"marker-colors.*?=\s*(.+)", txt)
        m_levels = re.search(r"marker-levels.*?=\s*(.+)", txt)
        if m_names and m_colors and m_levels:
            names = [x.strip() for x in m_names.group(1).split(",")]
            colors = [x.strip() for x in m_colors.group(1).split(",")]
            levels = [int(x.strip()) for x in m_levels.group(1).split(",")]
            for n, c, l in zip(names, colors, levels):
                inks.append({"name": n[:8], "color": "#cbd5e1" if c == "#000000" else c, "level": max(0, min(100, l))})
    except Exception:
        pass

    ptype = printer.get("type", "standard")
    ipp_icon_url = _cache_ipp_icon(pid, uri, raw_icons)
    img_url = ipp_icon_url or resolve_printer_image(printer.get("name", ""), model, ptype)
    return {
        "id": pid,
        "name": printer.get("name"),
        "model": model,
        "type": ptype,
        "image": img_url,
        "ok": ok,
        "online": ok,
        "state": state,
        "label": label,
        "inks": inks,
        "paper": paper,
    }
