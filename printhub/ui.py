HTML = """<!doctype html>
<html lang="de" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black">
<meta name="theme-color" content="#0f1b33">
<meta name="csrf-token" content="{{ csrf_token }}">
<meta name="auth-enabled" content="{{ '1' if auth_enabled else '0' }}">
<link rel="manifest" href="/manifest.webmanifest">
<link rel="apple-touch-icon" href="/icon-192.png">
<link rel="icon" type="image/png" href="/icon-192.png">
<title>PrintHub – Smart Print Server</title>
<style>
  :root, :root[data-theme="light"] {
    --bg: #f1f5f9;
    --surface: #ffffff;
    --surface-2: #f8fafc;
    --border: #e2e8f0;
    --text: #0f172a;
    --muted: #64748b;
    --sidebar-bg: #0f1b33;
    --sidebar-text: #cbd5e1;
    --sidebar-active: rgba(56, 189, 248, 0.18);
    --accent: #2563eb;
    --accent-soft: #dbeafe;
    --shadow: 0 4px 18px rgba(15, 23, 42, 0.06);
  }
  :root[data-theme="dark"] {
    --bg: #0b1120;
    --surface: #111a2e;
    --surface-2: #16223b;
    --border: rgba(255, 255, 255, 0.09);
    --text: #f1f5f9;
    --muted: #94a3b8;
    --sidebar-bg: #091020;
    --sidebar-text: #cbd5e1;
    --sidebar-active: rgba(56, 189, 248, 0.22);
    --accent: #38bdf8;
    --accent-soft: rgba(56, 189, 248, 0.15);
    --shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
  }
  * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
  html, body { margin: 0; height: 100%; font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, sans-serif; background: var(--bg); color: var(--text); }
  .app { display: flex; min-height: 100vh; }

  /* Sidebar */
  .sidebar {
    width: 248px; flex-shrink: 0; background: var(--sidebar-bg); color: var(--sidebar-text);
    display: flex; flex-direction: column; padding: 18px 14px; position: sticky; top: 0; height: 100vh; z-index: 40;
    transition: transform .22s ease;
  }
  .sb-brand { display: flex; align-items: center; gap: 11px; padding: 4px 8px 18px; border-bottom: 1px solid rgba(255,255,255,0.08); }
  .sb-logo { width: 38px; height: 38px; border-radius: 11px; background: linear-gradient(135deg, #38bdf8, #2563eb); display: flex; align-items: center; justify-content: center; font-size: 20px; color: #fff; }
  .sb-brand h2 { margin: 0; font-size: 17px; color: #fff; font-weight: 700; }
  .sb-brand small { font-size: 11px; color: #94a3b8; display: block; }
  .sb-nav { flex: 1; overflow-y: auto; padding: 12px 0; display: flex; flex-direction: column; gap: 3px; }
  .nav-item {
    display: flex; align-items: center; justify-content: space-between; gap: 10px;
    padding: 10px 12px; border-radius: 10px; border: 0; background: transparent; color: var(--sidebar-text);
    font-size: 13.5px; font-weight: 500; cursor: pointer; text-align: left; width: 100%;
  }
  .nav-item:hover { background: rgba(255,255,255,0.07); color: #fff; }
  .nav-item.active { background: linear-gradient(90deg, rgba(37,99,235,0.85), rgba(56,189,248,0.35)); color: #fff; font-weight: 600; }
  .nav-left { display: flex; align-items: center; gap: 10px; }
  .nav-badge { background: #38bdf8; color: #0f172a; font-size: 11px; font-weight: 700; padding: 1px 7px; border-radius: 999px; display: none; }
  .sb-foot { padding-top: 12px; border-top: 1px solid rgba(255,255,255,0.08); font-size: 11px; color: #94a3b8; }
  .sb-pill { display: flex; align-items: center; gap: 8px; padding: 8px 10px; border-radius: 10px; background: rgba(34,197,94,0.14); color: #86efac; font-weight: 600; font-size: 12px; margin-bottom: 8px; }
  .sb-backdrop { display: none; position: fixed; inset: 0; background: rgba(0,0,0,0.5); z-index: 35; }

  /* Main */
  .main { flex: 1; min-width: 0; display: flex; flex-direction: column; }
  .topbar {
    display: flex; align-items: center; justify-content: space-between; gap: 12px;
    padding: 16px 24px 8px; flex-wrap: wrap;
  }
  .topbar-left { display: flex; align-items: center; gap: 12px; }
  .menu-btn { display: none; border: 1px solid var(--border); background: var(--surface); color: var(--text); border-radius: 10px; padding: 8px 11px; font-size: 16px; cursor: pointer; }
  .topbar h1 { margin: 0; font-size: 21px; font-weight: 700; }
  .topbar-sub { font-size: 13px; color: var(--muted); margin-top: 2px; }
  .topbar-right { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  .chip {
    display: inline-flex; align-items: center; gap: 6px; padding: 7px 12px; border-radius: 999px;
    background: var(--surface); border: 1px solid var(--border); font-size: 12.5px; font-weight: 600; color: var(--text); cursor: pointer;
    box-shadow: var(--shadow);
  }
  .content { padding: 12px 24px 32px; max-width: 1280px; width: 100%; }
  .view { display: none; }
  .view.active { display: block; }

  /* Cards & Grids */
  .kpi-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-bottom: 18px; }
  .kpi {
    border-radius: 16px; padding: 16px 18px; display: flex; align-items: center; gap: 14px;
    box-shadow: var(--shadow); border: 1px solid var(--border);
  }
  .kpi.blue { background: linear-gradient(135deg, rgba(59,130,246,0.16), rgba(37,99,235,0.06)); }
  .kpi.green { background: linear-gradient(135deg, rgba(34,197,94,0.18), rgba(16,185,129,0.06)); }
  .kpi.purple { background: linear-gradient(135deg, rgba(168,85,247,0.18), rgba(139,92,246,0.06)); }
  .kpi.amber { background: linear-gradient(135deg, rgba(245,158,11,0.18), rgba(217,119,6,0.06)); }
  .kpi-icon { width: 46px; height: 46px; border-radius: 13px; display: flex; align-items: center; justify-content: center; font-size: 22px; background: rgba(255,255,255,0.65); color: #0f172a; flex-shrink: 0; }
  :root[data-theme="dark"] .kpi-icon { background: rgba(255,255,255,0.1); color: #fff; }
  .kpi-val { font-size: 24px; font-weight: 800; line-height: 1.1; }
  .kpi-lbl { font-size: 12.5px; color: var(--muted); font-weight: 600; margin-top: 2px; }
  .kpi-sub { font-size: 11.5px; color: var(--muted); margin-top: 3px; }

  .dash-grid { display: grid; grid-template-columns: 1.35fr 1fr; gap: 16px; margin-bottom: 16px; }
  .card {
    background: var(--surface); border: 1px solid var(--border); border-radius: 16px;
    padding: 16px 18px; box-shadow: var(--shadow); margin-bottom: 16px;
  }
  .card-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-bottom: 12px; }
  .card-title { font-size: 15px; font-weight: 700; display: flex; align-items: center; gap: 8px; }
  .link-btn { border: 0; background: transparent; color: var(--accent); font-size: 12.5px; font-weight: 600; cursor: pointer; }

  .printer-cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 12px; }
  .p-card {
    background: var(--surface-2); border: 1px solid var(--border); border-radius: 14px; padding: 14px;
    display: flex; flex-direction: column; justify-content: space-between; gap: 10px;
  }
  .p-top { display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; }
  .p-name { font-weight: 700; font-size: 14px; }
  .p-type { font-size: 11.5px; color: var(--muted); margin-top: 2px; }
  .dot { width: 10px; height: 10px; border-radius: 50%; flex-shrink: 0; margin-top: 4px; }
  .dot.on { background: #22c55e; box-shadow: 0 0 0 4px rgba(34,197,94,0.18); }
  .dot.off { background: #ef4444; box-shadow: 0 0 0 4px rgba(239,68,68,0.18); }
  .ink-row { display: grid; grid-template-columns: repeat(2, 1fr); gap: 6px; }
  .ink-item { font-size: 11px; color: var(--muted); }
  .ink-bar { height: 5px; border-radius: 99px; background: var(--border); overflow: hidden; margin-top: 3px; }
  .ink-fill { height: 100%; border-radius: 99px; }

  .quick-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; }
  .q-tile {
    border: 1px solid var(--border); border-radius: 14px; padding: 14px 12px; cursor: pointer;
    text-align: center; background: var(--surface-2); color: var(--text); transition: transform .12s;
  }
  .q-tile:hover { transform: translateY(-2px); }
  .q-tile .qi { font-size: 24px; margin-bottom: 6px; }
  .q-tile b { display: block; font-size: 13px; }
  .q-tile small { font-size: 11px; color: var(--muted); }

  /* Forms, Buttons, Tables */
  .subtabs { display: flex; gap: 8px; margin-bottom: 14px; flex-wrap: wrap; }
  .subtab { padding: 9px 15px; border-radius: 10px; border: 1px solid var(--border); background: var(--surface); color: var(--muted); font-weight: 600; font-size: 13px; cursor: pointer; }
  .subtab.active { background: var(--accent); color: #fff; border-color: var(--accent); }

  .btn {
    padding: 11px 16px; border-radius: 11px; border: 0; font-weight: 600; font-size: 13.5px; cursor: pointer;
    display: inline-flex; align-items: center; justify-content: center; gap: 7px;
  }
  .btn-primary { background: linear-gradient(135deg, #0284c7, #2563eb); color: #fff; }
  .btn-secondary { background: var(--surface-2); color: var(--text); border: 1px solid var(--border); }
  .btn:disabled { opacity: 0.45; cursor: not-allowed; }
  .mini-btn { padding: 6px 10px; border-radius: 8px; border: 1px solid var(--border); background: var(--surface); color: var(--text); font-size: 12px; font-weight: 600; cursor: pointer; }

  .form-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px; margin-top: 12px; }
  .field label { display: block; font-size: 12px; font-weight: 600; color: var(--muted); margin-bottom: 5px; }
  input[type="text"], input[type="number"], select {
    width: 100%; padding: 9px 11px; border-radius: 10px; border: 1px solid var(--border);
    background: var(--surface-2); color: var(--text); font-size: 13.5px;
  }
  .opts { display: flex; flex-direction: column; gap: 8px; margin-top: 12px; font-size: 13px; }
  .opts label { display: flex; align-items: center; gap: 8px; cursor: pointer; }
  .file-btn {
    display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 4px;
    padding: 22px 14px; border: 2px dashed rgba(56,189,248,0.45); border-radius: 14px;
    background: rgba(56,189,248,0.06); cursor: pointer; text-align: center; font-weight: 600; font-size: 14px;
  }
  .file-btn small { font-weight: 400; font-size: 12px; color: var(--muted); }
  input[type="file"] { display: none; }

  .sheet-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px; margin-top: 8px; }
  .sheet-slot {
    padding: 12px 8px; border-radius: 10px; border: 1px solid var(--border); background: var(--surface-2);
    color: var(--text); font-size: 12.5px; font-weight: 600; cursor: pointer;
  }
  .sheet-slot.used { background: rgba(239,68,68,0.12); border-color: rgba(239,68,68,0.45); color: #dc2626; }
  .list-row {
    display: flex; align-items: center; justify-content: space-between; gap: 10px;
    padding: 10px 12px; border-radius: 11px; background: var(--surface-2); border: 1px solid var(--border); margin-top: 8px;
  }
  .list-meta { min-width: 0; flex: 1; }
  .list-title { font-size: 13.5px; font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .list-sub { font-size: 11.5px; color: var(--muted); margin-top: 2px; }
  .preview-box img { max-width: 100%; max-height: 440px; border-radius: 10px; border: 1px solid var(--border); display: block; margin: 8px auto 0; background: #fff; }
  .analyze-banner {
    margin-top: 10px; padding: 10px 12px; border-radius: 11px; background: var(--accent-soft);
    border: 1px solid rgba(37,99,235,0.3); font-size: 12.5px; display: none; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
  }
  .bars { display: flex; align-items: flex-end; gap: 10px; height: 150px; padding-top: 16px; }
  .bar-col { flex: 1; display: flex; flex-direction: column; align-items: center; gap: 6px; height: 100%; justify-content: flex-end; }
  .bar { width: 100%; max-width: 34px; border-radius: 7px 7px 0 0; background: linear-gradient(180deg, #38bdf8, #2563eb); min-height: 4px; }
  .bar-lbl { font-size: 11px; color: var(--muted); }
  pre { background: var(--surface-2); border: 1px solid var(--border); padding: 12px; border-radius: 10px; overflow-x: auto; font-size: 12px; }

  .toast {
    position: fixed; right: 20px; bottom: 20px; padding: 12px 16px; border-radius: 12px;
    font-size: 13px; font-weight: 600; display: none; z-index: 99; box-shadow: 0 10px 28px rgba(0,0,0,0.25);
  }
  .toast.ok { display: block; background: #14532d; color: #dcfce7; }
  .toast.err { display: block; background: #7f1d1d; color: #fee2e2; }

  @media (max-width: 960px) {
    .kpi-grid { grid-template-columns: repeat(2, 1fr); }
    .dash-grid { grid-template-columns: 1fr; }
    .quick-grid { grid-template-columns: repeat(2, 1fr); }
  }
  @media (max-width: 820px) {
    .sidebar { position: fixed; left: 0; top: 0; bottom: 0; transform: translateX(-100%); }
    .sidebar.open { transform: translateX(0); }
    .sb-backdrop.open { display: block; }
    .menu-btn { display: inline-flex; }
    .topbar, .content { padding-left: 14px; padding-right: 14px; }
    .form-grid { grid-template-columns: 1fr; }
  }
</style>
</head>
<body>
<div class="sb-backdrop" id="sbBackdrop"></div>
<div class="app">
  <aside class="sidebar" id="sidebar">
    <div class="sb-brand">
      <div class="sb-logo">🖨️</div>
      <div><h2>PrintHub</h2><small>Smart Print Server</small></div>
    </div>
    <nav class="sb-nav" id="sbNav">
      <button class="nav-item active" data-view="dashboard"><span class="nav-left"><span>🏠</span><span data-i18n="nav_dash">Dashboard</span></span></button>
      <button class="nav-item" data-view="print"><span class="nav-left"><span>🖨️</span><span data-i18n="nav_print">Drucken</span></span></button>
      <button class="nav-item" data-view="scan"><span class="nav-left"><span>📷</span><span data-i18n="nav_scan">Dokument scannen</span></span></button>
      <button class="nav-item" data-view="queue"><span class="nav-left"><span>⏳</span><span data-i18n="nav_queue">Druckwarteschlange</span></span><span class="nav-badge" id="queueBadge">0</span></button>
      <button class="nav-item" data-view="history"><span class="nav-left"><span>🕒</span><span data-i18n="nav_hist">Druckhistorie</span></span></button>
      <button class="nav-item" data-view="profiles"><span class="nav-left"><span>📋</span><span data-i18n="nav_prof">Druckprofile</span></span></button>
      <button class="nav-item" data-view="printers"><span class="nav-left"><span>⚙️</span><span data-i18n="nav_printers">Drucker verwalten</span></span></button>
      <button class="nav-item" data-view="stats"><span class="nav-left"><span>📊</span><span data-i18n="nav_stats">Statistiken</span></span></button>
      <button class="nav-item" data-view="ha"><span class="nav-left"><span>🏡</span><span>Home Assistant</span></span></button>
      <button class="nav-item" data-view="settings"><span class="nav-left"><span>🛠️</span><span data-i18n="nav_settings">Einstellungen</span></span></button>
      <button class="nav-item" data-view="about"><span class="nav-left"><span>ℹ️</span><span data-i18n="nav_about">Über PrintHub</span></span></button>
    </nav>
    <div class="sb-foot">
      <div class="sb-pill" id="sbSysPill">● Online</div>
      <div id="sbVersion">v1.0.0 · REVANOX</div>
    </div>
  </aside>

  <main class="main">
    <header class="topbar">
      <div class="topbar-left">
        <button class="menu-btn" id="menuBtn">☰</button>
        <div>
          <h1 id="pageTitle">Willkommen bei PrintHub!</h1>
          <div class="topbar-sub" id="pageSub">Deine zentrale Drucklösung – lokal, sicher und flexibel.</div>
        </div>
      </div>
      <div class="topbar-right">
        <span class="chip" id="hostChip">🖥️ —</span>
        <span class="chip" id="activePrinterChip">🖨️ —</span>
        <button class="chip" id="langBtn">DE</button>
        <button class="chip" id="themeBtn">🌙</button>
      </div>
    </header>

    <div class="content">
      <!-- 1. DASHBOARD -->
      <section class="view active" id="view-dashboard">
        <div class="kpi-grid">
          <div class="kpi blue"><div class="kpi-icon">🖨️</div><div><div class="kpi-val" id="kpiPrinters">0</div><div class="kpi-lbl">Drucker</div><div class="kpi-sub" id="kpiPrintersSub">—</div></div></div>
          <div class="kpi green"><div class="kpi-icon">📄</div><div><div class="kpi-val" id="kpiJobs">0</div><div class="kpi-lbl">Druckaufträge</div><div class="kpi-sub" id="kpiJobsSub">Erfasst</div></div></div>
          <div class="kpi purple"><div class="kpi-icon">♻️</div><div><div class="kpi-val" id="kpiSaved">0</div><div class="kpi-lbl">Blätter gespart</div><div class="kpi-sub" id="kpiLabelsSub">0 Etiketten</div></div></div>
          <div class="kpi amber"><div class="kpi-icon">⏱️</div><div><div class="kpi-val" id="kpiRate">—</div><div class="kpi-lbl">Erfolgsrate</div><div class="kpi-sub" id="kpiRateSub">0 fehlgeschlagen</div></div></div>
        </div>

        <div class="dash-grid">
          <div class="card">
            <div class="card-head">
              <div class="card-title">🖨️ Drucker-Übersicht</div>
              <button class="link-btn" data-nav="printers">Alle anzeigen →</button>
            </div>
            <div class="printer-cards" id="dashPrinters"></div>
          </div>
          <div class="card">
            <div class="card-head">
              <div class="card-title">📊 Monats-Aktivität</div>
              <button class="link-btn" data-nav="stats">Details →</button>
            </div>
            <div class="bars" id="dashChart"></div>
          </div>
        </div>

        <div class="dash-grid">
          <div class="card">
            <div class="card-head">
              <div class="card-title">⏳ Druckwarteschlange</div>
              <button class="link-btn" data-nav="queue">Alle anzeigen →</button>
            </div>
            <div id="dashQueue"></div>
          </div>
          <div class="card">
            <div class="card-head">
              <div class="card-title">🕒 Letzte Druckaufträge</div>
              <button class="link-btn" data-nav="history">Alle anzeigen →</button>
            </div>
            <div id="dashHistory"></div>
          </div>
        </div>

        <div class="card">
          <div class="card-head"><div class="card-title">⚡ Schnellaktionen</div></div>
          <div class="quick-grid">
            <button class="q-tile" data-nav="print" data-sub="doc"><div class="qi">📄</div><b>Dokument drucken</b><small>PDF / Bild auf A4</small></button>
            <button class="q-tile" data-nav="print" data-sub="labels"><div class="qi">🏷️</div><b>Etikett-Layout</b><small>A4 / A6 / 100×150 mm</small></button>
            <button class="q-tile" data-nav="scan"><div class="qi">📷</div><b>Mit Kamera scannen</b><small>Auto-Zuschnitt & PDF</small></button>
            <button class="q-tile" data-nav="profiles"><div class="qi">⚙️</div><b>Druckprofile</b><small>Vorlagen verwalten</small></button>
          </div>
        </div>
      </section>

      <!-- 2. PRINT (LABELS + DOCS) -->
      <section class="view" id="view-print">
        <div class="subtabs">
          <button class="subtab active" id="subLabelsBtn">🏷️ Versandetiketten</button>
          <button class="subtab" id="subDocBtn">📄 A4-Dokument / Bild</button>
        </div>

        <div id="panelLabels">
          <div class="card">
            <div class="card-head">
              <div class="card-title">Format & Druckprofil</div>
              <div style="display:flex;gap:8px;flex-wrap:wrap;">
                <select id="profileSel" style="width:auto;"><option value="">— Profil wählen —</option></select>
                <button class="mini-btn" id="saveProfileBtn">💾 Profil speichern</button>
              </div>
            </div>
            <div class="form-grid" style="margin-top:0;">
              <div class="field">
                <label>Etiketten-Raster / Format</label>
                <select id="layoutSel">
                  <option value="2x2">A4 · 4er-Bogen (2×2 A6)</option>
                  <option value="1x2">A4 · 2er-Bogen (1×2 A5)</option>
                  <option value="2x4">A4 · 8er-Bogen (2×4 A7)</option>
                  <option value="1x1_a4">A4 · 1×1 (210×297 mm)</option>
                  <option value="1x1_a5">A5 · 1×1 (148×210 mm)</option>
                  <option value="1x1_a6">A6 · Direkt (105×148 mm)</option>
                  <option value="1x1_a7">A7 · 1×1 (74×105 mm)</option>
                  <option value="100x150">Thermo · 100×150 mm (4×6")</option>
                  <option value="100x100">Thermo · 100×100 mm</option>
                  <option value="102x152">Thermo · 102×152 mm (4×6" US)</option>
                  <option value="80x100">Thermo · 80×100 mm</option>
                  <option value="custom">Benutzerdefiniert (mm)</option>
                </select>
              </div>
              <div class="field"><label>Rand (mm)</label><input type="number" id="marginMm" min="0" max="25" step="0.5" value="4"></div>
            </div>
            <div class="form-grid" id="customFormatRow" style="display:none;">
              <div class="field"><label>Breite (mm)</label><input type="number" id="customW" min="20" max="500" value="100"></div>
              <div class="field"><label>Höhe (mm)</label><input type="number" id="customH" min="20" max="500" value="150"></div>
            </div>
            <div style="margin-top:14px;">
              <div class="card-head" style="margin-bottom:4px;">
                <span style="font-size:13px;font-weight:600;">Aktueller Bogen (antippen = frei/belegt)</span>
                <button class="mini-btn" id="resetSheetBtn">🔄 Neuer Bogen</button>
              </div>
              <div class="sheet-grid" id="sheetGrid"></div>
            </div>
          </div>

          <div class="card">
            <label class="file-btn" id="dropZone" for="fileInput">
              <span>📄 Etiketten (PDF / Bild) wählen oder hierher ziehen</span>
              <small>Automatische Carrier- & Formaterkennung (DHL, Hermes, DPD, UPS, Amazon, Vinted)</small>
            </label>
            <input id="fileInput" type="file" accept=".pdf,image/*" multiple>
            <div class="analyze-banner" id="analyzeBanner"><span id="analyzeText"></span><button class="mini-btn" id="applyAnalyzeBtn">Empfehlung übernehmen</button></div>
            <div id="itemList"></div>
            <div style="margin-top:8px;display:none;" id="clearRow"><button class="mini-btn" id="clearItemsBtn">🗑️ Liste leeren</button></div>

            <div class="form-grid">
              <div class="field">
                <label>Farbmodus</label>
                <select id="labelColorMode"><option value="bw">Schwarzweiß</option><option value="color">Farbe</option></select>
              </div>
              <div class="field"><label>Skalierung (<span id="scaleVal">98%</span>)</label><input type="range" id="scale" min="60" max="100" value="98"></div>
            </div>
            <div class="opts">
              <label><input type="checkbox" id="contrast" checked> <span>Barcode-Kontrast schärfen</span></label>
              <label><input type="checkbox" id="autocrop" checked> <span>Weißen Rand automatisch abschneiden</span></label>
            </div>
          </div>

          <div class="card preview-box" id="prevCard" style="display:none">
            <div class="card-head"><div class="card-title">Vorschau</div><span id="prevDim" style="font-size:12px;color:var(--muted);"></span></div>
            <img id="prevImg" alt="Preview">
          </div>
          <div style="display:flex;gap:10px;flex-wrap:wrap;">
            <button class="btn btn-primary" id="printBtn" disabled>🖨️ Etiketten drucken</button>
            <button class="btn btn-secondary" id="dlBtn" disabled>⬇️ Fertiges PDF herunterladen</button>
          </div>
        </div>

        <div id="panelDoc" style="display:none;">
          <div class="card">
            <label class="file-btn" for="docInput">
              <span>📄 PDF oder Bild für Vollseite drucken</span>
              <small id="docFname">Rechnungen, Verträge, Dokumente …</small>
            </label>
            <input id="docInput" type="file" accept=".pdf,image/*">
            <div class="form-grid">
              <div class="field"><label>Farbmodus</label><select id="docColorMode"><option value="color">Farbe</option><option value="bw">Schwarzweiß</option></select></div>
              <div class="field"><label>Kopien</label><input type="number" id="docCopies" min="1" max="20" value="1"></div>
              <div class="field"><label>Beidseitig (Duplex)</label><select id="docDuplex"><option value="0">Einseitig</option><option value="1">Beidseitig (Lange Kante)</option></select></div>
              <div class="field"><label>Seitenbereich (z. B. 1-2, 4)</label><input type="text" id="docPages" placeholder="Alle"></div>
            </div>
          </div>
          <div class="card preview-box" id="docPrevCard" style="display:none">
            <div class="card-head"><div class="card-title">Vorschau (Seite 1)</div><span id="docPageCount"></span></div>
            <img id="docPrevImg" alt="Doc preview">
          </div>
          <button class="btn btn-primary" id="docPrintBtn" disabled>🖨️ Dokument drucken</button>
        </div>
      </section>

      <!-- 3. SCANNER -->
      <section class="view" id="view-scan">
        <div class="card">
          <div class="card-head">
            <div class="card-title">📷 Smart Document Scanner (Live)</div>
            <label style="display:flex;align-items:center;gap:6px;font-size:12.5px;cursor:pointer;">
              <input type="checkbox" id="liveAutoChk" checked> <span>Auto-Aufnahme</span>
            </label>
          </div>

          <div id="liveCamWrap">
            <div style="position:relative;border-radius:14px;overflow:hidden;background:#090d16;min-height:260px;max-height:62vh;">
              <video id="liveScanVideo" playsinline muted style="width:100%;max-height:62vh;object-fit:cover;display:block;"></video>
              <canvas id="liveScanOverlay" style="position:absolute;inset:0;width:100%;height:100%;pointer-events:none;"></canvas>
              <div id="liveScanStatus" style="position:absolute;left:12px;right:12px;top:12px;padding:8px 12px;border-radius:10px;background:rgba(15,23,42,0.78);color:#fff;font-size:12.5px;font-weight:600;text-align:center;backdrop-filter:blur(6px);">Kamera wird gestartet...</div>
            </div>
            <div style="display:flex;justify-content:center;gap:12px;margin-top:12px;">
              <button type="button" class="btn btn-primary" id="liveShutterBtn" style="padding:12px 24px;border-radius:999px;">📸 Manuell aufnehmen</button>
            </div>
          </div>

          <div id="liveReviewWrap" style="display:none;">
            <div style="border-radius:12px;overflow:hidden;border:1px solid var(--border);background:#0f172a;text-align:center;">
              <canvas id="liveScanResultCanvas" style="max-width:100%;max-height:58vh;display:block;margin:0 auto;touch-action:none;"></canvas>
            </div>
            <div class="form-grid" style="margin-top:10px;">
              <div class="field">
                <label>Farbmodus</label>
                <select id="liveColorMode">
                  <option value="bw">Schwarz-Weiß (Dokument)</option>
                  <option value="gray">Graustufen</option>
                  <option value="color">Originalfarbe</option>
                </select>
              </div>
              <div class="field" style="display:flex;align-items:flex-end;gap:8px;">
                <button type="button" class="btn btn-secondary" id="liveEditCornersBtn" style="flex:1;">📐 Ecken</button>
                <button type="button" class="btn btn-secondary" id="liveRotateBtn" style="flex:1;">↻ Drehen</button>
              </div>
            </div>
            <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:12px;">
              <button type="button" class="btn btn-primary" id="liveAcceptBtn" style="flex:1;">✅ Scan übernehmen (+ Seite)</button>
              <button type="button" class="btn btn-secondary" id="liveRetakeBtn">🔄 Erneut</button>
            </div>
          </div>

          <div id="liveScanPages" style="display:flex;gap:10px;flex-wrap:wrap;margin-top:14px;"></div>
          <div id="liveScanExportBtns" style="display:none;gap:10px;flex-wrap:wrap;margin-top:12px;">
            <button type="button" class="btn btn-primary" id="liveScanPrintBtn">🖨️ Direkt drucken</button>
            <button type="button" class="btn btn-secondary" id="liveScanDlBtn">⬇️ Als PDF speichern</button>
          </div>
        </div>

        <div class="card">
          <div class="card-head"><div class="card-title">📁 Alternative: Foto / Datei hochladen</div></div>
          <label class="file-btn" for="scanInput">
            <span>📷 Foto auswählen oder Kamera-App öffnen</span>
            <small id="scanFname">Automatische Dokumentenerkennung, Schatten-Entfernung & Zuschnitt</small>
          </label>
          <input id="scanInput" type="file" accept="image/*,.pdf" capture="environment" multiple>
          <div class="opts">
            <label><input type="checkbox" id="scanCrop" checked> <span>Dokument automatisch erkennen & zuschneiden</span></label>
            <label><input type="checkbox" id="scanEnhance" checked> <span>Schatten entfernen & Kontrast schärfen</span></label>
            <label><input type="checkbox" id="scanBw" checked> <span>Sauberer S/W-Dokumentmodus</span></label>
          </div>
        </div>
        <div class="card preview-box" id="scanPrevCard" style="display:none">
          <div class="card-head"><div class="card-title">Vorschau (Upload)</div><span id="scanPageCount"></span></div>
          <img id="scanPrevImg" alt="Scan preview">
        </div>
        <div style="display:flex;gap:10px;flex-wrap:wrap;">
          <button class="btn btn-primary" id="scanPrintBtn" disabled>🖨️ Scan drucken</button>
          <button class="btn btn-secondary" id="scanDlBtn" disabled>⬇️ Als PDF speichern</button>
        </div>
      </section>

      <!-- 4. QUEUE -->
      <section class="view" id="view-queue">
        <div class="card">
          <div class="card-head"><div class="card-title">⏳ Aktive CUPS-Warteschlange & Aufträge</div><button class="mini-btn" id="refreshQueueBtn">↻ Aktualisieren</button></div>
          <div id="queueList"></div>
        </div>
      </section>

      <!-- 5. HISTORY -->
      <section class="view" id="view-history">
        <div class="card">
          <div class="card-head">
            <div class="card-title">🕒 Druckhistorie</div>
            <div style="display:flex;gap:8px;flex-wrap:wrap;">
              <select id="histFilterStatus" style="width:auto;"><option value="">Alle Status</option><option value="completed">Erfolgreich</option><option value="failed">Fehlgeschlagen</option><option value="cancelled">Abgebrochen</option></select>
              <button class="mini-btn" id="refreshHistBtn">↻ Aktualisieren</button>
            </div>
          </div>
          <div id="histList"></div>
        </div>
      </section>

      <!-- 6. PROFILES -->
      <section class="view" id="view-profiles">
        <div class="card">
          <div class="card-head"><div class="card-title">📋 Gespeicherte Druckprofile</div></div>
          <div id="profilesList"></div>
        </div>
      </section>

      <!-- 7. PRINTERS -->
      <section class="view" id="view-printers">
        <div class="card">
          <div class="card-head"><div class="card-title">⚙️ Gespeicherte Drucker</div><button class="mini-btn" id="discoverBtn">🔍 Im LAN suchen</button></div>
          <div id="printerList"></div>
          <div id="discoverList"></div>
        </div>
        <div class="card">
          <div class="card-head"><div class="card-title">➕ Neuen Drucker hinzufügen</div></div>
          <div class="form-grid" style="margin-top:0;">
            <div class="field"><label>Name</label><input type="text" id="newPrinterName" placeholder="z. B. Epson EcoTank / Zebra"></div>
            <div class="field"><label>Druckertyp</label><select id="newPrinterType"><option value="standard">Standard (A4 Tinte/Laser)</option><option value="thermal">Thermodrucker (Etiketten)</option></select></div>
            <div class="field" style="grid-column: span 2;"><label>IP-Adresse oder IPP/IPPS-URL</label><input type="text" id="newPrinterUri" placeholder="192.168.1.50 oder ipp://192.168.1.50:631/ipp/print"></div>
          </div>
          <div style="margin-top:12px;"><button class="btn btn-primary" id="addPrinterBtn">➕ Drucker speichern</button></div>
        </div>
      </section>

      <!-- 8. STATS -->
      <section class="view" id="view-stats">
        <div class="kpi-grid">
          <div class="kpi blue"><div class="kpi-icon">🏷️</div><div><div class="kpi-val" id="stLabels">0</div><div class="kpi-lbl">Etiketten gedruckt</div></div></div>
          <div class="kpi green"><div class="kpi-icon">📄</div><div><div class="kpi-val" id="stSheets">0</div><div class="kpi-lbl">A4-Bögen genutzt</div></div></div>
          <div class="kpi purple"><div class="kpi-icon">♻️</div><div><div class="kpi-val" id="stSaved">0</div><div class="kpi-lbl">Blätter gespart</div></div></div>
          <div class="kpi amber"><div class="kpi-icon">✅</div><div><div class="kpi-val" id="stRate">—</div><div class="kpi-lbl">Erfolgsrate</div><div class="kpi-sub" id="stJobsSub">0 / 0 Jobs</div></div></div>
        </div>
        <div class="dash-grid">
          <div class="card">
            <div class="card-head"><div class="card-title">📊 Aufträge pro Monat</div></div>
            <div class="bars" id="statsMonthBars"></div>
          </div>
          <div class="card">
            <div class="card-head"><div class="card-title">🖨️ Nutzung pro Drucker</div></div>
            <div id="statsPrinterBox"></div>
          </div>
        </div>
        <div class="card">
          <div class="card-head"><div class="card-title">📅 Jahresübersicht</div></div>
          <div id="statsYearBox"></div>
        </div>
      </section>

      <!-- 9. HOME ASSISTANT -->
      <section class="view" id="view-ha">
        <div class="card">
          <div class="card-head"><div class="card-title">🔗 Home Assistant per Klick verbinden</div></div>
          <div class="form-grid" style="margin-top:0;">
            <div class="field"><label>Home-Assistant-URL</label><input type="text" id="haUrlInput" placeholder="https://ha.bilolab.duckdns.org"></div>
            <div class="field"><label>Long-Lived Access Token</label><input type="password" id="haTokenInput" placeholder="Token einfügen (leer lassen = gespeicherten behalten)"></div>
          </div>
          <div class="opts">
            <label><input type="checkbox" id="haAutoSync"> <span>Status nach jedem Druckauftrag automatisch an Home Assistant senden</span></label>
            <label><input type="checkbox" id="haNotifyErr"> <span>Benachrichtigung in Home Assistant bei Druckfehler auslösen</span></label>
          </div>
          <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:12px;">
            <button class="btn btn-primary" id="haConnectBtn">🔗 Verbinden & Sensoren anlegen</button>
            <button class="btn btn-secondary" id="refreshHaBtn">↻ Status-JSON testen</button>
          </div>
          <div id="haConnectResult" style="margin-top:10px;font-size:12.5px;color:var(--muted);"></div>
        </div>
        <div class="card">
          <div class="card-head"><div class="card-title">🏡 Live-Status (<code>/api/ha/status</code>) & YAML-Alternative</div></div>
          <pre id="haJsonBox">Lade...</pre>
          <div class="card-title" style="margin-top:14px;margin-bottom:8px;">configuration.yaml Beispiel (Pull)</div>
          <pre id="haYamlBox">{% raw %}rest:
  - resource: http://&lt;DEINE-IP&gt;:8095/api/ha/status
    scan_interval: 30
    sensor:
      - name: "PrintHub Online Drucker"
        value_template: "{{ value_json.online_printers }}"
      - name: "PrintHub Warteschlange"
        value_template: "{{ value_json.queue_length }}"
      - name: "PrintHub Blätter gespart"
        value_template: "{{ value_json.stats.labels_saved }}"{% endraw %}</pre>
        </div>
      </section>

      <!-- 10. SETTINGS -->
      <section class="view" id="view-settings">
        <div class="card">
          <div class="card-head"><div class="card-title">🎨 Darstellung & Sprache</div></div>
          <div class="form-grid" style="margin-top:0;">
            <div class="field"><label>Design</label><select id="settingsTheme"><option value="light">Hell (Light)</option><option value="dark">Dunkel (Dark)</option></select></div>
            <div class="field"><label>Sprache</label><select id="settingsLang"><option value="de">Deutsch</option><option value="en">English</option></select></div>
          </div>
        </div>

        <div class="card">
          <div class="card-head"><div class="card-title">🔐 Login & Passwort</div><div id="authBadge" style="font-size:12px;color:var(--muted);"></div></div>
          <div class="opts" style="margin-top:0;margin-bottom:10px;">
            <label><input type="checkbox" id="setAuthEnabled"> <span>Login-Schutz für Weboberfläche aktivieren</span></label>
          </div>
          <div class="form-grid" style="margin-top:0;">
            <div class="field"><label>Benutzername</label><input type="text" id="setUsername" value="admin"></div>
            <div class="field"><label>Session-Dauer (Stunden)</label><input type="number" id="setSessionHours" min="1" max="720" value="24"></div>
            <div class="field"><label>Aktuelles Passwort (falls Login aktiv)</label><input type="password" id="setCurPw" placeholder="Nur bei Passwort-Änderung"></div>
            <div class="field"><label>Neues Passwort (mind. 6 Zeichen)</label><input type="password" id="setNewPw" placeholder="Leer lassen = unverändert"></div>
          </div>
          <div id="authBox" style="margin-top:10px;font-size:12.5px;color:var(--muted);"></div>
        </div>

        <div class="card">
          <div class="card-head"><div class="card-title">🔑 API-Token (Bearer / X-API-Key)</div></div>
          <div id="tokenStatusText" style="font-size:13px;color:var(--muted);margin-bottom:10px;">Kein UI-Token erstellt.</div>
          <div id="newTokenBox" style="display:none;padding:10px 12px;border-radius:10px;background:var(--accent-soft);margin-bottom:10px;font-size:12.5px;">
            <b>Neuer Token (wird nur einmal angezeigt):</b><br>
            <code id="newTokenVal" style="word-break:break-all;"></code>
            <button class="mini-btn" id="copyTokenBtn" style="margin-left:8px;">📋 Kopieren</button>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            <button class="btn btn-primary" id="genTokenBtn">🔑 Neuen API-Token generieren</button>
            <button class="btn btn-secondary" id="revTokenBtn">🚫 Token widerrufen</button>
          </div>
        </div>

        <div class="card">
          <div class="card-head"><div class="card-title">🛡️ Anfrage-Limits, Netzwerk & Upload-Schutz</div></div>
          <div class="form-grid" style="margin-top:0;">
            <div class="field"><label>Anfrage-Limit pro IP (Req/Min, 0 = aus)</label><input type="number" id="setRpm" min="0" max="2000" value="120"></div>
            <div class="field"><label>Max. Login-Fehlversuche (5 Min)</label><input type="number" id="setLoginMax" min="3" max="50" value="10"></div>
            <div class="field"><label>Max. PDF-Seitenanzahl</label><input type="number" id="setMaxPages" min="1" max="1000" value="100"></div>
            <div class="field"><label>Max. Kopien pro Auftrag</label><input type="number" id="setMaxCopies" min="1" max="100" value="20"></div>
            <div class="field" style="grid-column: span 2;">
              <label>Erlaubte Subnetze (CIDR, kommagetrennt, leer = alle)</label>
              <div style="display:flex;gap:8px;">
                <input type="text" id="setSubnets" placeholder="z. B. 192.168.0.0/16,10.0.0.0/8,127.0.0.0/8">
                <button class="mini-btn" id="lanPresetBtn" type="button">Nur LAN</button>
              </div>
            </div>
          </div>
          <div class="opts">
            <label><input type="checkbox" id="setTrustProxy"> <span>Reverse-Proxy-Header (<code>X-Forwarded-For</code>) vertrauen</span></label>
          </div>
          <div style="margin-top:14px;">
            <button class="btn btn-primary" id="saveSettingsBtn">💾 Einstellungen speichern</button>
          </div>
        </div>

        <div class="card">
          <div class="card-head"><div class="card-title">💾 Backup & Wartung</div></div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            <a class="btn btn-secondary" href="/api/backup/export" style="text-decoration:none;">⬇️ Backup exportieren (JSON)</a>
            <label class="btn btn-secondary" for="backupImportFile" style="margin:0;">⬆️ Backup importieren</label>
            <input type="file" id="backupImportFile" accept=".json">
            <button class="btn btn-secondary" id="cleanupHistBtn">🧹 Verlaufs-PDFs auf 20 kürzen</button>
          </div>
        </div>
      </section>

      <!-- 11. ABOUT -->
      <section class="view" id="view-about">
        <div class="card">
          <div class="card-head"><div class="card-title">ℹ️ Über PrintHub</div></div>
          <p style="font-size:14px;line-height:1.6;margin-top:0;">
            <b>PrintHub</b> ist eine vollständig lokal laufende, selbst gehostete Druckzentrale für Dokumente, Versandetiketten, Thermodrucker und Smartphone-Scans (IPP / AirPrint / CUPS).
          </p>
          <div id="aboutInfo" style="font-size:13px;color:var(--muted);"></div>
        </div>
      </section>
    </div>
  </main>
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

const LAYOUT_META = {
  "2x2": { cols: 2, count: 4, dim: "210 × 297 mm" },
  "1x2": { cols: 1, count: 2, dim: "210 × 297 mm" },
  "2x4": { cols: 2, count: 8, dim: "210 × 297 mm" },
  "1x1_a4": { cols: 1, count: 1, dim: "210 × 297 mm" },
  "1x1_a5": { cols: 1, count: 1, dim: "148 × 210 mm" },
  "1x1_a6": { cols: 1, count: 1, dim: "105 × 148 mm" },
  "1x1_a7": { cols: 1, count: 1, dim: "74 × 105 mm" },
  "100x150": { cols: 1, count: 1, dim: "100 × 150 mm" },
  "100x100": { cols: 1, count: 1, dim: "100 × 100 mm" },
  "102x152": { cols: 1, count: 1, dim: "102 × 152 mm" },
  "80x100": { cols: 1, count: 1, dim: "80 × 100 mm" },
  "custom": { cols: 1, count: 1, dim: "Custom mm" }
};

let lang = localStorage.getItem("ph_lang") || "de";
let theme = localStorage.getItem("ph_theme") || "light";
let currentLayout = localStorage.getItem("ph_layout") || "2x2";
if (!LAYOUT_META[currentLayout]) currentLayout = "2x2";
let usedSlots = [], items = [], scanFiles = [], docFile = null, prevTimer = null;
let lastAnalyze = null;

function applyTheme(th) {
  theme = th === "dark" ? "dark" : "light";
  document.documentElement.setAttribute("data-theme", theme);
  localStorage.setItem("ph_theme", theme);
  document.getElementById("themeBtn").textContent = theme === "dark" ? "☀️" : "🌙";
  document.getElementById("settingsTheme").value = theme;
}
applyTheme(theme);
document.getElementById("themeBtn").onclick = () => applyTheme(theme === "dark" ? "light" : "dark");
document.getElementById("settingsTheme").onchange = (e) => applyTheme(e.target.value);

document.getElementById("langBtn").textContent = lang.toUpperCase();
document.getElementById("settingsLang").value = lang;
document.getElementById("langBtn").onclick = () => {
  lang = lang === "de" ? "en" : "de";
  localStorage.setItem("ph_lang", lang);
  document.getElementById("langBtn").textContent = lang.toUpperCase();
  document.getElementById("settingsLang").value = lang;
};
document.getElementById("settingsLang").onchange = (e) => {
  lang = e.target.value; localStorage.setItem("ph_lang", lang);
  document.getElementById("langBtn").textContent = lang.toUpperCase();
};

function toast(msg, ok = true) {
  const el = document.getElementById("toast");
  el.textContent = msg; el.className = "toast " + (ok ? "ok" : "err");
  clearTimeout(el._t);
  el._t = setTimeout(() => { el.className = "toast"; }, 4200);
}

// Sidebar & Navigation
const sidebar = document.getElementById("sidebar");
const sbBackdrop = document.getElementById("sbBackdrop");
function closeMenu() { sidebar.classList.remove("open"); sbBackdrop.classList.remove("open"); }
document.getElementById("menuBtn").onclick = () => { sidebar.classList.toggle("open"); sbBackdrop.classList.toggle("open"); };
sbBackdrop.onclick = closeMenu;

const VIEW_TITLES = {
  dashboard: ["Willkommen bei PrintHub!", "Deine zentrale Drucklösung – lokal, sicher und flexibel."],
  print: ["Drucken", "Versandetiketten, Thermodruck und A4-Dokumente."],
  scan: ["Dokument scannen", "Live-Kantenerkennung, Perspektivkorrektur & Multi-Seiten-PDF."],
  queue: ["Druckwarteschlange", "Aktive CUPS-Aufträge und laufende Jobs."],
  history: ["Druckhistorie", "Vergangene Druckaufträge, Downloads & Wiederholen."],
  profiles: ["Druckprofile", "Gespeicherte Vorlagen für Etiketten und Dokumente."],
  printers: ["Drucker verwalten", "Netzwerkdrucker suchen, hinzufügen und konfigurieren."],
  stats: ["Statistiken", "Erfasste Druckaufträge, Blätter und Einsparungen."],
  ha: ["Home Assistant", "REST-Status-API für Sensoren und Automationen."],
  settings: ["Einstellungen", "Design, Sprache und Sicherheit."],
  about: ["Über PrintHub", "Systeminformationen und Projektübersicht."]
};

function showView(v, sub) {
  document.querySelectorAll(".nav-item").forEach(b => b.classList.toggle("active", b.dataset.view === v));
  document.querySelectorAll(".view").forEach(s => s.classList.toggle("active", s.id === "view-" + v));
  const [t, s] = VIEW_TITLES[v] || ["PrintHub", ""];
  document.getElementById("pageTitle").textContent = t;
  document.getElementById("pageSub").textContent = s;
  closeMenu();
  if (v === "scan") window.PrintHubScanner?.start();
  else window.PrintHubScanner?.stop();
  if (v === "print" && sub === "doc") switchPrintSub("doc");
  if (v === "print" && sub === "labels") switchPrintSub("labels");
  if (v === "queue" || v === "history" || v === "dashboard") loadDashboardAndJobs();
  if (v === "profiles") loadProfiles();
  if (v === "printers") loadPrinters();
  if (v === "stats") loadStatsView();
  if (v === "ha") loadHaStatus();
}
document.querySelectorAll(".nav-item").forEach(b => b.onclick = () => showView(b.dataset.view));
document.querySelectorAll("[data-nav]").forEach(b => b.onclick = () => showView(b.dataset.nav, b.dataset.sub));

function switchPrintSub(which) {
  document.getElementById("subLabelsBtn").classList.toggle("active", which === "labels");
  document.getElementById("subDocBtn").classList.toggle("active", which === "doc");
  document.getElementById("panelLabels").style.display = which === "labels" ? "block" : "none";
  document.getElementById("panelDoc").style.display = which === "doc" ? "block" : "none";
}
document.getElementById("subLabelsBtn").onclick = () => switchPrintSub("labels");
document.getElementById("subDocBtn").onclick = () => switchPrintSub("doc");

// Dashboard + Jobs + Printers Status
async function loadDashboardAndJobs() {
  try {
    const [haRes, jobsRes] = await Promise.all([fetch("/api/ha/status"), fetch("/jobs")]);
    const ha = await haRes.json();
    const jb = await jobsRes.json();

    const totalP = ha.total_printers || 0;
    const onlineP = ha.online_printers || 0;
    document.getElementById("kpiPrinters").textContent = String(totalP);
    document.getElementById("kpiPrintersSub").textContent = totalP ? (onlineP + " online") : "Kein Drucker";

    const st = ha.stats || {};
    const comp = st.jobs_completed || 0;
    const fail = st.jobs_failed || 0;
    const totJ = comp + fail;
    document.getElementById("kpiJobs").textContent = String(totJ);
    document.getElementById("kpiJobsSub").textContent = comp + " erfolgreich";
    document.getElementById("kpiSaved").textContent = String(st.labels_saved || 0);
    document.getElementById("kpiLabelsSub").textContent = (st.labels_printed || 0) + " Etiketten";
    document.getElementById("kpiRate").textContent = totJ ? Math.round((comp / totJ) * 100) + "%" : "—";
    document.getElementById("kpiRateSub").textContent = fail + " fehlgeschlagen";

    const ap = ha.active_printer;
    document.getElementById("activePrinterChip").textContent = ap ? ((ap.online ? "🟢 " : "🔴 ") + ap.name) : "🖨️ Kein Drucker";
    const qb = document.getElementById("queueBadge");
    const qLen = (jb.queue || []).length;
    qb.textContent = String(qLen);
    qb.style.display = qLen > 0 ? "inline-block" : "none";

    // Dash Printer cards
    const dp = document.getElementById("dashPrinters");
    dp.innerHTML = "";
    const printers = ha.printers || [];
    if (!printers.length) {
      dp.innerHTML = '<div style="color:var(--muted);font-size:13px;">Noch kein Drucker eingerichtet.</div>';
    } else {
      printers.forEach(p => {
        const card = document.createElement("div"); card.className = "p-card";
        const top = document.createElement("div"); top.className = "p-top";
        top.innerHTML = `<div><div class="p-name"></div><div class="p-type"></div></div><span class="dot ${p.online ? 'on' : 'off'}"></span>`;
        top.querySelector(".p-name").textContent = p.name;
        top.querySelector(".p-type").textContent = (p.type === "thermal" ? "Thermodrucker" : "Standard (IPP)") + " · " + (p.online ? "Online" : "Offline");
        card.appendChild(top);
        if (p.inks && p.inks.length) {
          const ir = document.createElement("div"); ir.className = "ink-row";
          p.inks.slice(0, 4).forEach(ink => {
            const it = document.createElement("div"); it.className = "ink-item";
            it.innerHTML = `<span></span><div class="ink-bar"><div class="ink-fill"></div></div>`;
            it.querySelector("span").textContent = ink.name + " " + ink.level + "%";
            const fill = it.querySelector(".ink-fill");
            fill.style.width = ink.level + "%"; fill.style.background = ink.color;
            ir.appendChild(it);
          });
          card.appendChild(ir);
        } else {
          const na = document.createElement("div"); na.style.cssText = "font-size:11.5px;color:var(--muted);";
          na.textContent = "Tinten-/Papierstatus: Nicht verfügbar";
          card.appendChild(na);
        }
        const det = document.createElement("button"); det.className = "mini-btn"; det.textContent = "Verwalten →";
        det.onclick = () => showView("printers");
        card.appendChild(det);
        dp.appendChild(card);
      });
    }

    // Monthly chart
    renderBars("dashChart", st.by_month || {});

    // Dash queue & history
    renderJobRows("dashQueue", (jb.jobs || []).slice(0, 4), true);
    renderJobRows("dashHistory", (jb.jobs || []).slice(0, 4), false);
    renderJobRows("queueList", jb.jobs || [], true);

    const filterSt = document.getElementById("histFilterStatus").value;
    const filtered = filterSt ? (jb.jobs || []).filter(x => x.status === filterSt) : (jb.jobs || []);
    renderJobRows("histList", filtered, true);
  } catch {}
}

function renderBars(containerId, byMonth) {
  const box = document.getElementById(containerId);
  if (!box) return;
  box.innerHTML = "";
  const keys = Object.keys(byMonth).sort().slice(-7);
  if (!keys.length) {
    box.innerHTML = '<div style="color:var(--muted);font-size:13px;align-self:center;margin:auto;">Noch keine Monatsdaten erfasst.</div>';
    return;
  }
  const maxV = Math.max(1, ...keys.map(k => byMonth[k].jobs || 0));
  keys.forEach(k => {
    const col = document.createElement("div"); col.className = "bar-col";
    const v = byMonth[k].jobs || 0;
    const bar = document.createElement("div"); bar.className = "bar";
    bar.style.height = Math.max(8, Math.round((v / maxV) * 105)) + "px";
    bar.title = k + ": " + v + " Jobs";
    const lbl = document.createElement("div"); lbl.className = "bar-lbl"; lbl.textContent = k.slice(5) + " (" + v + ")";
    col.appendChild(bar); col.appendChild(lbl);
    box.appendChild(col);
  });
}

function renderJobRows(containerId, list, withActions) {
  const box = document.getElementById(containerId);
  if (!box) return;
  box.innerHTML = "";
  if (!list.length) {
    box.innerHTML = '<div style="color:var(--muted);font-size:13px;">Keine Druckaufträge vorhanden.</div>';
    return;
  }
  list.forEach(h => {
    const el = document.createElement("div"); el.className = "list-row";
    const meta = document.createElement("div"); meta.className = "list-meta";
    const ti = document.createElement("div"); ti.className = "list-title";
    const badge = h.status === "failed" ? "❌ " : (h.status === "cancelled" ? "🚫 " : "✅ ");
    ti.textContent = badge + h.title;
    const su = document.createElement("div"); su.className = "list-sub";
    su.textContent = h.time + " · " + h.mode + (h.printer_name ? " · " + h.printer_name : "");
    meta.appendChild(ti); meta.appendChild(su);
    el.appendChild(meta);
    if (withActions) {
      const btns = document.createElement("div"); btns.style.cssText = "display:flex;gap:6px;";
      const rb = document.createElement("button"); rb.className = "mini-btn";
      rb.textContent = h.status === "failed" ? "🔁 Retry" : "🖨️";
      rb.onclick = () => retryJob(h.id);
      const dl = document.createElement("a"); dl.className = "mini-btn"; dl.style.textDecoration = "none";
      dl.href = "/history/download/" + encodeURIComponent(h.id); dl.textContent = "⬇️";
      btns.appendChild(rb); btns.appendChild(dl);
      el.appendChild(btns);
    }
    box.appendChild(el);
  });
}

window.retryJob = async (id) => {
  const r = await fetch("/jobs/" + encodeURIComponent(id) + "/retry", { method: "POST" });
  const d = await r.json();
  toast(d.ok ? "✅ Erneut gedruckt" : ("❌ " + (d.error || "Fehler")), d.ok);
  loadDashboardAndJobs();
};

// Labels & Sheet Logic
const layoutSel = document.getElementById("layoutSel");
layoutSel.value = currentLayout;
document.getElementById("customFormatRow").style.display = currentLayout === "custom" ? "grid" : "none";
layoutSel.onchange = async () => {
  currentLayout = layoutSel.value; localStorage.setItem("ph_layout", currentLayout);
  document.getElementById("customFormatRow").style.display = currentLayout === "custom" ? "grid" : "none";
  await loadState();
  items.forEach(it => { it.slot = Math.min(it.slot, LAYOUT_META[currentLayout].count); });
  renderItems(); schedulePreview();
};
["customW", "customH", "marginMm", "labelColorMode", "contrast", "autocrop"].forEach(id => {
  document.getElementById(id).addEventListener("change", schedulePreview);
});
document.getElementById("scale").oninput = (e) => { document.getElementById("scaleVal").textContent = e.target.value + "%"; };
document.getElementById("scale").onchange = schedulePreview;

async function loadState() {
  const r = await fetch("/state?layout=" + encodeURIComponent(currentLayout));
  usedSlots = (await r.json()).used_slots || [];
  renderSheet();
}
function renderSheet() {
  const lm = LAYOUT_META[currentLayout];
  const grid = document.getElementById("sheetGrid");
  grid.style.gridTemplateColumns = `repeat(${lm.cols}, 1fr)`;
  grid.innerHTML = "";
  for (let s = 1; s <= lm.count; s++) {
    const b = document.createElement("button"); b.type = "button";
    const u = usedSlots.includes(s);
    b.className = "sheet-slot" + (u ? " used" : "");
    b.textContent = "Slot " + s + (u ? " (belegt)" : "");
    b.onclick = async () => {
      const r = await fetch("/state/toggle", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({slot: s, layout: currentLayout}) });
      usedSlots = (await r.json()).used_slots || [];
      renderSheet();
    };
    grid.appendChild(b);
  }
}
document.getElementById("resetSheetBtn").onclick = async () => {
  const r = await fetch("/state/reset", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({layout: currentLayout}) });
  usedSlots = (await r.json()).used_slots || [];
  renderSheet(); toast("🔄 Neuer Bogen bereit");
};

function nextFreeSlot(exclude = []) {
  const cnt = LAYOUT_META[currentLayout].count;
  for (let s = 1; s <= cnt; s++) if (!usedSlots.includes(s) && !exclude.includes(s)) return s;
  for (let s = 1; s <= cnt; s++) if (!exclude.includes(s)) return s;
  return 1;
}

async function addFiles(fileList) {
  for (const f of fileList) {
    let pages = 1;
    if (f.name.toLowerCase().endsWith(".pdf")) {
      const fd = new FormData(); fd.append("file", f);
      try { const r = await fetch("/pdf_info", { method: "POST", body: fd }); const d = await r.json(); if (d.ok) pages = d.pages || 1; } catch {}
    }
    const taken = items.map(x => x.slot);
    items.push({ file: f, name: f.name, pages, page: 1, slot: nextFreeSlot(taken), rot: "auto" });
  }
  if (fileList.length) {
    const fd = new FormData(); fd.append("file", fileList[0]);
    try {
      const r = await fetch("/analyze", { method: "POST", body: fd });
      const a = await r.json();
      if (a.ok) {
        lastAnalyze = a;
        document.getElementById("analyzeText").textContent =
          `🔍 Erkannt: ${a.carrier} · ${a.width_mm}×${a.height_mm} mm (${a.orientation})` + (a.thermal_ready ? " · Thermo-geeignet" : "");
        document.getElementById("analyzeBanner").style.display = "flex";
      }
    } catch {}
  }
  renderItems(); schedulePreview();
}
document.getElementById("fileInput").onchange = (e) => { addFiles(Array.from(e.target.files || [])); e.target.value = ""; };
document.getElementById("clearItemsBtn").onclick = () => { items = []; renderItems(); document.getElementById("prevCard").style.display = "none"; document.getElementById("analyzeBanner").style.display = "none"; };

document.getElementById("applyAnalyzeBtn").onclick = async () => {
  if (!lastAnalyze) return;
  if (lastAnalyze.detected_format && LAYOUT_META[lastAnalyze.detected_format]) {
    currentLayout = lastAnalyze.detected_format; layoutSel.value = currentLayout;
    await loadState();
  }
  if (lastAnalyze.recommended_printer) {
    await fetch("/printers/active", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({id: lastAnalyze.recommended_printer.id}) });
    loadDashboardAndJobs();
  }
  schedulePreview(); toast("✅ Empfehlung übernommen");
};

function renderItems() {
  const list = document.getElementById("itemList"); list.innerHTML = "";
  document.getElementById("clearRow").style.display = items.length ? "block" : "none";
  document.getElementById("printBtn").disabled = !items.length;
  document.getElementById("dlBtn").disabled = !items.length;
  const cnt = LAYOUT_META[currentLayout].count;
  items.forEach((it, idx) => {
    const row = document.createElement("div"); row.className = "list-row";
    const meta = document.createElement("div"); meta.className = "list-meta";
    meta.innerHTML = `<div class="list-title"></div><div class="list-sub">Slot ${it.slot}/${cnt} · Seite ${it.page}/${it.pages}</div>`;
    meta.querySelector(".list-title").textContent = it.name;
    const rm = document.createElement("button"); rm.className = "mini-btn"; rm.textContent = "✕";
    rm.onclick = () => { items.splice(idx, 1); renderItems(); schedulePreview(); };
    row.appendChild(meta); row.appendChild(rm); list.appendChild(row);
  });
}

function buildLabelForm() {
  const fd = new FormData();
  const meta = items.map((it, idx) => { fd.append("file_" + idx, it.file); return { idx, slot: it.slot, page: it.page, rot: it.rot, name: it.name }; });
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
  const r = await fetch("/preview", { method: "POST", body: buildLabelForm() });
  const d = await r.json();
  if (d.ok) {
    document.getElementById("prevImg").src = "data:image/png;base64," + d.preview;
    document.getElementById("prevDim").textContent = currentLayout === "custom"
      ? (document.getElementById("customW").value + "×" + document.getElementById("customH").value + " mm")
      : LAYOUT_META[currentLayout].dim;
    document.getElementById("prevCard").style.display = "block";
  }
}
document.getElementById("printBtn").onclick = async () => {
  const r = await fetch("/print", { method: "POST", body: buildLabelForm() });
  const d = await r.json();
  if (d.ok) { usedSlots = d.used_slots || usedSlots; renderSheet(); toast("✅ An Drucker gesendet"); loadDashboardAndJobs(); }
  else toast("❌ " + (d.error || "Fehler"), false);
};
document.getElementById("dlBtn").onclick = async () => {
  const r = await fetch("/download", { method: "POST", body: buildLabelForm() });
  if (!r.ok) return;
  const blob = await r.blob(); const u = URL.createObjectURL(blob);
  const a = document.createElement("a"); a.href = u; a.download = "printhub_labels.pdf"; a.click(); URL.revokeObjectURL(u);
};

// Document print
document.getElementById("docInput").onchange = async (e) => {
  docFile = e.target.files[0] || null;
  document.getElementById("docFname").textContent = docFile ? docFile.name : "Rechnungen, Verträge …";
  document.getElementById("docPrintBtn").disabled = !docFile;
  if (!docFile) { document.getElementById("docPrevCard").style.display = "none"; return; }
  const fd = new FormData(); fd.append("file", docFile);
  const r = await fetch("/doc_preview", { method: "POST", body: fd });
  const d = await r.json();
  if (d.ok) {
    document.getElementById("docPrevImg").src = "data:image/png;base64," + d.preview;
    document.getElementById("docPageCount").textContent = d.pages + "×";
    document.getElementById("docPrevCard").style.display = "block";
  }
};
document.getElementById("docPrintBtn").onclick = async () => {
  if (!docFile) return;
  const fd = new FormData(); fd.append("file", docFile);
  fd.append("duplex", document.getElementById("docDuplex").value);
  fd.append("copies", document.getElementById("docCopies").value || "1");
  fd.append("pages", document.getElementById("docPages").value.trim());
  fd.append("bw", document.getElementById("docColorMode").value === "bw" ? "1" : "0");
  const r = await fetch("/doc_print", { method: "POST", body: fd });
  const d = await r.json();
  toast(d.ok ? "✅ Dokument gedruckt" : ("❌ " + (d.error || "Fehler")), d.ok);
  loadDashboardAndJobs();
};

// Scanner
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
    document.getElementById("scanPageCount").textContent = d.pages + " Seite(n)";
    document.getElementById("scanPrevCard").style.display = "block";
  }
}
document.getElementById("scanInput").onchange = (e) => {
  scanFiles = Array.from(e.target.files || []);
  document.getElementById("scanFname").textContent = scanFiles.length ? (scanFiles.length + " Seite(n) gewählt") : "Automatische Dokumentenerkennung";
  document.getElementById("scanPrintBtn").disabled = !scanFiles.length;
  document.getElementById("scanDlBtn").disabled = !scanFiles.length;
  if (scanFiles.length) updateScanPreview();
};
["scanCrop","scanEnhance","scanBw"].forEach(id => document.getElementById(id).onchange = updateScanPreview);
document.getElementById("scanDlBtn").onclick = async () => {
  const r = await fetch("/scan/process", { method: "POST", body: buildScanForm("download") });
  if (!r.ok) return;
  const blob = await r.blob(); const u = URL.createObjectURL(blob);
  const a = document.createElement("a"); a.href = u; a.download = "printhub_scan.pdf"; a.click(); URL.revokeObjectURL(u);
};
document.getElementById("scanPrintBtn").onclick = async () => {
  const r = await fetch("/scan/process", { method: "POST", body: buildScanForm("print") });
  const d = await r.json();
  toast(d.ok ? "✅ Scan gedruckt" : ("❌ " + (d.error || "Fehler")), d.ok);
  loadDashboardAndJobs();
};

// Profiles
async function loadProfiles() {
  const r = await fetch("/profiles");
  const list = (await r.json()).profiles || [];
  const sel = document.getElementById("profileSel");
  sel.innerHTML = '<option value="">— Profil wählen —</option>';
  const box = document.getElementById("profilesList"); box.innerHTML = "";
  list.forEach(p => {
    const o = document.createElement("option"); o.value = p.id; o.textContent = p.name; o.dataset.prof = JSON.stringify(p); sel.appendChild(o);
    const row = document.createElement("div"); row.className = "list-row";
    row.innerHTML = `<div class="list-meta"><div class="list-title"></div><div class="list-sub"></div></div>`;
    row.querySelector(".list-title").textContent = p.name;
    row.querySelector(".list-sub").textContent = `${p.layout} · Rand ${p.margin_mm ?? 4} mm · ${p.bw ? 'S/W' : 'Farbe'}`;
    if (!p.builtin) {
      const del = document.createElement("button"); del.className = "mini-btn"; del.textContent = "🗑️";
      del.onclick = async () => { await fetch("/profiles/" + encodeURIComponent(p.id), { method: "DELETE" }); loadProfiles(); };
      row.appendChild(del);
    }
    box.appendChild(row);
  });
}
document.getElementById("profileSel").onchange = async (e) => {
  const opt = e.target.selectedOptions[0]; if (!opt || !opt.dataset.prof) return;
  const p = JSON.parse(opt.dataset.prof);
  if (p.layout && LAYOUT_META[p.layout]) { currentLayout = p.layout; layoutSel.value = currentLayout; }
  if (p.margin_mm !== undefined) document.getElementById("marginMm").value = p.margin_mm;
  if (p.scale) { document.getElementById("scale").value = p.scale; document.getElementById("scaleVal").textContent = p.scale + "%"; }
  document.getElementById("labelColorMode").value = p.bw ? "bw" : "color";
  await loadState(); schedulePreview(); toast("✅ Profil: " + p.name);
};
document.getElementById("saveProfileBtn").onclick = async () => {
  const name = prompt("Name für das Druckprofil:"); if (!name) return;
  const r = await fetch("/profiles", {
    method: "POST", headers: {"Content-Type":"application/json"},
    body: JSON.stringify({ name, layout: currentLayout, margin_mm: parseFloat(document.getElementById("marginMm").value || "4"), bw: document.getElementById("labelColorMode").value === "bw" })
  });
  if ((await r.json()).ok) { loadProfiles(); toast("✅ Profil gespeichert"); }
};

// Printers
async function loadPrinters() {
  const r = await fetch("/printers");
  const d = await r.json();
  const box = document.getElementById("printerList"); box.innerHTML = "";
  (d.printers || []).forEach(p => {
    const row = document.createElement("div"); row.className = "list-row";
    row.innerHTML = `<div class="list-meta"><div class="list-title"></div><div class="list-sub"></div></div>`;
    row.querySelector(".list-title").textContent = (p.id === d.active_id ? "⭐ " : "") + p.name;
    row.querySelector(".list-sub").textContent = (p.type === "thermal" ? "Thermo · " : "Standard · ") + p.uri;
    const btns = document.createElement("div"); btns.style.cssText = "display:flex;gap:6px;";
    if (p.id !== d.active_id) {
      const sb = document.createElement("button"); sb.className = "mini-btn"; sb.textContent = "Aktiv";
      sb.onclick = async () => { await fetch("/printers/active", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({id: p.id}) }); loadPrinters(); loadDashboardAndJobs(); };
      btns.appendChild(sb);
    }
    const db = document.createElement("button"); db.className = "mini-btn"; db.textContent = "🗑️";
    db.onclick = async () => { await fetch("/printers/" + encodeURIComponent(p.id), { method: "DELETE" }); loadPrinters(); loadDashboardAndJobs(); };
    btns.appendChild(db);
    row.appendChild(btns); box.appendChild(row);
  });
}
document.getElementById("addPrinterBtn").onclick = async () => {
  const name = document.getElementById("newPrinterName").value.trim();
  const uri = document.getElementById("newPrinterUri").value.trim();
  const type = document.getElementById("newPrinterType").value;
  const r = await fetch("/printers", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({name, uri, type}) });
  const d = await r.json();
  if (d.ok) { document.getElementById("newPrinterName").value = ""; document.getElementById("newPrinterUri").value = ""; loadPrinters(); loadDashboardAndJobs(); toast("✅ Drucker gespeichert"); }
  else toast("❌ " + (d.error || "Fehler"), false);
};
document.getElementById("discoverBtn").onclick = async () => {
  const box = document.getElementById("discoverList"); box.innerHTML = '<div style="font-size:12px;color:var(--muted);margin-top:8px;">⏳ Suche läuft...</div>';
  const r = await fetch("/printers/discover");
  const found = (await r.json()).printers || [];
  box.innerHTML = "";
  if (!found.length) { box.innerHTML = '<div style="font-size:12px;color:var(--muted);margin-top:8px;">Keine Drucker gefunden.</div>'; return; }
  found.forEach(fp => {
    const row = document.createElement("div"); row.className = "list-row";
    row.innerHTML = `<div class="list-meta"><div class="list-title"></div><div class="list-sub"></div></div>`;
    row.querySelector(".list-title").textContent = fp.name; row.querySelector(".list-sub").textContent = fp.uri;
    const ab = document.createElement("button"); ab.className = "mini-btn"; ab.textContent = "➕";
    ab.onclick = () => { document.getElementById("newPrinterName").value = fp.name; document.getElementById("newPrinterUri").value = fp.uri; };
    row.appendChild(ab); box.appendChild(row);
  });
};

// Stats & HA & Info
async function loadStatsView() {
  const r = await fetch("/api/stats"); const s = (await r.json()).stats || {};
  const comp = s.jobs_completed || 0, fail = s.jobs_failed || 0, tot = comp + fail;
  document.getElementById("stLabels").textContent = String(s.labels_printed || 0);
  document.getElementById("stSheets").textContent = String(s.a4_sheets_used || 0);
  document.getElementById("stSaved").textContent = String(s.labels_saved || 0);
  document.getElementById("stRate").textContent = tot ? Math.round((comp / tot) * 100) + "%" : "—";
  document.getElementById("stJobsSub").textContent = comp + " OK · " + fail + " Fehler";

  renderBars("statsMonthBars", s.by_month || {});

  const pb = document.getElementById("statsPrinterBox"); pb.innerHTML = "";
  const printers = Object.entries(s.by_printer || {});
  if (!printers.length) {
    pb.innerHTML = '<div style="color:var(--muted);font-size:13px;">Noch keine Druckaufträge erfasst.</div>';
  } else {
    const maxP = Math.max(1, ...printers.map(([, v]) => v));
    printers.forEach(([name, cnt]) => {
      const row = document.createElement("div"); row.style.marginBottom = "10px";
      row.innerHTML = `<div style="display:flex;justify-content:space-between;font-size:13px;font-weight:600;"><span></span><span></span></div><div class="ink-bar" style="height:8px;"><div class="ink-fill" style="background:var(--accent);"></div></div>`;
      row.querySelectorAll("span")[0].textContent = name;
      row.querySelectorAll("span")[1].textContent = cnt + " Aufträge";
      row.querySelector(".ink-fill").style.width = Math.round((cnt / maxP) * 100) + "%";
      pb.appendChild(row);
    });
  }

  const yb = document.getElementById("statsYearBox"); yb.innerHTML = "";
  const years = Object.entries(s.by_year || {}).sort().reverse();
  if (!years.length) {
    yb.innerHTML = '<div style="color:var(--muted);font-size:13px;">Noch keine Jahresdaten erfasst.</div>';
  } else {
    years.forEach(([yr, y]) => {
      const row = document.createElement("div"); row.className = "list-row";
      row.innerHTML = `<div class="list-meta"><div class="list-title"></div><div class="list-sub"></div></div>`;
      row.querySelector(".list-title").textContent = yr;
      row.querySelector(".list-sub").textContent = `${y.jobs || 0} Aufträge · ${y.labels || 0} Etiketten · ${y.sheets || 0} A4-Bögen · ${y.saved || 0} gespart`;
      yb.appendChild(row);
    });
  }
}
async function loadHaStatus() {
  const r = await fetch("/api/ha/status"); const d = await r.json();
  document.getElementById("haJsonBox").textContent = JSON.stringify(d, null, 2);
}
document.getElementById("refreshHaBtn").onclick = loadHaStatus;
document.getElementById("refreshQueueBtn").onclick = loadDashboardAndJobs;
document.getElementById("refreshHistBtn").onclick = loadDashboardAndJobs;
document.getElementById("histFilterStatus").onchange = loadDashboardAndJobs;

async function loadSettingsUI() {
  try {
    const r = await fetch("/api/settings");
    const d = await r.json();
    if (!d.ok) return;
    const s = d.settings || {};
    document.getElementById("setAuthEnabled").checked = !!s.auth_enabled;
    document.getElementById("setUsername").value = s.username || "admin";
    document.getElementById("setSessionHours").value = s.session_hours || 24;
    document.getElementById("setRpm").value = s.rate_limit_rpm ?? 120;
    document.getElementById("setLoginMax").value = s.login_max_attempts ?? 10;
    document.getElementById("setMaxPages").value = s.max_pdf_pages ?? 100;
    document.getElementById("setMaxCopies").value = s.max_copies ?? 20;
    document.getElementById("setSubnets").value = s.allowed_subnets || "";
    document.getElementById("setTrustProxy").checked = !!s.trust_proxy;
    document.getElementById("tokenStatusText").textContent = s.api_token_set
      ? ("Aktiver API-Token vorhanden (" + (s.api_token_prefix || "ph_...") + ")")
      : "Kein UI-API-Token aktiv.";
    document.getElementById("haUrlInput").value = s.ha_url || "";
    document.getElementById("haAutoSync").checked = !!s.ha_auto_sync;
    document.getElementById("haNotifyErr").checked = !!s.ha_notify_errors;
    if (s.ha_token_set) document.getElementById("haConnectResult").textContent = "ℹ️ Home-Assistant-Token ist gespeichert.";
  } catch {}
}

document.getElementById("lanPresetBtn").onclick = () => {
  document.getElementById("setSubnets").value = "192.168.0.0/16,10.0.0.0/8,172.16.0.0/12,127.0.0.0/8";
};

document.getElementById("saveSettingsBtn").onclick = async () => {
  const payload = {
    auth_enabled: document.getElementById("setAuthEnabled").checked,
    username: document.getElementById("setUsername").value.trim(),
    session_hours: parseInt(document.getElementById("setSessionHours").value || "24", 10),
    current_password: document.getElementById("setCurPw").value,
    new_password: document.getElementById("setNewPw").value,
    rate_limit_rpm: parseInt(document.getElementById("setRpm").value || "120", 10),
    login_max_attempts: parseInt(document.getElementById("setLoginMax").value || "10", 10),
    max_pdf_pages: parseInt(document.getElementById("setMaxPages").value || "100", 10),
    max_copies: parseInt(document.getElementById("setMaxCopies").value || "20", 10),
    allowed_subnets: document.getElementById("setSubnets").value.trim(),
    trust_proxy: document.getElementById("setTrustProxy").checked,
  };
  const r = await fetch("/api/settings", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify(payload) });
  const d = await r.json();
  if (d.ok) {
    document.getElementById("setCurPw").value = "";
    document.getElementById("setNewPw").value = "";
    toast("✅ Einstellungen gespeichert");
    loadSettingsUI(); loadInfo();
  } else { toast("❌ " + (d.error || "Fehler"), false); }
};

document.getElementById("genTokenBtn").onclick = async () => {
  const r = await fetch("/api/settings/token", { method: "POST" });
  const d = await r.json();
  if (d.ok) {
    document.getElementById("newTokenVal").textContent = d.token;
    document.getElementById("newTokenBox").style.display = "block";
    loadSettingsUI(); toast("✅ Neuer API-Token erstellt");
  }
};
document.getElementById("copyTokenBtn").onclick = () => {
  navigator.clipboard?.writeText(document.getElementById("newTokenVal").textContent);
  toast("📋 Token kopiert");
};
document.getElementById("revTokenBtn").onclick = async () => {
  await fetch("/api/settings/token", { method: "DELETE" });
  document.getElementById("newTokenBox").style.display = "none";
  loadSettingsUI(); toast("🚫 Token widerrufen");
};

document.getElementById("haConnectBtn").onclick = async () => {
  const r = await fetch("/api/ha/connect", {
    method: "POST",
    headers: {"Content-Type":"application/json"},
    body: JSON.stringify({
      ha_url: document.getElementById("haUrlInput").value.trim(),
      ha_token: document.getElementById("haTokenInput").value.trim(),
      ha_auto_sync: document.getElementById("haAutoSync").checked,
      ha_notify_errors: document.getElementById("haNotifyErr").checked,
    })
  });
  const d = await r.json();
  const resEl = document.getElementById("haConnectResult");
  if (d.ok) {
    document.getElementById("haTokenInput").value = "";
    resEl.textContent = "✅ Verbunden! Übertragene Entitäten: " + (d.pushed || []).join(", ");
    toast("✅ Home Assistant verbunden!");
  } else {
    resEl.textContent = "❌ " + (d.error || "Verbindung fehlgeschlagen");
    toast("❌ " + (d.error || "Fehler"), false);
  }
};

document.getElementById("backupImportFile").onchange = async (e) => {
  const f = e.target.files[0]; if (!f) return;
  try {
    const txt = await f.text();
    const r = await fetch("/api/backup/import", { method: "POST", headers: {"Content-Type":"application/json"}, body: txt });
    const d = await r.json();
    toast(d.ok ? "✅ Backup wiederhergestellt" : ("❌ " + (d.error || "Fehler")), d.ok);
    loadPrinters(); loadProfiles(); loadState();
  } catch { toast("❌ Ungültige Backup-Datei", false); }
  e.target.value = "";
};

document.getElementById("cleanupHistBtn").onclick = async () => {
  const r = await fetch("/api/history/cleanup", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({keep: 20}) });
  const d = await r.json();
  toast(d.ok ? ("🧹 Bereinigt (" + d.removed_files + " PDFs entfernt)") : "Fehler", d.ok);
  loadDashboardAndJobs();
};

async function loadInfo() {
  try {
    const d = await (await fetch("/api/info")).json();
    document.getElementById("hostChip").textContent = "🖥️ " + (d.hostname || "localhost");
    document.getElementById("sbVersion").textContent = (d.version || "v1.0.0") + " · REVANOX";
    document.getElementById("aboutInfo").textContent = `Version: ${d.version} · Host: ${d.hostname} · Login-Schutz: ${d.auth_enabled ? "Aktiv" : "Deaktiviert"}`;
    document.getElementById("authBox").innerHTML = d.auth_enabled
      ? 'Login-Schutz ist <b>aktiv</b>. <form method="post" action="/auth/logout" style="display:inline;"><input type="hidden" name="_csrf" value="' + (document.querySelector('meta[name="csrf-token"]')?.content || '') + '"><button class="mini-btn" type="submit">Abmelden</button></form>'
      : 'Login-Schutz ist aktuell deaktiviert.';
  } catch {}
}

loadInfo();
loadSettingsUI();
loadProfiles();
loadState();
loadPrinters();
loadDashboardAndJobs();
</script>
<script src="/static/scanner-live.js"></script>
<script>window.PrintHubScanner?.init();</script>
</body>
</html>"""

LOGIN_HTML = """<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1">
<meta name="theme-color" content="#0f1b33">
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
    box-shadow: 0 20px 50px rgba(0,0,0,0.45);
  }
  h1 { margin: 0 0 6px; font-size: 22px; }
  p { margin: 0 0 20px; color: #94a3b8; font-size: 14px; }
  label { display: block; font-size: 13px; color: #cbd5e1; margin-bottom: 6px; }
  input {
    width: 100%; padding: 11px 13px; margin-bottom: 14px; border-radius: 10px; font-size: 15px;
    background: rgba(15,23,42,0.8); border: 1px solid rgba(255,255,255,0.14); color: #f8fafc;
  }
  button {
    width: 100%; padding: 12px; border: 0; border-radius: 12px; font-size: 15px; font-weight: 600;
    background: linear-gradient(135deg, #0284c7, #2563eb); color: #fff; cursor: pointer;
  }
  .err { margin-bottom: 14px; padding: 10px 12px; border-radius: 10px; font-size: 13px; background: rgba(239,68,68,0.16); color: #fecaca; }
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
