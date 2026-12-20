import io
import os
import re
import json
import uuid
import subprocess
import tempfile
import base64
from urllib.parse import urlparse
from datetime import datetime
from flask import Flask, request, jsonify, send_file, render_template_string, Response
import fitz  # PyMuPDF
from PIL import Image, ImageChops, ImageDraw, ImageOps

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 60 * 1024 * 1024

A4_W, A4_H = 2480, 3508  # 210x297mm @ 300 DPI
A6_W, A6_H = 1240, 1754  # 105x148.5mm @ 300 DPI
MARGIN = 47              # ~4mm safe printer margin

DATA_DIR = os.environ.get("DATA_DIR", "/data")
STATE_FILE = os.path.join(DATA_DIR, "state.json")
PRINTERS_FILE = os.path.join(DATA_DIR, "printers.json")
HIST_DIR = os.path.join(DATA_DIR, "history")
HIST_FILE = os.path.join(DATA_DIR, "history.json")
DEFAULT_PRINTER_URI = os.environ.get("PRINTER_URI", "").strip()
DEFAULT_PRINTER_NAME = os.environ.get("PRINTER_NAME", "Network Printer").strip()
MAX_HISTORY = 10

LAYOUTS = {
    "2x2": {"cols": 2, "rows": 2, "w": A4_W, "h": A4_H, "pt_w": 595.28, "pt_h": 841.89, "media": "A4"},
    "1x2": {"cols": 1, "rows": 2, "w": A4_W, "h": A4_H, "pt_w": 595.28, "pt_h": 841.89, "media": "A4"},
    "2x4": {"cols": 2, "rows": 4, "w": A4_W, "h": A4_H, "pt_w": 595.28, "pt_h": 841.89, "media": "A4"},
    "1x1_a6": {"cols": 1, "rows": 1, "w": A6_W, "h": A6_H, "pt_w": 297.64, "pt_h": 420.94, "media": "A6"},
}

JOB_ID_RE = re.compile(r"^[a-f0-9]{10}$")
PRINTER_ID_RE = re.compile(r"^[a-zA-Z0-9_-]{1,24}$")
HOST_RE = re.compile(r"^[a-zA-Z0-9._-]+$")
PAGE_RANGE_RE = re.compile(r"^\d+(-\d+)?(,\d+(-\d+)?)*$")

os.makedirs(HIST_DIR, exist_ok=True)


@app.after_request
def add_security_headers(resp):
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "SAMEORIGIN"
    resp.headers["Referrer-Policy"] = "no-referrer"
    return resp


def clean_text(val: str, max_len: int = 50) -> str:
    return re.sub(r"[\x00-\x1f\x7f]", "", str(val or "")).strip()[:max_len]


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
    return raw


def register_cups_printer(printer_id: str, uri: str):
    if not PRINTER_ID_RE.fullmatch(printer_id) or not normalize_and_validate_uri(uri):
        return
    q = cups_queue_name(printer_id)
    try:
        subprocess.run(["lpadmin", "-p", q, "-E", "-v", uri, "-m", "everywhere"], capture_output=True, timeout=10)
    except Exception:
        pass


def load_printers():
    os.makedirs(DATA_DIR, exist_ok=True)
    if os.path.exists(PRINTERS_FILE):
        try:
            with open(PRINTERS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data.get("printers"), list) and data["printers"]:
                    return data
        except Exception:
            pass
    printers = []
    valid_uri = normalize_and_validate_uri(DEFAULT_PRINTER_URI)
    if valid_uri:
        printers.append({"id": "default", "name": clean_text(DEFAULT_PRINTER_NAME, 40) or "Default Printer", "uri": valid_uri})
    data = {"active_id": printers[0]["id"] if printers else None, "printers": printers}
    save_printers(data)
    return data


def save_printers(data):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(PRINTERS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def get_active_printer():
    data = load_printers()
    pid = data.get("active_id")
    for p in data.get("printers", []):
        if p["id"] == pid:
            return p
    if data.get("printers"):
        return data["printers"][0]
    return None


def load_state():
    os.makedirs(DATA_DIR, exist_ok=True)
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data.get("used_slots"), list):
                    return {"sheets": {"default:2x2": [int(x) for x in data["used_slots"] if int(x) in (1, 2, 3, 4)]}}
                if isinstance(data.get("sheets"), dict):
                    return data
        except Exception:
            pass
    return {"sheets": {}}


def save_state(state):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f)


def sheet_key(printer_id: str, layout: str) -> str:
    return f"{printer_id or 'default'}:{layout}"


def load_history():
    if os.path.exists(HIST_FILE):
        try:
            with open(HIST_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return []


def save_history_entry(title: str, mode: str, details: str, pdf_bytes: bytes, bw: bool, duplex: bool = False, printer_id: str = "default", media: str = "A4"):
    hist = load_history()
    job_id = uuid.uuid4().hex[:10]
    pdf_path = os.path.join(HIST_DIR, f"{job_id}.pdf")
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
        "media": media,
        "time": datetime.now().strftime("%d.%m. %H:%M"),
    }
    hist.insert(0, entry)
    for old in hist[MAX_HISTORY:]:
        oid = str(old.get("id", ""))
        if JOB_ID_RE.fullmatch(oid):
            old_p = os.path.join(HIST_DIR, f"{oid}.pdf")
            if os.path.exists(old_p):
                try:
                    os.remove(old_p)
                except Exception:
                    pass
    hist = hist[:MAX_HISTORY]
    with open(HIST_FILE, "w", encoding="utf-8") as f:
        json.dump(hist, f, ensure_ascii=False)
    return hist


