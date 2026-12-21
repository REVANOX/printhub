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
<meta name="csrf-token" content="{{ csrf_token }}">
<meta name="auth-enabled" content="{{ '1' if auth_enabled else '0' }}">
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
    <button class="tab" data-tab="scan">📷 Scan</button>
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
          <option value="1x1_a4">A4 · 1×1 (210×297 mm)</option>
          <option value="1x1_a5">A5 · 1×1 (148×210 mm)</option>
          <option value="1x1_a6" data-i18n="lay_a6">A6 · Direkt (105×148 mm)</option>
          <option value="1x1_a7">A7 · 1×1 (74×105 mm)</option>
          <option value="100x150">Thermo · 100×150 mm (4×6")</option>
          <option value="100x100">Thermo · 100×100 mm</option>
          <option value="102x152">Thermo · 102×152 mm (4×6" US)</option>
          <option value="80x100">Thermo · 80×100 mm</option>
          <option value="custom">Custom (mm)</option>
        </select>
      </div>
      <div class="form-grid" id="customFormatRow" style="display:none;margin-bottom:8px;">
        <div class="field"><label>Breite (mm)</label><input type="number" id="customW" min="20" max="500" value="100"></div>
        <div class="field"><label>Höhe (mm)</label><input type="number" id="customH" min="20" max="500" value="150"></div>
      </div>
      <div class="sec-head" style="margin-top:6px;">
        <span>Druckprofil</span>
        <div style="display:flex;gap:6px;align-items:center;">
          <select id="profileSel" style="width:auto;padding:4px 8px;font-size:12px;"><option value="">— Profil wählen —</option></select>
          <button type="button" class="mini-btn" id="saveProfileBtn">💾</button>
        </div>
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
        <div class="field">
          <label data-i18n="color_mode">Farbmodus</label>
          <select id="labelColorMode">
            <option value="bw" data-i18n="mode_bw">Schwarzweiß</option>
            <option value="color" data-i18n="mode_color">Farbe</option>
          </select>
        </div>
        <div class="field">
          <label>Rand (mm)</label>
          <input type="number" id="marginMm" min="0" max="25" step="0.5" value="4">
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

  <!-- TAB 3: SMARTPHONE SCANNER -->
  <div class="pane" id="pane-scan">
    <div class="card">
      <label class="file-btn" for="scanInput">
        <span>📷 Dokument fotografieren oder Bilder wählen</span>
        <small id="scanFname">Mehrere Seiten möglich · Auto-Zuschnitt & PDF</small>
      </label>
      <input id="scanInput" type="file" accept="image/*,.pdf" capture="environment" multiple>
      <div class="opts">
        <label><input type="checkbox" id="scanCrop" checked> <span>Rand automatisch zuschneiden</span></label>
        <label><input type="checkbox" id="scanEnhance" checked> <span>Kontrast & Schärfe optimieren</span></label>
        <label><input type="checkbox" id="scanBw" checked> <span>Dokument-S/W-Modus</span></label>
      </div>
    </div>
    <div class="card preview-box" id="scanPrevCard" style="display:none">
      <div class="sec-head"><span>Scan-Vorschau</span><span id="scanPageCount"></span></div>
      <img id="scanPrevImg" alt="Scan preview">
    </div>
    <div class="actions">
      <button class="btn btn-print" id="scanPrintBtn" disabled>🖨️ Scan drucken</button>
      <button class="btn btn-dl" id="scanDlBtn" disabled>⬇️ Scan als PDF</button>
    </div>
  </div>

  <!-- TAB 4: HISTORY & STATS -->
  <div class="pane" id="pane-hist">
    <div class="card">
      <div class="sec-head"><span>📊 Papier- & Etiketten-Statistik</span></div>
      <div id="statsBox" style="display:grid;grid-template-columns:repeat(2,1fr);gap:8px;font-size:12px;"></div>
    </div>
    <div class="card">
      <div class="sec-head">
        <span data-i18n="hist_title">Druckwarteschlange & Verlauf</span>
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
(() => {
  const _origFetch = window.fetch;
  const csrf = document.querySelector('meta[name="csrf-token"]')?.content || "";
  window.fetch = function(input, init = {}) {
    const method = (init.method || "GET").toUpperCase();
    if (!["GET", "HEAD", "OPTIONS"].includes(method) && csrf) {
      const headers = new Headers(init.headers || {});
      if (!headers.has("X-CSRF-Token")) headers.set("X-CSRF-Token", csrf);
      init = { ...init, headers };
    }
    return _origFetch(input, init).then(r => {
      if (r.status === 401 && document.querySelector('meta[name="auth-enabled"]')?.content === "1") {
        window.location.href = "/auth/login";
      }
      return r;
    });
  };
})();
</script>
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
  "1x1_a4": { cols: 1, count: 1, dim: "210 × 297 mm", names: { de: ["1 · Vollseite A4"], en: ["1 · Full A4"] } },
  "1x1_a5": { cols: 1, count: 1, dim: "148 × 210 mm", names: { de: ["1 · Vollbild A5"], en: ["1 · Full A5"] } },
  "1x1_a6": { cols: 1, count: 1, dim: "105 × 148 mm", names: { de: ["1 · Vollbild A6"], en: ["1 · Full A6"] } },
  "1x1_a7": { cols: 1, count: 1, dim: "74 × 105 mm", names: { de: ["1 · Vollbild A7"], en: ["1 · Full A7"] } },
  "100x150": { cols: 1, count: 1, dim: "100 × 150 mm", names: { de: ["1 · Thermo 100×150"], en: ["1 · Thermal 100×150"] } },
  "100x100": { cols: 1, count: 1, dim: "100 × 100 mm", names: { de: ["1 · Thermo 100×100"], en: ["1 · Thermal 100×100"] } },
  "102x152": { cols: 1, count: 1, dim: "102 × 152 mm", names: { de: ["1 · Thermo 102×152"], en: ["1 · Thermal 102×152"] } },
  "80x100": { cols: 1, count: 1, dim: "80 × 100 mm", names: { de: ["1 · Thermo 80×100"], en: ["1 · Thermal 80×100"] } },
  "custom": { cols: 1, count: 1, dim: "Custom mm", names: { de: ["1 · Custom"], en: ["1 · Custom"] } },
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
  document.getElementById("customFormatRow").style.display = currentLayout === "custom" ? "grid" : "none";
  document.getElementById("prevDim").textContent = currentLayout === "custom"
    ? (document.getElementById("customW").value + " × " + document.getElementById("customH").value + " mm")
    : LAYOUT_META[currentLayout].dim;
  await loadState();
  items.forEach((it) => { it.slot = Math.min(it.slot, LAYOUT_META[currentLayout].count); });
  renderItems();
  schedulePreview();
});
document.getElementById("customFormatRow").style.display = currentLayout === "custom" ? "grid" : "none";
["customW", "customH", "marginMm"].forEach(id => document.getElementById(id).addEventListener("change", schedulePreview));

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
  fd.append("custom_w_mm", document.getElementById("customW").value || "100");
  fd.append("custom_h_mm", document.getElementById("customH").value || "150");
  fd.append("margin_mm", document.getElementById("marginMm").value || "4");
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

