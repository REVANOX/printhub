import re
import subprocess
from urllib.parse import urlparse

from printhub.config import HOST_RE, PRINTER_ID_RE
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
    if parsed.scheme not in ("ipp", "ipps"):
        return ""
    if not parsed.hostname or not HOST_RE.fullmatch(parsed.hostname):
        return ""
    if parsed.port is not None and not (1 <= parsed.port <= 65535):
        return ""
    return raw


def register_cups_printer(printer_id: str, uri: str):
    if not PRINTER_ID_RE.fullmatch(printer_id) or not normalize_and_validate_uri(uri):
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
        return {"ok": False, "online": False, "state": "none", "label": "No printer", "inks": [], "paper": "unknown"}
    ok = False
    state = "offline"
    label = printer["name"]
    inks = []
    paper = "ok"
    try:
        res = subprocess.run(["ipptool", "-tv", printer["uri"], "get-printer-attributes.test"], capture_output=True, text=True, timeout=4)
        txt = res.stdout
        if "printer-state (enum) = idle" in txt:
            ok, state = True, "idle"
        elif "printer-state (enum) = processing" in txt:
            ok, state = True, "printing"
        elif "printer-state (enum) = stopped" in txt:
            ok, state, label = False, "stopped", "Stopped"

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
    return {
        "id": printer.get("id"),
        "name": printer.get("name"),
        "type": printer.get("type", "standard"),
        "ok": ok,
        "online": ok,
        "state": state,
        "label": label,
        "inks": inks,
        "paper": paper,
    }
