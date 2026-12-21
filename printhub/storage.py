import json
import os
import tempfile
import uuid
from datetime import datetime

from printhub.config import JOB_ID_RE, MAX_HISTORY, get_data_dir
from printhub.printers import normalize_and_validate_uri
from printhub.security import clean_text

BUILTIN_PROFILES = [
    {
        "id": "a4_labels_4up",
        "name": "A4 · 4er Etikettenbogen (S/W)",
        "builtin": True,
        "printer_type": "standard",
        "layout": "2x2",
        "margin_mm": 4.0,
        "scale": 98,
        "orientation": "portrait",
        "bw": True,
        "contrast": True,
        "autocrop": True,
    },
    {
        "id": "thermal_100x150",
        "name": "Thermodrucker · 100×150 mm (4×6\")",
        "builtin": True,
        "printer_type": "thermal",
        "layout": "100x150",
        "margin_mm": 1.0,
        "scale": 100,
        "orientation": "portrait",
        "bw": True,
        "contrast": True,
        "autocrop": True,
    },
    {
        "id": "a4_doc_duplex",
        "name": "A4 Dokument · S/W Duplex",
        "builtin": True,
        "printer_type": "standard",
        "layout": "1x1_a4",
        "margin_mm": 4.0,
        "scale": 100,
        "orientation": "portrait",
        "bw": True,
        "contrast": False,
        "autocrop": False,
        "duplex": True,
    },
]


def _paths():
    data_dir = get_data_dir()
    hist_dir = os.path.join(data_dir, "history")
    return (
        data_dir,
        os.path.join(data_dir, "state.json"),
        os.path.join(data_dir, "printers.json"),
        hist_dir,
        os.path.join(data_dir, "history.json"),
        os.path.join(data_dir, "profiles.json"),
    )


def _atomic_write_json(path: str, payload) -> None:
    parent = os.path.dirname(path)
    os.makedirs(parent, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix=".tmp_", suffix=".json", dir=parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, path)
    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass


def load_printers():
    data_dir, _, printers_file, _, _, _ = _paths()
    os.makedirs(data_dir, exist_ok=True)
    if os.path.exists(printers_file):
        try:
            with open(printers_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data.get("printers"), list) and data["printers"]:
                    for p in data["printers"]:
                        p.setdefault("type", "standard")
                    return data
        except Exception:
            pass
    printers = []
    default_uri = os.environ.get("PRINTER_URI", "").strip()
    default_name = os.environ.get("PRINTER_NAME", "Network Printer").strip()
    valid_uri = normalize_and_validate_uri(default_uri)
    if valid_uri:
        printers.append({
            "id": "default",
            "name": clean_text(default_name, 40) or "Default Printer",
            "uri": valid_uri,
            "type": "standard",
        })
    data = {"active_id": printers[0]["id"] if printers else None, "printers": printers}
    save_printers(data)
    return data


def save_printers(data):
    _, _, printers_file, _, _, _ = _paths()
    _atomic_write_json(printers_file, data)


def get_active_printer():
    data = load_printers()
    pid = data.get("active_id")
    for p in data.get("printers", []):
        if p["id"] == pid:
            return p
    if data.get("printers"):
        return data["printers"][0]
    return None


def get_printer_by_id(pid: str):
    data = load_printers()
    for p in data.get("printers", []):
        if p["id"] == pid:
            return p
    return None


def load_profiles():
    _, _, _, _, _, profiles_file = _paths()
    custom = []
    if os.path.exists(profiles_file):
        try:
            with open(profiles_file, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                if isinstance(loaded, list):
                    custom = loaded
        except Exception:
            pass
    return BUILTIN_PROFILES + custom


def save_custom_profile(profile: dict):
    _, _, _, _, _, profiles_file = _paths()
    custom = []
    if os.path.exists(profiles_file):
        try:
            with open(profiles_file, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                if isinstance(loaded, list):
                    custom = loaded
        except Exception:
            pass
    custom = [p for p in custom if p.get("id") != profile["id"]]
    custom.append(profile)
    _atomic_write_json(profiles_file, custom)
    return load_profiles()


def delete_custom_profile(prof_id: str):
    _, _, _, _, _, profiles_file = _paths()
    custom = []
    if os.path.exists(profiles_file):
        try:
            with open(profiles_file, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                if isinstance(loaded, list):
                    custom = [p for p in loaded if p.get("id") != prof_id]
        except Exception:
            pass
    _atomic_write_json(profiles_file, custom)
    return load_profiles()


def load_state():
    data_dir, state_file, _, _, _, _ = _paths()
    os.makedirs(data_dir, exist_ok=True)
    if os.path.exists(state_file):
        try:
            with open(state_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data.get("used_slots"), list):
                    return {"sheets": {"default:2x2": [int(x) for x in data["used_slots"] if int(x) in (1, 2, 3, 4)]}}
                if isinstance(data.get("sheets"), dict):
                    return data
        except Exception:
            pass
    return {"sheets": {}}


def save_state(state):
    _, state_file, _, _, _, _ = _paths()
    _atomic_write_json(state_file, state)


def sheet_key(printer_id: str, layout: str) -> str:
    return f"{printer_id or 'default'}:{layout}"


def load_history():
    _, _, _, _, hist_file, _ = _paths()
    if os.path.exists(hist_file):
        try:
            with open(hist_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return []


def save_history_list(hist: list):
    _, _, _, _, hist_file, _ = _paths()
    _atomic_write_json(hist_file, hist)


def get_history_pdf_path(job_id: str) -> str:
    if not JOB_ID_RE.fullmatch(job_id):
        raise ValueError("Invalid ID")
    _, _, _, hist_dir, _, _ = _paths()
    os.makedirs(hist_dir, exist_ok=True)
    return os.path.join(hist_dir, f"{job_id}.pdf")


def save_history_entry(
    title: str,
    mode: str,
    details: str,
    pdf_bytes: bytes,
    bw: bool,
    duplex: bool = False,
    printer_id: str = "default",
    media: str = "A4",
    status: str = "completed",
    cups_job_id: str = "",
    error: str = "",
    printer_name: str = "",
):
    _, _, _, hist_dir, hist_file, _ = _paths()
    os.makedirs(hist_dir, exist_ok=True)
    hist = load_history()
    job_id = uuid.uuid4().hex[:10]
    pdf_path = os.path.join(hist_dir, f"{job_id}.pdf")
    with open(pdf_path, "wb") as f:
        f.write(pdf_bytes)
    entry = {
        "id": job_id,
        "title": clean_text(title, 60),
        "mode": clean_text(mode, 24),
        "details": clean_text(details, 40),
        "bw": bw,
        "duplex": duplex,
        "printer_id": printer_id,
        "printer_name": clean_text(printer_name, 40),
        "media": media,
        "status": status,
        "cups_job_id": clean_text(cups_job_id, 40),
        "error": clean_text(error, 120),
        "time": datetime.now().strftime("%d.%m. %H:%M"),
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }
    hist.insert(0, entry)
    for old in hist[MAX_HISTORY:]:
        oid = str(old.get("id", ""))
        if JOB_ID_RE.fullmatch(oid):
            old_p = os.path.join(hist_dir, f"{oid}.pdf")
            if os.path.exists(old_p):
                try:
                    os.remove(old_p)
                except OSError:
                    pass
    hist = hist[:MAX_HISTORY]
    _atomic_write_json(hist_file, hist)
    return entry