async function loadProfiles() {
  try {
    const r = await fetch("/profiles");
    const d = await r.json();
    const sel = document.getElementById("profileSel");
    const list = d.profiles || [];
    sel.innerHTML = '<option value="">— Profil wählen —</option>';
    list.forEach(p => {
      const o = document.createElement("option");
      o.value = p.id; o.textContent = p.name;
      o.dataset.prof = JSON.stringify(p);
      sel.appendChild(o);
    });
  } catch {}
}

document.getElementById("profileSel").addEventListener("change", async (e) => {
  const opt = e.target.selectedOptions[0];
  if (!opt || !opt.dataset.prof) return;
  const p = JSON.parse(opt.dataset.prof);
  if (p.layout && LAYOUT_META[p.layout]) {
    currentLayout = p.layout;
    layoutSel.value = currentLayout;
    localStorage.setItem("ph_layout", currentLayout);
    document.getElementById("customFormatRow").style.display = currentLayout === "custom" ? "grid" : "none";
  }
  if (p.custom_w_mm) document.getElementById("customW").value = p.custom_w_mm;
  if (p.custom_h_mm) document.getElementById("customH").value = p.custom_h_mm;
  if (p.margin_mm !== undefined) document.getElementById("marginMm").value = p.margin_mm;
  if (p.scale) { document.getElementById("scale").value = p.scale; document.getElementById("scaleVal").textContent = p.scale + "%"; }
  document.getElementById("labelColorMode").value = p.bw ? "bw" : "color";
  document.getElementById("contrast").checked = !!p.contrast;
  document.getElementById("autocrop").checked = !!p.autocrop;
  await loadState();
  schedulePreview();
  toast("✅ Profil: " + p.name);
});

document.getElementById("saveProfileBtn").addEventListener("click", async () => {
  const name = prompt("Name für das Druckprofil:");
  if (!name) return;
  const r = await fetch("/profiles", {
    method: "POST", headers: {"Content-Type":"application/json"},
    body: JSON.stringify({
      name,
      layout: currentLayout,
      custom_w_mm: parseFloat(document.getElementById("customW").value || "0"),
      custom_h_mm: parseFloat(document.getElementById("customH").value || "0"),
      margin_mm: parseFloat(document.getElementById("marginMm").value || "4"),
      scale: parseInt(document.getElementById("scale").value || "98", 10),
      bw: document.getElementById("labelColorMode").value === "bw",
      contrast: document.getElementById("contrast").checked,
      autocrop: document.getElementById("autocrop").checked,
    })
  });
  if ((await r.json()).ok) { await loadProfiles(); toast("✅ Profil gespeichert"); }
});