HTML = """<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black">
<meta name="theme-color" content="#0b0f17">
<link rel="manifest" href="/manifest.webmanifest">
<link rel="apple-touch-icon" href="/icon-192.png">
<link rel="icon" type="image/png" href="/icon-192.png">
<title>PrintHub</title>
<style>
  :root {
    --bg: #0b0f17;
    --card: rgba(255, 255, 255, 0.045);
    --card-border: rgba(255, 255, 255, 0.09);
    --accent: #38bdf8;
    --accent-btn: linear-gradient(135deg, #0284c7, #2563eb);
    --text: #f1f5f9;
    --muted: #94a3b8;
  }
  * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
  html, body { max-width: 100%; overflow-x: hidden; }
  body {
    margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, sans-serif;
    background: radial-gradient(circle at top right, #132038 0%, var(--bg) 55%);
    background-attachment: fixed;
    color: var(--text);
    padding: calc(14px + env(safe-area-inset-top, 0px)) calc(12px + env(safe-area-inset-right, 0px)) calc(44px + env(safe-area-inset-bottom, 0px)) calc(12px + env(safe-area-inset-left, 0px));
    min-height: 100vh;
  }
  .wrap { max-width: 560px; margin: 0 auto; }

  .header {
    background: var(--card); border: 1px solid var(--card-border);
    border-radius: 18px; padding: 14px 16px; margin-bottom: 12px;
    backdrop-filter: blur(14px);
  }
  .header-top { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
  .brand { display: flex; align-items: center; gap: 10px; min-width: 0; }
  .brand-icon {
    width: 36px; height: 36px; border-radius: 10px; flex-shrink: 0;
    background: linear-gradient(135deg, #0ea5e9, #3b82f6);
    display: flex; align-items: center; justify-content: center; font-size: 18px;
    box-shadow: 0 4px 12px rgba(14,165,233,0.3);
  }
  .brand h1 { font-size: 17px; margin: 0; font-weight: 700; letter-spacing: -0.2px; }
  .brand small { display: block; font-size: 11px; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .header-right { display: flex; align-items: center; gap: 6px; flex-shrink: 0; }
  .status-pill {
    font-size: 12px; font-weight: 600; padding: 5px 10px; border-radius: 999px;
    background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.1);
    white-space: nowrap; cursor: pointer;
  }
  .lang-btn {
    font-size: 11px; font-weight: 700; padding: 5px 8px; border-radius: 999px;
    background: rgba(56,189,248,0.14); border: 1px solid rgba(56,189,248,0.3);
    color: #e0f2fe; cursor: pointer;
  }
  .ink-row {
    display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin-top: 12px;
    padding-top: 10px; border-top: 1px solid rgba(255,255,255,0.07);
  }
  .ink-item { display: flex; flex-direction: column; gap: 4px; }
  .ink-label { display: flex; justify-content: space-between; font-size: 11px; color: var(--muted); }
  .ink-bar-bg { height: 5px; background: rgba(255,255,255,0.08); border-radius: 99px; overflow: hidden; }
  .ink-bar-fill { height: 100%; border-radius: 99px; transition: width .4s ease; }

  .tabs {
    display: grid; grid-template-columns: repeat(4, 1fr); gap: 4px;
    background: rgba(255,255,255,0.04); border: 1px solid var(--card-border);
    border-radius: 14px; padding: 4px; margin-bottom: 12px;
  }
  .tab {
    padding: 9px 4px; border: none; border-radius: 10px; background: transparent;
    color: var(--muted); font-size: 12px; font-weight: 600; cursor: pointer;
    transition: all .15s ease; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }
  .tab.active {
    background: rgba(56,189,248,0.18); color: #fff;
    box-shadow: 0 2px 8px rgba(0,0,0,0.2);
  }
  .pane { display: none; }
  .pane.active { display: block; }

  .card {
    background: var(--card); border: 1px solid var(--card-border);
    border-radius: 18px; padding: 15px; margin-bottom: 12px;
  }
  .sec-head {
    display: flex; justify-content: space-between; align-items: center; gap: 8px;
    margin-bottom: 10px; font-size: 13px; font-weight: 600; color: var(--muted);
  }
  .mini-btn {
    background: rgba(255,255,255,0.09); color: var(--text); border: 1px solid rgba(255,255,255,0.1);
    border-radius: 8px; padding: 5px 10px; font-size: 12px; font-weight: 600; cursor: pointer;
    white-space: nowrap;
  }
  .mini-btn:active { transform: scale(0.97); }
  .mini-btn.danger { background: rgba(239,68,68,0.15); border-color: rgba(239,68,68,0.35); color: #fecaca; }

  .sheet-grid { display: grid; gap: 8px; }
  .sheet-slot {
    padding: 12px 6px; border-radius: 12px; font-size: 12.5px; font-weight: 600;
    cursor: pointer; text-align: center; border: 1.5px solid rgba(34,197,94,0.35);
    background: rgba(34,197,94,0.10); color: #dcfce7; transition: all .15s;
  }
  .sheet-slot.used {
    background: rgba(239,68,68,0.12); border-color: rgba(239,68,68,0.4);
    color: #fca5a5; text-decoration: line-through;
  }
  .full-banner {
    margin-top: 9px; padding: 8px 10px; border-radius: 10px; font-size: 12px;
    background: rgba(245,158,11,0.14); border: 1px solid rgba(245,158,11,0.4);
    color: #fde68a; display: none; text-align: center;
  }

  .file-btn {
    display: block; width: 100%; padding: 16px 12px; text-align: center;
    background: rgba(56,189,248,0.07); border: 1.5px dashed rgba(56,189,248,0.55);
    border-radius: 14px; color: #e0f2fe; font-weight: 600; font-size: 14px; cursor: pointer;
    transition: background .15s, border-color .15s;
  }
  .file-btn.dragover { background: rgba(56,189,248,0.2); border-color: #38bdf8; }
  .file-btn small { display: block; font-size: 11px; color: var(--muted); font-weight: 400; margin-top: 4px; }
  input[type=file] { display: none; }

  .item-list { display: flex; flex-direction: column; gap: 8px; margin-top: 10px; }
  .item-row {
    background: rgba(255,255,255,0.04); border: 1px solid rgba(255,255,255,0.09);
    border-radius: 12px; padding: 10px; display: flex; flex-direction: column; gap: 8px;
  }
  .item-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; font-size: 13px; font-weight: 600; }
  .item-head-btns { display: flex; gap: 5px; flex-shrink: 0; }
  .item-ctrl { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 6px; }
  select, input[type=number], input[type=text] {
    width: 100%; min-width: 0; background: #161e2e; color: var(--text); border: 1px solid rgba(255,255,255,0.14);
    border-radius: 9px; padding: 8px 6px; font-size: 12.5px;
  }
  .form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-top: 12px; }
  .field label { display: block; font-size: 12px; color: var(--muted); margin-bottom: 4px; }
  .opts { display: flex; flex-direction: column; gap: 9px; margin-top: 12px; font-size: 14px; }
  .opts label { display: flex; align-items: center; gap: 9px; cursor: pointer; }
  .opts input[type=checkbox] { width: 17px; height: 17px; accent-color: #38bdf8; }
  .scale-row { display: flex; align-items: center; gap: 10px; font-size: 13px; color: var(--muted); }
  .scale-row input[type=range] { flex: 1; accent-color: #38bdf8; }

  .actions { display: grid; grid-template-columns: 1fr; gap: 8px; }
  .btn {
    padding: 15px; border: none; border-radius: 14px; font-size: 15px; font-weight: 700;
    cursor: pointer; width: 100%; transition: opacity .15s, transform .1s;
  }
  .btn:active { transform: scale(0.99); }
  .btn-print { background: var(--accent-btn); color: #fff; box-shadow: 0 6px 18px rgba(37,99,235,0.3); }
  .btn-print:disabled { opacity: 0.4; cursor: not-allowed; box-shadow: none; }
  .btn-dl { background: rgba(255,255,255,0.08); color: var(--text); font-size: 14px; padding: 12px; border: 1px solid var(--card-border); }

  .preview-box { text-align: center; }
  .preview-box img {
    max-width: 100%; max-height: 46vh; border-radius: 10px;
    border: 1px solid rgba(255,255,255,0.18); background: #fff;
  }

  .list-card {
    display: flex; justify-content: space-between; align-items: center; gap: 10px;
    background: rgba(255,255,255,0.04); border: 1px solid rgba(255,255,255,0.08);
    border-radius: 12px; padding: 11px 12px; margin-bottom: 8px;
  }
  .list-meta { min-width: 0; flex: 1; }
  .list-title { font-size: 13px; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .list-sub { font-size: 11px; color: var(--muted); margin-top: 2px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .list-btns { display: flex; gap: 6px; flex-shrink: 0; }

  .toast {
    position: fixed; left: 50%; bottom: 18px; transform: translateX(-50%);
    max-width: 92vw; padding: 11px 16px; border-radius: 12px; font-size: 13px; font-weight: 600;
    display: none; z-index: 99; box-shadow: 0 10px 25px rgba(0,0,0,0.45);
  }
  .toast.ok { display: block; background: #14532d; border: 1px solid #22c55e; color: #dcfce7; }
  .toast.err { display: block; background: #7f1d1d; border: 1px solid #ef4444; color: #fee2e2; }
</style>
</head>
<body>
<div class="wrap">
  <div class="header">
    <div class="header-top">
      <div class="brand">
        <div class="brand-icon">🖨️</div>
        <div>
          <h1>PrintHub</h1>
          <small id="activePrinterName">—</small>
        </div>
      </div>
      <div class="header-right">
        <button type="button" class="lang-btn" id="langBtn">DE</button>
        <div class="status-pill" id="printerPill">⏳ ...</div>
      </div>
    </div>
    <div class="ink-row" id="inkRow" style="display:none"></div>
  </div>

  <div class="tabs">
    <button class="tab active" data-tab="labels" data-i18n="tab_labels">🏷️ Etiketten</button>
    <button class="tab" data-tab="doc" data-i18n="tab_doc">📄 A4-Dok</button>
    <button class="tab" data-tab="hist" data-i18n="tab_hist">🕒 Verlauf</button>
    <button class="tab" data-tab="printers" data-i18n="tab_printers">⚙️ Drucker</button>
  </div>

  <!-- TAB 1: LABELS -->
  <div class="pane active" id="pane-labels">
    <div class="card">
      <div class="sec-head">
        <span data-i18n="layout_label">Etiketten-Raster</span>
        <select id="layoutSel" style="width:auto;padding:5px 8px;font-size:12px;">
          <option value="2x2" data-i18n="lay_2x2">A4 · 4er-Bogen (2×2 A6)</option>
          <option value="1x2" data-i18n="lay_1x2">A4 · 2er-Bogen (1×2 A5)</option>
          <option value="2x4" data-i18n="lay_2x4">A4 · 8er-Bogen (2×4 A7)</option>
          <option value="1x1_a6" data-i18n="lay_a6">A6 · Direkt (105×148 mm)</option>
        </select>
      </div>
      <div class="sec-head" style="margin-top:4px;">
        <span data-i18n="sheet_status">Aktueller Bogen (antippen = frei/belegt)</span>
        <button type="button" class="mini-btn" id="resetSheetBtn" data-i18n="new_sheet">🔄 Neuer Bogen</button>
      </div>
      <div class="sheet-grid" id="sheetGrid"></div>
      <div class="full-banner" id="fullBanner" data-i18n="full_banner">⚠️ Alle Felder belegt – neues Blatt einlegen und „Neuer Bogen“ tippen.</div>
    </div>

    <div class="card">
      <label class="file-btn" id="dropZone" for="fileInput">
        <span data-i18n="pick_labels">📄 Etiketten (PDF / Bild) wählen oder hierher ziehen</span>
        <small data-i18n="pick_labels_sub">Mehrfachauswahl möglich · Handy & PC synchron</small>
      </label>
      <input id="fileInput" type="file" accept=".pdf,image/*" multiple>

      <div class="item-list" id="itemList"></div>
      <div style="margin-top:8px;display:none" id="clearRow">
        <button type="button" class="mini-btn" id="clearItemsBtn" data-i18n="clear_list">🗑️ Liste leeren</button>
      </div>

      <div class="form-grid" style="margin-top:12px;">
        <div class="field" style="grid-column: span 2;">
          <label data-i18n="color_mode">Farbmodus</label>
          <select id="labelColorMode">
            <option value="bw" data-i18n="mode_bw">Schwarzweiß</option>
            <option value="color" data-i18n="mode_color">Farbe</option>
          </select>
        </div>
      </div>

      <div class="opts">
        <label><input type="checkbox" id="contrast" checked> <span data-i18n="opt_contrast">Barcode-Kontrast schärfen</span></label>
        <label><input type="checkbox" id="autocrop" checked> <span data-i18n="opt_crop">Weißen Rand automatisch abschneiden</span></label>
        <div class="scale-row">
          <span data-i18n="opt_size">Größe:</span>
          <input type="range" id="scale" min="80" max="100" value="98">
          <span id="scaleVal" style="min-width:38px;text-align:right">98%</span>
        </div>
      </div>
    </div>

    <div class="card preview-box" id="prevCard" style="display:none">
      <div class="sec-head"><span data-i18n="preview">Vorschau</span><span id="prevDim">210 × 297 mm</span></div>
      <img id="prevImg" alt="Preview">
    </div>

    <div class="actions">
      <button class="btn btn-print" id="printBtn" disabled data-i18n="btn_print_labels">🖨️ Etiketten drucken</button>
      <button class="btn btn-dl" id="dlBtn" disabled data-i18n="btn_dl_pdf">⬇️ Fertiges PDF herunterladen</button>
    </div>
  </div>

  <!-- TAB 2: A4 DOCUMENT -->
  <div class="pane" id="pane-doc">
    <div class="card">
      <label class="file-btn" for="docInput">
        <span data-i18n="pick_doc">📄 PDF oder Bild für Vollseite A4 wählen</span>
        <small id="docFname" data-i18n="pick_doc_sub">Rechnungen, Verträge, Dokumente …</small>
      </label>
      <input id="docInput" type="file" accept=".pdf,image/*">

      <div class="form-grid">
        <div class="field">
          <label data-i18n="color_mode">Farbmodus</label>
          <select id="docColorMode">
            <option value="color" data-i18n="mode_color">Farbe</option>
            <option value="bw" data-i18n="mode_bw">Schwarzweiß</option>
          </select>
        </div>
        <div class="field">
          <label data-i18n="doc_copies">Kopien</label>
          <input type="number" id="docCopies" min="1" max="20" value="1">
        </div>
        <div class="field">
          <label data-i18n="doc_duplex">Beidseitig (Duplex)</label>
          <select id="docDuplex">
            <option value="0" data-i18n="one_sided">Einseitig</option>
            <option value="1" data-i18n="two_sided">Beidseitig (Lange Kante)</option>
          </select>
        </div>
        <div class="field">
          <label data-i18n="doc_pages">Seitenbereich (z. B. 1-2, 4)</label>
          <input type="text" id="docPages" placeholder="Alle / All">
        </div>
      </div>
    </div>

    <div class="card preview-box" id="docPrevCard" style="display:none">
      <div class="sec-head"><span data-i18n="preview_p1">Vorschau (Seite 1)</span><span id="docPageCount"></span></div>
      <img id="docPrevImg" alt="Document preview">
    </div>

    <div class="actions">
      <button class="btn btn-print" id="docPrintBtn" disabled data-i18n="btn_print_doc">🖨️ A4-Dokument drucken</button>
    </div>
  </div>

  <!-- TAB 3: HISTORY -->
  <div class="pane" id="pane-hist">
    <div class="card">
      <div class="sec-head">
        <span data-i18n="hist_title">Letzte Drucke (max. 10)</span>
        <button type="button" class="mini-btn" id="refreshHistBtn" data-i18n="refresh">↻ Aktualisieren</button>
      </div>
      <div id="histList"></div>
    </div>
  </div>

  <!-- TAB 4: PRINTERS -->
  <div class="pane" id="pane-printers">
    <div class="card">
      <div class="sec-head">
        <span data-i18n="saved_printers">Gespeicherte IPP-Drucker</span>
        <button type="button" class="mini-btn" id="discoverBtn" data-i18n="discover">🔍 Im LAN suchen</button>
      </div>
      <div id="printerList"></div>
      <div id="discoverList" style="margin-top:8px;"></div>
    </div>

    <div class="card">
      <div class="sec-head"><span data-i18n="add_printer">Neuen Drucker hinzufügen</span></div>
      <div class="form-grid" style="margin-top:0;">
        <div class="field" style="grid-column: span 2;">
          <label data-i18n="printer_name">Name (z. B. Büro Laser / Office)</label>
          <input type="text" id="newPrinterName" placeholder="Office Printer">
        </div>
        <div class="field" style="grid-column: span 2;">
          <label data-i18n="printer_uri">IP-Adresse oder IPP-URL</label>
          <input type="text" id="newPrinterUri" placeholder="192.168.1.50 oder ipp://.../ipp/print">
        </div>
      </div>
      <div style="margin-top:12px;">
        <button type="button" class="btn btn-print" id="addPrinterBtn" data-i18n="btn_add_printer">➕ Drucker speichern</button>
      </div>
    </div>
  </div>
</div>

<div class="toast" id="toast"></div>

<script>
const I18N = {
  de: {
    tab_labels: "🏷️ Etiketten", tab_doc: "📄 A4-Dok", tab_hist: "🕒 Verlauf", tab_printers: "⚙️ Drucker",
    layout_label: "Etiketten-Raster",
    lay_2x2: "A4 · 4er-Bogen (2×2 A6)", lay_1x2: "A4 · 2er-Bogen (1×2 A5)",
    lay_2x4: "A4 · 8er-Bogen (2×4 A7)", lay_a6: "A6 · Direkt (105×148 mm)",
    sheet_status: "Aktueller Bogen (antippen = frei/belegt)", new_sheet: "🔄 Neuer Bogen",
    full_banner: "⚠️ Alle Felder belegt – neues Blatt einlegen und „Neuer Bogen“ tippen.",
    pick_labels: "📄 Etiketten (PDF / Bild) wählen oder hierher ziehen",
    pick_labels_sub: "Mehrfachauswahl möglich · Handy & PC synchron",
    clear_list: "🗑️ Liste leeren",
    color_mode: "Farbmodus", mode_bw: "Schwarzweiß", mode_color: "Farbe",
    opt_contrast: "Barcode-Kontrast schärfen",
    opt_crop: "Weißen Rand automatisch abschneiden", opt_size: "Größe:",
    preview: "Vorschau", btn_print_labels: "🖨️ Etiketten drucken", btn_dl_pdf: "⬇️ Fertiges PDF herunterladen",
    pick_doc: "📄 PDF oder Bild für Vollseite A4 wählen", pick_doc_sub: "Rechnungen, Verträge, Dokumente …",
    doc_duplex: "Beidseitig (Duplex)", one_sided: "Einseitig", two_sided: "Beidseitig (Lange Kante)",
    doc_copies: "Kopien", doc_pages: "Seitenbereich (z. B. 1-2, 4)",
    preview_p1: "Vorschau (Seite 1)",
    btn_print_doc: "🖨️ A4-Dokument drucken", hist_title: "Letzte Drucke (max. 10)", refresh: "↻ Aktualisieren",
    saved_printers: "Gespeicherte IPP-Drucker", discover: "🔍 Im LAN suchen", add_printer: "Neuen Drucker hinzufügen",
    printer_name: "Name (z. B. Büro-Drucker)", printer_uri: "IP-Adresse oder IPP-URL",
    btn_add_printer: "➕ Drucker speichern",
    slot_word: "Feld", page_word: "Seite", rot_auto: "Drehen: Auto", used_word: "belegt",
    no_hist: "Noch keine Drucke vorhanden.", reprint: "🖨️ Nochmal", active_lbl: "Aktiv", use_btn: "Auswählen",
    ready: "Bereit", printing: "Druckt...", check: "Prüfe...", unknown: "Status unbekannt",
    sending: "⏳ Sende an Drucker...", sent_ok: "✅ Gesendet!",
    new_sheet_toast: "🔄 Neuer Bogen aktiv – alle Felder frei",
    no_printer: "Kein Drucker konfiguriert – bitte unter ⚙️ Drucker hinzufügen.",
    searching: "⏳ Suche IPP-Drucker im Netzwerk..."
  },
  en: {
    tab_labels: "🏷️ Labels", tab_doc: "📄 A4 Doc", tab_hist: "🕒 History", tab_printers: "⚙️ Printers",
    layout_label: "Label Grid",
    lay_2x2: "A4 · 4-up (2×2 A6)", lay_1x2: "A4 · 2-up (1×2 A5)",
    lay_2x4: "A4 · 8-up (2×4 A7)", lay_a6: "A6 · Direct (105×148 mm)",
    sheet_status: "Current Sheet (tap = free/used)", new_sheet: "🔄 New Sheet",
    full_banner: "⚠️ All slots used – insert a fresh sheet and tap 'New Sheet'.",
    pick_labels: "📄 Select or drop labels (PDF / Image)",
    pick_labels_sub: "Multi-select supported · Synced across phone & PC",
    clear_list: "🗑️ Clear list",
    color_mode: "Color Mode", mode_bw: "Black & White", mode_color: "Color",
    opt_contrast: "Sharpen barcode contrast",
    opt_crop: "Auto-crop white margins", opt_size: "Scale:",
    preview: "Preview", btn_print_labels: "🖨️ Print Labels", btn_dl_pdf: "⬇️ Download Ready PDF",
    pick_doc: "📄 Select PDF or image for full-page A4", pick_doc_sub: "Invoices, contracts, documents …",
    doc_duplex: "Duplex (2-sided)", one_sided: "1-sided", two_sided: "2-sided (Long edge)",
    doc_copies: "Copies", doc_pages: "Page range (e.g. 1-2, 4)",
    preview_p1: "Preview (Page 1)",
    btn_print_doc: "🖨️ Print A4 Document", hist_title: "Recent Prints (max 10)", refresh: "↻ Refresh",
    saved_printers: "Saved IPP Printers", discover: "🔍 Scan LAN", add_printer: "Add New Printer",
    printer_name: "Name (e.g. Office Printer)", printer_uri: "IP Address or IPP URL",
    btn_add_printer: "➕ Save Printer",
    slot_word: "Slot", page_word: "Page", rot_auto: "Rotate: Auto", used_word: "used",
    no_hist: "No print jobs yet.", reprint: "🖨️ Reprint", active_lbl: "Active", use_btn: "Use",
    ready: "Ready", printing: "Printing...", check: "Checking...", unknown: "Unknown",
    sending: "⏳ Sending to printer...", sent_ok: "✅ Sent to printer!",
    new_sheet_toast: "🔄 Fresh sheet ready – all slots free",
    no_printer: "No printer configured – add one under ⚙️ Printers.",
    searching: "⏳ Scanning LAN for IPP printers..."
  }
};

let lang = localStorage.getItem("ph_lang") || ((navigator.language || "de").toLowerCase().startsWith("de") ? "de" : "en");
const LAYOUT_META = {
  "2x2": { cols: 2, count: 4, dim: "210 × 297 mm", names: { de: ["1 · Oben Links","2 · Oben Rechts","3 · Unten Links","4 · Unten Rechts"], en: ["1 · Top Left","2 · Top Right","3 · Bottom Left","4 · Bottom Right"] } },
  "1x2": { cols: 1, count: 2, dim: "210 × 297 mm", names: { de: ["1 · Oben","2 · Unten"], en: ["1 · Top","2 · Bottom"] } },
  "2x4": { cols: 2, count: 8, dim: "210 × 297 mm", names: { de: ["1","2","3","4","5","6","7","8"], en: ["1","2","3","4","5","6","7","8"] } },
  "1x1_a6": { cols: 1, count: 1, dim: "105 × 148 mm", names: { de: ["1 · Vollbild A6"], en: ["1 · Full A6"] } },
};

let currentLayout = localStorage.getItem("ph_layout") || "2x2";
if (!LAYOUT_META[currentLayout]) currentLayout = "2x2";
let usedSlots = [];
let items = [];
let docFile = null;
let prevTimer = null;
let printersData = { active_id: null, printers: [] };

function t(k) { return (I18N[lang] && I18N[lang][k]) || k; }

function applyLang() {
  document.getElementById("langBtn").textContent = lang.toUpperCase();
  document.querySelectorAll("[data-i18n]").forEach(el => {
    const key = el.getAttribute("data-i18n");
    if (I18N[lang][key]) el.textContent = I18N[lang][key];
  });
  renderSheet();
  renderItems();
  renderPrinters();
}

document.getElementById("langBtn").addEventListener("click", () => {
  lang = lang === "de" ? "en" : "de";
  localStorage.setItem("ph_lang", lang);
  applyLang();
  loadPrinterStatus();
});

function toast(msg, ok = true) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.className = "toast " + (ok ? "ok" : "err");
  clearTimeout(el._t);
  el._t = setTimeout(() => { el.style.display = "none"; el.className = "toast"; }, 4500);
}

document.querySelectorAll(".tab").forEach(tab => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach(x => x.classList.remove("active"));
    document.querySelectorAll(".pane").forEach(x => x.classList.remove("active"));
    tab.classList.add("active");
    document.getElementById("pane-" + tab.dataset.tab).classList.add("active");
    if (tab.dataset.tab === "hist") loadHistory();
    if (tab.dataset.tab === "printers") loadPrinters();
  });
});

async function loadPrinters() {
  const r = await fetch("/printers");
  printersData = await r.json();
  const act = (printersData.printers || []).find(p => p.id === printersData.active_id);
  document.getElementById("activePrinterName").textContent = act ? act.name : t("no_printer");
  renderPrinters();
}

function renderPrinters() {
  const box = document.getElementById("printerList");
  if (!box) return;
  const list = printersData.printers || [];
  if (!list.length) {
    box.innerHTML = "";
    const msg = document.createElement("div");
    msg.style.fontSize = "13px"; msg.style.color = "var(--muted)"; msg.textContent = t("no_printer");
    box.appendChild(msg);
    return;
  }
  box.innerHTML = "";
  list.forEach(p => {
    const isAct = p.id === printersData.active_id;
    const row = document.createElement("div"); row.className = "list-card";
    const meta = document.createElement("div"); meta.className = "list-meta";
    const ti = document.createElement("div"); ti.className = "list-title"; ti.textContent = p.name + (isAct ? ` (${t("active_lbl")})` : "");
    const su = document.createElement("div"); su.className = "list-sub"; su.textContent = p.uri;
    meta.appendChild(ti); meta.appendChild(su);
    const btns = document.createElement("div"); btns.className = "list-btns";
    if (!isAct) {
      const ub = document.createElement("button"); ub.className = "mini-btn"; ub.textContent = t("use_btn");
      ub.onclick = async () => {
        await fetch("/printers/active", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({id: p.id}) });
        await loadPrinters(); await loadState(); await loadPrinterStatus();
      };
      btns.appendChild(ub);
    }
    const db = document.createElement("button"); db.className = "mini-btn danger"; db.textContent = "✕";
    db.onclick = async () => {
      await fetch("/printers/" + encodeURIComponent(p.id), { method: "DELETE" });
      await loadPrinters(); await loadState(); await loadPrinterStatus();
    };
    btns.appendChild(db);
    row.appendChild(meta); row.appendChild(btns);
    box.appendChild(row);
  });
}

document.getElementById("addPrinterBtn").addEventListener("click", async () => {
  const name = document.getElementById("newPrinterName").value.trim();
  const uri = document.getElementById("newPrinterUri").value.trim();
  if (!uri) return;
  const r = await fetch("/printers", {
    method: "POST", headers: {"Content-Type":"application/json"},
    body: JSON.stringify({name: name || uri, uri})
  });
  const d = await r.json();
  if (d.ok) {
    document.getElementById("newPrinterName").value = "";
    document.getElementById("newPrinterUri").value = "";
    await loadPrinters(); await loadState(); await loadPrinterStatus();
    toast("✅ " + (d.printer ? d.printer.name : "OK"));
  } else { toast("❌ " + (d.error || "Error"), false); }
});

document.getElementById("discoverBtn").addEventListener("click", async () => {
  const box = document.getElementById("discoverList");
  box.innerHTML = "";
  const msg = document.createElement("div");
  msg.style.fontSize = "12px"; msg.style.color = "var(--muted)"; msg.textContent = t("searching");
  box.appendChild(msg);
  try {
    const r = await fetch("/printers/discover");
    const d = await r.json();
    const found = d.printers || [];
    box.innerHTML = "";
    if (!found.length) {
      const nf = document.createElement("div");
      nf.style.fontSize = "12px"; nf.style.color = "var(--muted)"; nf.textContent = "0 found (mDNS/LAN)";
      box.appendChild(nf);
      return;
    }
    found.forEach(fp => {
      const row = document.createElement("div"); row.className = "list-card";
      const meta = document.createElement("div"); meta.className = "list-meta";
      const ti = document.createElement("div"); ti.className = "list-title"; ti.textContent = fp.name;
      const su = document.createElement("div"); su.className = "list-sub"; su.textContent = fp.uri;
      meta.appendChild(ti); meta.appendChild(su);
      const ab = document.createElement("button"); ab.className = "mini-btn"; ab.textContent = "➕";
      ab.onclick = () => {
        document.getElementById("newPrinterName").value = fp.name;
        document.getElementById("newPrinterUri").value = fp.uri;
      };
      row.appendChild(meta); row.appendChild(ab);
      box.appendChild(row);
    });
  } catch { box.innerHTML = ""; }
});

async function loadPrinterStatus() {
  const pill = document.getElementById("printerPill");
  const row = document.getElementById("inkRow");
  try {
    const r = await fetch("/printer_status");
    const d = await r.json();
    const lbl = d.state === "idle" ? t("ready") : (d.state === "printing" ? t("printing") : (d.label || t("unknown")));
    pill.textContent = (d.ok ? "🟢 " : "🔴 ") + lbl;
    if (d.inks && d.inks.length) {
      row.innerHTML = "";
      d.inks.forEach(ink => {
        const div = document.createElement("div"); div.className = "ink-item";
        const l = document.createElement("div"); l.className = "ink-label";
        const s1 = document.createElement("span"); s1.textContent = ink.name;
        const s2 = document.createElement("span"); s2.textContent = ink.level + "%";
        l.appendChild(s1); l.appendChild(s2);
        const bg = document.createElement("div"); bg.className = "ink-bar-bg";
        const fill = document.createElement("div"); fill.className = "ink-bar-fill";
        fill.style.width = ink.level + "%"; fill.style.background = ink.color;
        bg.appendChild(fill);
        div.appendChild(l); div.appendChild(bg);
        row.appendChild(div);
      });
      row.style.display = "grid";
    } else { row.style.display = "none"; }
  } catch { pill.textContent = "🟡 " + t("unknown"); }
}
document.getElementById("printerPill").addEventListener("click", loadPrinterStatus);

const layoutSel = document.getElementById("layoutSel");
layoutSel.value = currentLayout;
layoutSel.addEventListener("change", async () => {
  currentLayout = layoutSel.value;
  localStorage.setItem("ph_layout", currentLayout);
  document.getElementById("prevDim").textContent = LAYOUT_META[currentLayout].dim;
  await loadState();
  items.forEach((it) => { it.slot = Math.min(it.slot, LAYOUT_META[currentLayout].count); });
  renderItems();
  schedulePreview();
});

async function loadState() {
  const r = await fetch("/state?layout=" + encodeURIComponent(currentLayout));
  const d = await r.json();
  usedSlots = d.used_slots || [];
  renderSheet();
}

function renderSheet() {
  const lm = LAYOUT_META[currentLayout];
  const grid = document.getElementById("sheetGrid");
  grid.style.gridTemplateColumns = `repeat(${lm.cols}, 1fr)`;
  grid.innerHTML = "";
  const names = lm.names[lang] || lm.names.de;
  for (let s = 1; s <= lm.count; s++) {
    const b = document.createElement("button");
    b.type = "button";
    const u = usedSlots.includes(s);
    b.className = "sheet-slot" + (u ? " used" : "");
    b.textContent = names[s - 1] + (u ? ` (${t("used_word")})` : "");
    b.onclick = async () => {
      const r = await fetch("/state/toggle", {
        method: "POST", headers: {"Content-Type":"application/json"},
        body: JSON.stringify({slot: s, layout: currentLayout})
      });
      usedSlots = (await r.json()).used_slots || [];
      renderSheet();
    };
    grid.appendChild(b);
  }
  document.getElementById("fullBanner").style.display = usedSlots.length >= lm.count ? "block" : "none";
}

function nextFreeSlot(exclude = []) {
  const cnt = LAYOUT_META[currentLayout].count;
  for (let s = 1; s <= cnt; s++) if (!usedSlots.includes(s) && !exclude.includes(s)) return s;
  for (let s = 1; s <= cnt; s++) if (!exclude.includes(s)) return s;
  return 1;
}

document.getElementById("resetSheetBtn").addEventListener("click", async () => {
  const r = await fetch("/state/reset", {
    method: "POST", headers: {"Content-Type":"application/json"},
    body: JSON.stringify({layout: currentLayout})
  });
  usedSlots = (await r.json()).used_slots || [];
  renderSheet();
  toast(t("new_sheet_toast"));
});

async function addFiles(fileList) {
  const maxItems = LAYOUT_META[currentLayout].count;
  const files = Array.from(fileList || []);
  for (const f of files) {
    if (items.length >= maxItems) break;
    let pages = 1;
    if (f.name.toLowerCase().endsWith(".pdf")) {
      const fd = new FormData(); fd.append("file", f);
      try { const r = await fetch("/pdf_info", {method: "POST", body: fd}); const d = await r.json(); if (d.ok) pages = d.pages || 1; } catch {}
    }
    items.push({ file: f, name: f.name, pages, page: 1, slot: nextFreeSlot(items.map(i => i.slot)), rot: "auto" });
  }
  renderItems();
  schedulePreview();
}

document.getElementById("fileInput").addEventListener("change", async (e) => {
  await addFiles(e.target.files);
  e.target.value = "";
});

const dz = document.getElementById("dropZone");
dz.addEventListener("dragover", (e) => { e.preventDefault(); dz.classList.add("dragover"); });
dz.addEventListener("dragleave", () => dz.classList.remove("dragover"));
dz.addEventListener("drop", async (e) => { e.preventDefault(); dz.classList.remove("dragover"); await addFiles(e.dataTransfer.files); });

document.getElementById("clearItemsBtn").addEventListener("click", () => {
  items = []; renderItems();
  document.getElementById("prevCard").style.display = "none";
});

function splitPages(idx) {
  const base = items[idx];
  const cnt = LAYOUT_META[currentLayout].count;
  if (!base || base.pages <= 1) return;
  const maxAdd = Math.min(base.pages, cnt - items.length + 1);
  const newEntries = [];
  const usedInBatch = items.filter((_, i) => i !== idx).map(i => i.slot);
  for (let p = 1; p <= maxAdd; p++) {
    const slot = nextFreeSlot(usedInBatch);
    usedInBatch.push(slot);
    newEntries.push({ file: base.file, name: `${base.name} (P.${p})`, pages: base.pages, page: p, slot, rot: base.rot });
  }
  items.splice(idx, 1, ...newEntries);
  renderItems();
  schedulePreview();
}

function renderItems() {
  const list = document.getElementById("itemList");
  list.innerHTML = "";
  document.getElementById("clearRow").style.display = items.length ? "block" : "none";
  document.getElementById("printBtn").disabled = items.length === 0;
  document.getElementById("dlBtn").disabled = items.length === 0;
  const cnt = LAYOUT_META[currentLayout].count;

  items.forEach((it, idx) => {
    const row = document.createElement("div"); row.className = "item-row";
    const head = document.createElement("div"); head.className = "item-head";
    const title = document.createElement("span");
    title.textContent = (idx + 1) + ". " + it.name;
    title.style.overflow = "hidden"; title.style.textOverflow = "ellipsis"; title.style.whiteSpace = "nowrap";

    const btns = document.createElement("div"); btns.className = "item-head-btns";
    if (it.pages > 1 && items.length < cnt) {
      const sp = document.createElement("button");
      sp.type = "button"; sp.className = "mini-btn"; sp.textContent = "📑 " + Math.min(it.pages, cnt) + "×";
      sp.onclick = () => splitPages(idx);
      btns.appendChild(sp);
    }
    const rm = document.createElement("button");
    rm.type = "button"; rm.className = "mini-btn"; rm.textContent = "✕";
    rm.onclick = () => { items.splice(idx, 1); renderItems(); schedulePreview(); };
    btns.appendChild(rm);
    head.appendChild(title); head.appendChild(btns);
    row.appendChild(head);

    const ctrl = document.createElement("div"); ctrl.className = "item-ctrl";
    const sSel = document.createElement("select");
    for (let s = 1; s <= cnt; s++) {
      const o = document.createElement("option"); o.value = s; o.textContent = t("slot_word") + " " + s;
      if (it.slot === s) o.selected = true;
      sSel.appendChild(o);
    }
    sSel.onchange = () => { it.slot = parseInt(sSel.value, 10); schedulePreview(); };
    ctrl.appendChild(sSel);

    const pSel = document.createElement("select");
    for (let p = 1; p <= it.pages; p++) {
      const o = document.createElement("option"); o.value = p; o.textContent = t("page_word") + " " + p + "/" + it.pages;
      if (it.page === p) o.selected = true;
      pSel.appendChild(o);
    }
    pSel.disabled = it.pages <= 1;
    pSel.onchange = () => { it.page = parseInt(pSel.value, 10); schedulePreview(); };
    ctrl.appendChild(pSel);

    const rSel = document.createElement("select");
    [["auto", t("rot_auto")],["0","0°"],["90","90°"],["180","180°"],["270","270°"]].forEach(([v,l]) => {
      const o = document.createElement("option"); o.value = v; o.textContent = l;
      if (it.rot === v) o.selected = true;
      rSel.appendChild(o);
    });
    rSel.onchange = () => { it.rot = rSel.value; schedulePreview(); };
    ctrl.appendChild(rSel);

    row.appendChild(ctrl);
    list.appendChild(row);
  });
}

["labelColorMode","contrast","autocrop"].forEach(id => document.getElementById(id).addEventListener("change", schedulePreview));
document.getElementById("scale").addEventListener("input", e => { document.getElementById("scaleVal").textContent = e.target.value + "%"; });
document.getElementById("scale").addEventListener("change", schedulePreview);

function buildLabelForm() {
  const fd = new FormData();
  const meta = [];
  items.forEach((it, idx) => { fd.append("file_" + idx, it.file); meta.push({ idx, slot: it.slot, page: it.page, rot: it.rot, name: it.name }); });
  fd.append("meta", JSON.stringify(meta));
  fd.append("layout", currentLayout);
  fd.append("bw", document.getElementById("labelColorMode").value === "bw" ? "1" : "0");
  fd.append("contrast", document.getElementById("contrast").checked ? "1" : "0");
  fd.append("autocrop", document.getElementById("autocrop").checked ? "1" : "0");
  fd.append("scale", document.getElementById("scale").value);
  return fd;
}

function schedulePreview() { clearTimeout(prevTimer); prevTimer = setTimeout(updatePreview, 120); }

async function updatePreview() {
  if (!items.length) return;
  try {
    const r = await fetch("/preview", { method: "POST", body: buildLabelForm() });
    const d = await r.json();
    if (d.ok) {
      document.getElementById("prevImg").src = "data:image/png;base64," + d.preview;
      document.getElementById("prevDim").textContent = LAYOUT_META[currentLayout].dim;
      document.getElementById("prevCard").style.display = "block";
    }
  } catch {}
}

document.getElementById("printBtn").addEventListener("click", async () => {
  if (!items.length) return;
  const btn = document.getElementById("printBtn");
  btn.disabled = true; btn.textContent = t("sending");
  try {
    const r = await fetch("/print", { method: "POST", body: buildLabelForm() });
    const d = await r.json();
    if (d.ok) {
      usedSlots = d.used_slots || usedSlots;
      renderSheet();
      toast(t("sent_ok"));
    } else { toast("❌ " + (d.error || "Error"), false); }
  } catch (e) { toast("❌ " + e, false); }
  finally { btn.disabled = items.length === 0; btn.textContent = t("btn_print_labels"); }
});

document.getElementById("dlBtn").addEventListener("click", async () => {
  if (!items.length) return;
  const r = await fetch("/download", { method: "POST", body: buildLabelForm() });
  if (!r.ok) return;
  const blob = await r.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a"); a.href = url; a.download = "printhub_labels.pdf"; a.click();
  URL.revokeObjectURL(url);
});

document.getElementById("docInput").addEventListener("change", async (e) => {
  docFile = e.target.files[0] || null;
  document.getElementById("docFname").textContent = docFile ? docFile.name : t("pick_doc_sub");
  document.getElementById("docPrintBtn").disabled = !docFile;
  if (!docFile) { document.getElementById("docPrevCard").style.display = "none"; return; }
  const fd = new FormData(); fd.append("file", docFile);
  try {
    const r = await fetch("/doc_preview", { method: "POST", body: fd });
    const d = await r.json();
    if (d.ok) {
      document.getElementById("docPrevImg").src = "data:image/png;base64," + d.preview;
      document.getElementById("docPageCount").textContent = d.pages + "×";
      document.getElementById("docPrevCard").style.display = "block";
    }
  } catch {}
});

document.getElementById("docPrintBtn").addEventListener("click", async () => {
  if (!docFile) return;
  const btn = document.getElementById("docPrintBtn");
  btn.disabled = true; btn.textContent = t("sending");
  const fd = new FormData();
  fd.append("file", docFile);
  fd.append("duplex", document.getElementById("docDuplex").value);
  fd.append("copies", document.getElementById("docCopies").value || "1");
  fd.append("pages", document.getElementById("docPages").value.trim());
  fd.append("bw", document.getElementById("docColorMode").value === "bw" ? "1" : "0");
  try {
    const r = await fetch("/doc_print", { method: "POST", body: fd });
    const d = await r.json();
    if (d.ok) toast(t("sent_ok"));
    else toast("❌ " + (d.error || "Error"), false);
  } catch (e) { toast("❌ " + e, false); }
  finally { btn.disabled = !docFile; btn.textContent = t("btn_print_doc"); }
});

async function loadHistory() {
  const box = document.getElementById("histList");
  try {
    const r = await fetch("/history");
    const d = await r.json();
    const list = d.history || [];
    if (!list.length) {
      box.innerHTML = "";
      const nh = document.createElement("div");
      nh.style.fontSize = "13px"; nh.style.color = "var(--muted)"; nh.textContent = t("no_hist");
      box.appendChild(nh);
      return;
    }
    box.innerHTML = "";
    list.forEach(h => {
      const el = document.createElement("div"); el.className = "list-card";
      const meta = document.createElement("div"); meta.className = "list-meta";
      const ti = document.createElement("div"); ti.className = "list-title"; ti.textContent = h.title;
      const su = document.createElement("div"); su.className = "list-sub"; su.textContent = h.time + " · " + h.mode + " · " + h.details;
      meta.appendChild(ti); meta.appendChild(su);
      const btns = document.createElement("div"); btns.className = "list-btns";
      const rb = document.createElement("button"); rb.className = "mini-btn"; rb.textContent = t("reprint");
      rb.onclick = () => reprint(h.id);
      const dl = document.createElement("a"); dl.className = "mini-btn"; dl.style.textDecoration = "none";
      dl.href = "/history/download/" + encodeURIComponent(h.id); dl.textContent = "⬇️";
      btns.appendChild(rb); btns.appendChild(dl);
      el.appendChild(meta); el.appendChild(btns);
      box.appendChild(el);
    });
  } catch {}
}

window.reprint = async function(id) {
  try {
    const r = await fetch("/history/reprint/" + encodeURIComponent(id), { method: "POST" });
    const d = await r.json();
    if (d.ok) toast(t("sent_ok"));
    else toast("❌ " + (d.error || "Error"), false);
  } catch (e) { toast("❌ " + e, false); }
};

document.getElementById("refreshHistBtn").addEventListener("click", loadHistory);

applyLang();
loadPrinters().then(() => { loadPrinterStatus(); loadState(); });
</script>
</body>
</html>"""