async function loadHistory() {
  const box = document.getElementById("histList");
  try {
    const r = await fetch("/jobs");
    const d = await r.json();
    const list = d.jobs || [];
    const queue = d.queue || [];
    if (!list.length && !queue.length) {
      box.innerHTML = "";
      const nh = document.createElement("div");
      nh.style.fontSize = "13px"; nh.style.color = "var(--muted)"; nh.textContent = t("no_hist");
      box.appendChild(nh);
      return;
    }
    box.innerHTML = "";
    if (queue.length) {
      const qInfo = document.createElement("div");
      qInfo.style.cssText = "font-size:12px;color:#38bdf8;margin-bottom:8px;font-weight:600;";
      qInfo.textContent = "⏳ Aktive CUPS-Warteschlange: " + queue.length;
      box.appendChild(qInfo);
    }
    list.forEach(h => {
      const el = document.createElement("div"); el.className = "list-card";
      const meta = document.createElement("div"); meta.className = "list-meta";
      const ti = document.createElement("div"); ti.className = "list-title";
      const badge = h.status === "failed" ? "❌ " : (h.status === "cancelled" ? "🚫 " : "✅ ");
      ti.textContent = badge + h.title;
      const su = document.createElement("div"); su.className = "list-sub";
      su.textContent = h.time + " · " + h.mode + " · " + h.details + (h.printer_name ? " · " + h.printer_name : "");
      meta.appendChild(ti); meta.appendChild(su);
      const btns = document.createElement("div"); btns.className = "list-btns";
      const rb = document.createElement("button"); rb.className = "mini-btn";
      rb.textContent = h.status === "failed" ? "🔁" : t("reprint");
      rb.onclick = () => retryJob(h.id);
      if (h.cups_job_id && h.status !== "cancelled") {
        const cb = document.createElement("button"); cb.className = "mini-btn"; cb.textContent = "✕";
        cb.onclick = () => cancelJob(h.id);
        btns.appendChild(cb);
      }
      const dl = document.createElement("a"); dl.className = "mini-btn"; dl.style.textDecoration = "none";
      dl.href = "/history/download/" + encodeURIComponent(h.id); dl.textContent = "⬇️";
      btns.appendChild(rb); btns.appendChild(dl);
      el.appendChild(meta); el.appendChild(btns);
      box.appendChild(el);
    });
  } catch {}
}

window.retryJob = async function(id) {
  try {
    const r = await fetch("/jobs/" + encodeURIComponent(id) + "/retry", { method: "POST" });
    const d = await r.json();
    if (d.ok) { toast(t("sent_ok")); loadHistory(); }
    else { toast("❌ " + (d.error || "Error"), false); loadHistory(); }
  } catch (e) { toast("❌ " + e, false); }
};

window.cancelJob = async function(id) {
  try {
    const r = await fetch("/jobs/" + encodeURIComponent(id) + "/cancel", { method: "POST" });
    const d = await r.json();
    if (d.ok) { toast("🚫 Abgebrochen"); loadHistory(); }
  } catch {}
};

window.reprint = window.retryJob;

async function loadStats() {
  const box = document.getElementById("statsBox");
  if (!box) return;
  try {
    const r = await fetch("/api/stats");
    const d = await r.json();
    const s = d.stats || {};
    box.innerHTML = "";
    [
      ["🏷️ Etiketten", s.labels_printed || 0],
      ["📄 A4-Bögen", s.a4_sheets_used || 0],
      ["♻️ Eingespart", s.labels_saved || 0],
      ["✅ / ❌ Jobs", (s.jobs_completed || 0) + " / " + (s.jobs_failed || 0)]
    ].forEach(([k, v]) => {
      const c = document.createElement("div");
      c.style.cssText = "background:rgba(255,255,255,0.04);border:1px solid rgba(255,255,255,0.08);border-radius:10px;padding:8px 10px;";
      c.innerHTML = '<div style="color:var(--muted);font-size:11px;"></div><div style="font-size:15px;font-weight:700;margin-top:2px;"></div>';
      c.children[0].textContent = k;
      c.children[1].textContent = String(v);
      box.appendChild(c);
    });
  } catch {}
}

let scanFiles = [];
function buildScanForm(action) {
  const fd = new FormData();
  scanFiles.forEach((f, idx) => fd.append("file_" + idx, f));
  fd.append("autocrop", document.getElementById("scanCrop").checked ? "1" : "0");
  fd.append("enhance", document.getElementById("scanEnhance").checked ? "1" : "0");
  fd.append("bw", document.getElementById("scanBw").checked ? "1" : "0");
  fd.append("action", action);
  return fd;
}
async function updateScanPreview() {
  if (!scanFiles.length) return;
  const r = await fetch("/scan/process", { method: "POST", body: buildScanForm("preview") });
  const d = await r.json();
  if (d.ok) {
    document.getElementById("scanPrevImg").src = "data:image/png;base64," + d.preview;
    document.getElementById("scanPageCount").textContent = d.pages + "×";
    document.getElementById("scanPrevCard").style.display = "block";
  }
}
document.getElementById("scanInput").addEventListener("change", (e) => {
  scanFiles = Array.from(e.target.files || []);
  document.getElementById("scanFname").textContent = scanFiles.length ? (scanFiles.length + " Seite(n) gewählt") : "Mehrere Seiten möglich · Auto-Zuschnitt & PDF";
  document.getElementById("scanPrintBtn").disabled = !scanFiles.length;
  document.getElementById("scanDlBtn").disabled = !scanFiles.length;
  if (scanFiles.length) updateScanPreview();
});
["scanCrop","scanEnhance","scanBw"].forEach(id => document.getElementById(id).addEventListener("change", updateScanPreview));
document.getElementById("scanDlBtn").addEventListener("click", async () => {
  if (!scanFiles.length) return;
  const r = await fetch("/scan/process", { method: "POST", body: buildScanForm("download") });
  if (!r.ok) return;
  const blob = await r.blob();
  const u = URL.createObjectURL(blob);
  const a = document.createElement("a"); a.href = u; a.download = "printhub_scan.pdf"; a.click();
  URL.revokeObjectURL(u);
});
document.getElementById("scanPrintBtn").addEventListener("click", async () => {
  if (!scanFiles.length) return;
  const r = await fetch("/scan/process", { method: "POST", body: buildScanForm("print") });
  const d = await r.json();
  if (d.ok) { toast(t("sent_ok")); loadStats(); }
  else toast("❌ " + (d.error || "Error"), false);
});

document.getElementById("refreshHistBtn").addEventListener("click", () => { loadHistory(); loadStats(); });

applyLang();
loadProfiles();
loadStats();
loadPrinters().then(() => { loadPrinterStatus(); loadState(); });
</script>
</body>
</html>"""

LOGIN_HTML = """<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1">
<meta name="theme-color" content="#0b0f17">
<title>PrintHub – Login</title>
<style>
  * { box-sizing: border-box; }
  body {
    margin: 0; min-height: 100vh; display: flex; align-items: center; justify-content: center; padding: 20px;
    font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, sans-serif;
    background: radial-gradient(circle at top right, #132038 0%, #0b0f17 55%);
    color: #f1f5f9;
  }
  .card {
    width: 100%; max-width: 380px; padding: 28px 24px; border-radius: 20px;
    background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.1);
    box-shadow: 0 20px 50px rgba(0,0,0,0.45); backdrop-filter: blur(12px);
  }
  h1 { margin: 0 0 6px; font-size: 22px; display: flex; align-items: center; gap: 10px; }
  p { margin: 0 0 20px; color: #94a3b8; font-size: 14px; }
  label { display: block; font-size: 13px; color: #cbd5e1; margin-bottom: 6px; }
  input {
    width: 100%; padding: 11px 13px; margin-bottom: 14px; border-radius: 10px; font-size: 15px;
    background: rgba(15,23,42,0.8); border: 1px solid rgba(255,255,255,0.14); color: #f8fafc;
  }
  input:focus { outline: none; border-color: #38bdf8; }
  button {
    width: 100%; padding: 12px; border: 0; border-radius: 12px; font-size: 15px; font-weight: 600;
    background: linear-gradient(135deg, #0284c7, #2563eb); color: #fff; cursor: pointer;
  }
  .err {
    margin-bottom: 14px; padding: 10px 12px; border-radius: 10px; font-size: 13px;
    background: rgba(239,68,68,0.16); border: 1px solid rgba(239,68,68,0.35); color: #fecaca;
  }
</style>
</head>
<body>
  <form class="card" method="post" action="/auth/login">
    <input type="hidden" name="_csrf" value="{{ csrf_token }}">
    <h1>PrintHub</h1>
    <p>Bitte anmelden, um fortzufahren.</p>
    {% if error %}<div class="err">{{ error }}</div>{% endif %}
    <label for="u">Benutzername</label>
    <input id="u" name="username" autocomplete="username" required autofocus>
    <label for="p">Passwort</label>
    <input id="p" name="password" type="password" autocomplete="current-password" required>
    <button type="submit">Anmelden</button>
  </form>
</body>
</html>"""