def make_icon(size: int) -> bytes:
    img = Image.new("RGBA", (size, size), (14, 165, 233, 255))
    draw = ImageDraw.Draw(img)
    pad = size // 8
    draw.rounded_rectangle([pad, pad, size - pad, size - pad], radius=size // 6, fill=(15, 23, 42, 255))
    w = size
    draw.rounded_rectangle([w * 0.25, w * 0.36, w * 0.75, w * 0.64], radius=w // 20, fill=(56, 189, 248, 255))
    draw.rectangle([w * 0.34, w * 0.22, w * 0.66, w * 0.36], fill=(241, 245, 249, 255))
    draw.rectangle([w * 0.34, w * 0.56, w * 0.66, w * 0.78], fill=(241, 245, 249, 255))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@app.route("/manifest.webmanifest")
def manifest():
    m = {
        "name": "PrintHub",
        "short_name": "PrintHub",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#0b0f17",
        "theme_color": "#0b0f17",
        "icons": [
            {"src": "/icon-192.png", "sizes": "192x192", "type": "image/png"},
            {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png"},
        ],
    }
    return Response(json.dumps(m), mimetype="application/manifest+json")


@app.route("/icon-192.png")
def icon192():
    res = send_file(io.BytesIO(make_icon(192)), mimetype="image/png")
    res.headers["Cache-Control"] = "public, max-age=86400"
    return res


@app.route("/icon-512.png")
def icon512():
    res = send_file(io.BytesIO(make_icon(512)), mimetype="image/png")
    res.headers["Cache-Control"] = "public, max-age=86400"
    return res


@app.route("/health")
def health():
    return jsonify(ok=True)


@app.route("/printers", methods=["GET"])
def api_printers():
    return jsonify(load_printers())


@app.route("/printers", methods=["POST"])
def api_add_printer():
    body = request.json or {}
    uri = normalize_and_validate_uri(body.get("uri", ""))
    name = clean_text(body.get("name") or uri, 40)
    if not uri:
        return jsonify(ok=False, error="Invalid IP or IPP/IPPS URI"), 400
    pid = uuid.uuid4().hex[:8]
    data = load_printers()
    entry = {"id": pid, "name": name, "uri": uri}
    data["printers"].append(entry)
    if not data.get("active_id"):
        data["active_id"] = pid
    save_printers(data)
    register_cups_printer(pid, uri)
    return jsonify(ok=True, printer=entry)


@app.route("/printers/active", methods=["POST"])
def api_set_active():
    pid = str((request.json or {}).get("id", ""))
    data = load_printers()
    if any(p["id"] == pid for p in data.get("printers", [])):
        data["active_id"] = pid
        save_printers(data)
        return jsonify(ok=True)
    return jsonify(ok=False), 404


@app.route("/printers/<pid>", methods=["DELETE"])
def api_delete_printer(pid):
    if not PRINTER_ID_RE.fullmatch(pid):
        return jsonify(ok=False), 400
    data = load_printers()
    data["printers"] = [p for p in data.get("printers", []) if p["id"] != pid]
    if data.get("active_id") == pid:
        data["active_id"] = data["printers"][0]["id"] if data["printers"] else None
    save_printers(data)
    try:
        subprocess.run(["lpadmin", "-x", cups_queue_name(pid)], capture_output=True, timeout=5)
    except Exception:
        pass
    return jsonify(ok=True)


@app.route("/printers/discover", methods=["GET"])
def api_discover_printers():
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
    return jsonify(ok=True, printers=found)


def render_label_image(file_bytes: bytes, filename: str, page_num: int, autocrop: bool, rot: str, bw: bool, contrast: bool, dpi: int = 300) -> Image.Image:
    ext = os.path.splitext(filename.lower())[1]
    if ext == ".pdf":
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        if len(doc) == 0:
            raise ValueError("Empty PDF")
        idx = max(0, min(page_num - 1, len(doc) - 1))
        pix = doc[idx].get_pixmap(dpi=dpi, alpha=False)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    else:
        img = Image.open(io.BytesIO(file_bytes)).convert("RGB")

    if autocrop:
        bg = Image.new("RGB", img.size, (255, 255, 255))
        diff = ImageChops.difference(img, bg).convert("L").point(lambda p: 255 if p > 18 else 0)
        bbox = diff.getbbox()
        if bbox:
            pad = max(6, int(15 * (dpi / 300)))
            img = img.crop((
                max(0, bbox[0] - pad),
                max(0, bbox[1] - pad),
                min(img.width, bbox[2] + pad),
                min(img.height, bbox[3] + pad),
            ))

    if rot == "auto":
        if img.width > img.height:
            img = img.rotate(90, expand=True)
    elif rot in ("90", "180", "270"):
        img = img.rotate(-int(rot), expand=True)

    if bw:
        gray = img.convert("L")
        if contrast:
            gray = ImageOps.autocontrast(gray, cutoff=1)
        img = gray.convert("RGB")
    elif contrast:
        img = ImageOps.autocontrast(img, cutoff=1)
    return img


def compose_batch(preview_only: bool = False):
    try:
        meta = json.loads(request.form.get("meta", "[]"))
        if not isinstance(meta, list) or len(meta) > 8:
            raise ValueError("Invalid metadata")
    except Exception:
        raise ValueError("Invalid metadata")

    layout_key = request.form.get("layout", "2x2")
    if layout_key not in LAYOUTS:
        layout_key = "2x2"
    lay = LAYOUTS[layout_key]

    bw = request.form.get("bw", "1") == "1"
    contrast = request.form.get("contrast", "1") == "1"
    autocrop = request.form.get("autocrop", "1") == "1"
    scale_pct = max(60, min(100, int(request.form.get("scale", 98)))) / 100.0

    dpi = 150 if preview_only else 300
    cw = lay["w"] // 2 if preview_only else lay["w"]
    ch = lay["h"] // 2 if preview_only else lay["h"]
    margin = MARGIN // 2 if preview_only else MARGIN

    canvas = Image.new("RGB", (cw, ch), (255, 255, 255))
    qw, qh = cw // lay["cols"], ch // lay["rows"]
    max_w, max_h = int((qw - 2 * margin) * scale_pct), int((qh - 2 * margin) * scale_pct)

    slots_used, names = [], []
    max_slot = lay["cols"] * lay["rows"]
    for item in meta:
        idx = int(item.get("idx", -1))
        f = request.files.get(f"file_{idx}")
        if not f:
            continue
        slot = max(1, min(max_slot, int(item.get("slot", 1))))
        page_num = int(item.get("page", 1))
        rot = str(item.get("rot", "auto"))
        names.append(clean_text(item.get("name", f.filename or "Label"), 40))
        label = render_label_image(f.read(), f.filename or "label.pdf", page_num, autocrop, rot, bw, contrast, dpi=dpi)

        s = min(max_w / label.width, max_h / label.height)
        new_w, new_h = max(1, int(label.width * s)), max(1, int(label.height * s))
        resized = label.resize((new_w, new_h), Image.Resampling.LANCZOS)

        col = (slot - 1) % lay["cols"]
        row = (slot - 1) // lay["cols"]
        ox = col * qw + (qw - new_w) // 2
        oy = row * qh + (qh - new_h) // 2
        canvas.paste(resized, (ox, oy))
        slots_used.append(slot)

    if preview_only:
        prev = canvas.copy()
        prev.thumbnail((700, 1000))
        draw = ImageDraw.Draw(prev)
        for c in range(1, lay["cols"]):
            x = (prev.width * c) // lay["cols"]
            draw.line([(x, 0), (x, prev.height)], fill=(180, 195, 210), width=2)
        for r in range(1, lay["rows"]):
            y = (prev.height * r) // lay["rows"]
            draw.line([(0, y), (prev.width, y)], fill=(180, 195, 210), width=2)
        pbuf = io.BytesIO()
        prev.save(pbuf, format="PNG")
        return None, base64.b64encode(pbuf.getvalue()).decode("ascii"), slots_used, bw, names, layout_key, lay["media"]

    img_buf = io.BytesIO()
    canvas.save(img_buf, format="PNG")
    pdf = fitz.open()
    p = pdf.new_page(width=lay["pt_w"], height=lay["pt_h"])
    p.insert_image(fitz.Rect(0, 0, lay["pt_w"], lay["pt_h"]), stream=img_buf.getvalue())
    return pdf.tobytes(), None, slots_used, bw, names, layout_key, lay["media"]


@app.route("/")
def index():
    return render_template_string(HTML)


@app.route("/state", methods=["GET"])
def get_state():
    layout = request.args.get("layout", "2x2")
    if layout not in LAYOUTS:
        layout = "2x2"
    p = get_active_printer()
    key = sheet_key(p["id"] if p else "default", layout)
    st = load_state()
    return jsonify(used_slots=st.get("sheets", {}).get(key, []))


@app.route("/state/toggle", methods=["POST"])
def toggle_state():
    body = request.json or {}
    slot = int(body.get("slot", 0))
    layout = body.get("layout", "2x2")
    if layout not in LAYOUTS:
        layout = "2x2"
    max_s = LAYOUTS[layout]["cols"] * LAYOUTS[layout]["rows"]
    p = get_active_printer()
    key = sheet_key(p["id"] if p else "default", layout)
    st = load_state()
    cur = st.setdefault("sheets", {}).get(key, [])
    if 1 <= slot <= max_s:
        if slot in cur:
            cur.remove(slot)
        else:
            cur.append(slot)
        st["sheets"][key] = sorted(set(cur))
        save_state(st)
    return jsonify(used_slots=st["sheets"].get(key, []))


@app.route("/state/reset", methods=["POST"])
def reset_state():
    body = request.json or {}
    layout = body.get("layout", "2x2")
    if layout not in LAYOUTS:
        layout = "2x2"
    p = get_active_printer()
    key = sheet_key(p["id"] if p else "default", layout)
    st = load_state()
    st.setdefault("sheets", {})[key] = []
    save_state(st)
    return jsonify(used_slots=[])


@app.route("/printer_status", methods=["GET"])
def printer_status():
    p = get_active_printer()
    if not p:
        return jsonify(ok=False, state="none", label="No printer", inks=[])
    ok = False
    state = "unknown"
    label = p["name"]
    inks = []
    try:
        res = subprocess.run(["ipptool", "-tv", p["uri"], "get-printer-attributes.test"], capture_output=True, text=True, timeout=4)
        txt = res.stdout
        if "printer-state (enum) = idle" in txt:
            ok, state = True, "idle"
        elif "printer-state (enum) = processing" in txt:
            ok, state = True, "printing"
        elif "printer-state (enum) = stopped" in txt:
            ok, state, label = False, "stopped", "Stopped"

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
    return jsonify(ok=ok, state=state, label=label, inks=inks)


@app.route("/pdf_info", methods=["POST"])
def pdf_info():
    f = request.files.get("file")
    if not f:
        return jsonify(ok=False, pages=1)
    try:
        doc = fitz.open(stream=f.read(), filetype="pdf")
        return jsonify(ok=True, pages=len(doc))
    except Exception:
        return jsonify(ok=False, pages=1)


@app.route("/preview", methods=["POST"])
def preview():
    try:
        _, prev_b64, _, _, _, _, _ = compose_batch(preview_only=True)
        return jsonify(ok=True, preview=prev_b64)
    except Exception as e:
        return jsonify(ok=False, error=str(e)), 400


@app.route("/download", methods=["POST"])
def download():
    try:
        pdf_bytes, _, _, _, _, _, _ = compose_batch(preview_only=False)
        return send_file(io.BytesIO(pdf_bytes), mimetype="application/pdf", as_attachment=True, download_name="printhub_labels.pdf")
    except Exception as e:
        return jsonify(ok=False, error=str(e)), 400


def send_to_lp(pdf_bytes: bytes, printer: dict, bw: bool = False, duplex: bool = False, copies: int = 1, page_ranges: str = "", media: str = "A4"):
    if not printer:
        return False, "No printer configured"
    register_cups_printer(printer["id"], printer["uri"])
    q = cups_queue_name(printer["id"])
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(pdf_bytes)
        tmp_path = tmp.name
    try:
        cmd = ["lp", "-d", q, "-n", str(max(1, min(20, copies))), "-o", f"media={media}", "-o", "fit-to-page"]
        if bw:
            cmd += ["-o", "print-color-mode=monochrome"]
        else:
            cmd += ["-o", "print-color-mode=color"]
        if duplex:
            cmd += ["-o", "sides=two-sided-long-edge"]
        else:
            cmd += ["-o", "sides=one-sided"]
        cleaned_pages = re.sub(r"\s+", "", page_ranges or "")
        if cleaned_pages and PAGE_RANGE_RE.fullmatch(cleaned_pages):
            cmd += ["-P", cleaned_pages]
        cmd += ["--", tmp_path]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
        return res.returncode == 0, (res.stderr or res.stdout or "lp failed").strip()
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


@app.route("/print", methods=["POST"])
def print_label():
    p = get_active_printer()
    if not p:
        return jsonify(ok=False, error="No printer configured"), 400
    try:
        pdf_bytes, _, slots_used, bw, names, layout_key, media = compose_batch(preview_only=False)
    except Exception as e:
        return jsonify(ok=False, error=str(e)), 400
    if not slots_used:
        return jsonify(ok=False, error="No labels selected"), 400
    ok, msg = send_to_lp(pdf_bytes, p, bw=bw, media=media)
    if not ok:
        return jsonify(ok=False, error=msg), 500
    st = load_state()
    key = sheet_key(p["id"], layout_key)
    cur = st.setdefault("sheets", {}).get(key, [])
    st["sheets"][key] = sorted(set(cur + slots_used))
    save_state(st)
    title = ", ".join(names)[:55]
    save_history_entry(title, f"{layout_key}", f"#{', '.join(map(str, slots_used))}" + (" · B&W" if bw else " · Color"), pdf_bytes, bw=bw, printer_id=p["id"], media=media)
    return jsonify(ok=True, message=msg, used_slots=st["sheets"][key])


@app.route("/doc_preview", methods=["POST"])
def doc_preview():
    f = request.files.get("file")
    if not f:
        return jsonify(ok=False), 400
    try:
        raw = f.read()
        ext = os.path.splitext((f.filename or "").lower())[1]
        if ext == ".pdf":
            doc = fitz.open(stream=raw, filetype="pdf")
            pages = len(doc)
            pix = doc[0].get_pixmap(dpi=120, alpha=False)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        else:
            pages = 1
            img = Image.open(io.BytesIO(raw)).convert("RGB")
            img.thumbnail((700, 1000))
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return jsonify(ok=True, pages=pages, preview=base64.b64encode(buf.getvalue()).decode("ascii"))
    except Exception as e:
        return jsonify(ok=False, error=str(e)), 400


@app.route("/doc_print", methods=["POST"])
def doc_print():
    p = get_active_printer()
    if not p:
        return jsonify(ok=False, error="No printer configured"), 400
    f = request.files.get("file")
    if not f:
        return jsonify(ok=False, error="No file"), 400
    try:
        raw = f.read()
        fname = clean_text(f.filename or "Document.pdf", 60)
        duplex = request.form.get("duplex", "0") == "1"
        copies = int(request.form.get("copies", 1))
        pages = request.form.get("pages", "").strip()
        bw = request.form.get("bw", "0") == "1"

        ext = os.path.splitext(fname.lower())[1]
        if ext != ".pdf":
            img = Image.open(io.BytesIO(raw)).convert("L" if bw else "RGB").convert("RGB")
            ibuf = io.BytesIO()
            img.save(ibuf, format="PNG")
            pdf = fitz.open()
            pg = pdf.new_page(width=595.28, height=841.89)
            pg.insert_image(fitz.Rect(20, 20, 575.28, 821.89), stream=ibuf.getvalue(), keep_proportion=True)
            pdf_bytes = pdf.tobytes()
        else:
            pdf_bytes = raw
    except Exception as e:
        return jsonify(ok=False, error=str(e)), 400

    ok, msg = send_to_lp(pdf_bytes, p, bw=bw, duplex=duplex, copies=copies, page_ranges=pages, media="A4")
    if not ok:
        return jsonify(ok=False, error=msg), 500
    det = ("Duplex" if duplex else "1-sided") + (f" · {copies}×" if copies > 1 else "") + (" · B&W" if bw else " · Color")
    save_history_entry(fname, "A4 Doc", det, pdf_bytes, bw=bw, duplex=duplex, printer_id=p["id"], media="A4")
    return jsonify(ok=True, message=msg)


@app.route("/history", methods=["GET"])
def get_history():
    return jsonify(history=load_history())


@app.route("/history/download/<job_id>", methods=["GET"])
def hist_download(job_id):
    if not JOB_ID_RE.fullmatch(job_id):
        return "Invalid ID", 400
    p = os.path.join(HIST_DIR, f"{job_id}.pdf")
    if not os.path.exists(p):
        return "Not found", 404
    return send_file(p, mimetype="application/pdf", as_attachment=True, download_name=f"printhub_{job_id}.pdf")


@app.route("/history/reprint/<job_id>", methods=["POST"])
def hist_reprint(job_id):
    if not JOB_ID_RE.fullmatch(job_id):
        return jsonify(ok=False, error="Invalid ID"), 400
    p = os.path.join(HIST_DIR, f"{job_id}.pdf")
    if not os.path.exists(p):
        return jsonify(ok=False, error="File no longer in history"), 404
    hist = load_history()
    entry = next((x for x in hist if x["id"] == job_id), {})
    printer = get_active_printer()
    with open(p, "rb") as f:
        pdf_bytes = f.read()
    ok, msg = send_to_lp(pdf_bytes, printer, bw=bool(entry.get("bw", False)), duplex=bool(entry.get("duplex", False)), media=entry.get("media", "A4"))
    if not ok:
        return jsonify(ok=False, error=msg), 500
    return jsonify(ok=True)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8095, threaded=True)
