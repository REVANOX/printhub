HTML = """<!doctype html>
<html lang="de" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black">
<meta name="theme-color" content="#132544">
<meta name="csrf-token" content="{{ csrf_token }}">
<meta name="auth-enabled" content="{{ '1' if auth_enabled else '0' }}">
<link rel="manifest" href="/manifest.webmanifest">
<link rel="apple-touch-icon" href="/icon-192.png">
<link rel="icon" type="image/png" href="/icon-192.png">
<link rel="stylesheet" href="/static/dashboard.css">
<title>PrintHub – Smart Print Server</title>
</head>
<body>
<div class="sb-backdrop" id="sbBackdrop"></div>
<div class="app">
  <aside class="sidebar" id="sidebar">
    <div class="sb-brand">
      <div class="sb-logo" data-ico="printer" data-sz="22"></div>
      <div><h2>PrintHub</h2><small>Smart Print Server</small></div>
    </div>
    <nav class="sb-nav">
      <button class="nav-item active" data-view="dashboard"><span class="nav-left"><span data-ico="dashboard"></span><span>Dashboard</span></span></button>
      <button class="nav-item" data-view="print"><span class="nav-left"><span data-ico="printer"></span><span>Drucken</span></span></button>
      <button class="nav-item" data-view="scan"><span class="nav-left"><span data-ico="camera"></span><span>Dokument scannen</span></span></button>
      <button class="nav-item" data-view="docs"><span class="nav-left"><span data-ico="file"></span><span>Dokumente &amp; OCR</span></span></button>
      <button class="nav-item" data-view="queue"><span class="nav-left"><span data-ico="queue"></span><span>Druckwarteschlange</span></span><span class="nav-badge" id="queueBadge">0</span></button>
      <button class="nav-item" data-view="history"><span class="nav-left"><span data-ico="history"></span><span>Druckhistorie</span></span></button>
      <button class="nav-item" data-view="profiles"><span class="nav-left"><span data-ico="profiles"></span><span>Druckprofile</span></span></button>
      <button class="nav-item" data-view="printers"><span class="nav-left"><span data-ico="printer"></span><span>Drucker verwalten</span></span></button>
      <button class="nav-item" data-view="settings"><span class="nav-left"><span data-ico="settings"></span><span>Einstellungen</span></span></button>
      <div class="sb-sep"></div>
      <button class="nav-item" data-view="stats"><span class="nav-left"><span data-ico="stats"></span><span>Statistiken</span></span></button>
      <button class="nav-item" data-view="ha"><span class="nav-left"><span data-ico="ha"></span><span>Home Assistant</span></span></button>
      <button class="nav-item" data-view="about"><span class="nav-left"><span data-ico="info"></span><span>Über PrintHub</span></span></button>
    </nav>
    <div class="sb-foot">
      <div class="sb-pill" id="sbSysPill"><span class="sb-dot"></span><span id="sbSysText">Alle Systeme online</span></div>
      <div class="sb-meta">
        <div id="sbVersion">v1.2.0</div>
        <div>© 2026 REVANOX</div>
      </div>
    </div>
  </aside>

  <main class="main">
    <header class="topbar">
      <div class="topbar-left">
        <button class="menu-btn" id="menuBtn" data-ico="menu"></button>
        <div>
          <h1 id="pageTitle">Willkommen bei PrintHub!</h1>
          <div class="topbar-sub" id="pageSub">Deine zentrale Drucklösung – lokal, sicher und flexibel.</div>
        </div>
      </div>
      <div class="topbar-right">
        <span class="chip" id="hostChip"><span class="status-dot-sm"></span><span id="hostIpText">lokal</span></span>
        <button class="chip" id="langBtn"><span data-ico="globe" data-sz="15"></span><span id="langLbl">Deutsch</span></button>
        <div class="theme-pill">
          <button class="theme-opt active" id="themeLightBtn" data-ico="sun" data-sz="15" title="Light Mode"></button>
          <button class="theme-opt" id="themeDarkBtn" data-ico="moon" data-sz="15" title="Dark Mode"></button>
        </div>
      </div>
    </header>

    <div class="content">
      <!-- 1. DASHBOARD -->
      <section class="view active" id="view-dashboard">
        <div class="kpi-grid">
          <div class="kpi blue">
            <div class="kpi-icon" data-ico="printer" data-sz="24"></div>
            <div><div class="kpi-val" id="kpiPrinters">0</div><div class="kpi-lbl">Drucker</div><div class="kpi-sub" id="kpiPrintersSub">Keine Drucker</div></div>
          </div>
          <div class="kpi green">
            <div class="kpi-icon" data-ico="file" data-sz="24"></div>
            <div><div class="kpi-val" id="kpiJobs">0</div><div class="kpi-lbl">Druckaufträge</div><div class="kpi-sub" id="kpiJobsSub">0 erfolgreich</div></div>
          </div>
          <div class="kpi purple">
            <div class="kpi-icon" data-ico="leaf" data-sz="24"></div>
            <div><div class="kpi-val" id="kpiSaved">0</div><div class="kpi-lbl">Blätter gespart</div><div class="kpi-sub" id="kpiLabelsSub">0 Etiketten</div></div>
          </div>
          <div class="kpi amber">
            <div class="kpi-icon" data-ico="clock" data-sz="24"></div>
            <div><div class="kpi-val" id="kpiRate">—</div><div class="kpi-lbl">Erfolgsrate</div><div class="kpi-sub" id="kpiRateSub">0 fehlgeschlagen</div></div>
          </div>
        </div>

        <div class="dash-row">
          <div class="card">
            <div class="card-head">
              <div class="card-title"><span data-ico="printer" data-sz="18"></span><span>Drucker-Übersicht</span></div>
              <button class="link-btn" data-nav="printers">Alle anzeigen <span data-ico="arrow-right" data-sz="14"></span></button>
            </div>
            <div class="printer-cards" id="dashPrinters"></div>
          </div>

          <div class="card">
            <div class="card-head">
              <div class="card-title"><span data-ico="stats" data-sz="18"></span><span id="chartTitle">Druckstatistik (letzte 7 Tage)</span></div>
              <div class="seg-tabs" id="chartRangeTabs">
                <button class="seg-btn active" data-range="7d">7 Tage</button>
                <button class="seg-btn" data-range="30d">30 Tage</button>
                <button class="seg-btn" data-range="12m">12 Monate</button>
              </div>
            </div>
            <div class="chart-legend">
              <span><span class="leg-dot" style="background:#2563eb;"></span>Dokumente</span>
              <span><span class="leg-dot" style="background:#7c3aed;"></span>Etiketten</span>
            </div>
            <div class="dual-bars" id="dashChart"></div>
          </div>
        </div>

        <div class="dash-row">
          <div class="card">
            <div class="card-head">
              <div class="card-title"><span data-ico="printer" data-sz="18"></span><span>Druckwarteschlange</span><span class="nav-badge" id="dashQueueCount" style="display:inline-block;">0</span></div>
              <button class="link-btn" data-nav="queue">Alle anzeigen <span data-ico="arrow-right" data-sz="14"></span></button>
            </div>
            <div style="overflow-x:auto;">
              <table class="q-table">
                <thead><tr><th>Status</th><th>Dokument</th><th>Drucker</th><th>Zeit</th><th>Aktion</th></tr></thead>
                <tbody id="dashQueueBody"></tbody>
              </table>
            </div>
          </div>

          <div class="card">
            <div class="card-head">
              <div class="card-title"><span data-ico="history" data-sz="18"></span><span>Letzte Druckaufträge</span></div>
              <button class="link-btn" data-nav="history">Alle anzeigen <span data-ico="arrow-right" data-sz="14"></span></button>
            </div>
            <div id="dashHistory"></div>
          </div>
        </div>

        <div class="dash-row" style="margin-bottom:0;">
          <div class="card">
            <div class="card-head"><div class="card-title"><span data-ico="zap" data-sz="18"></span><span>Schnellaktionen</span></div></div>
            <div class="quick-grid">
              <button class="q-tile blue" data-nav="print" data-sub="doc"><span data-ico="upload" data-sz="24"></span><b>Dokument hochladen</b><small>Drag &amp; Drop oder klicken</small></button>
              <button class="q-tile green" data-nav="print" data-sub="labels"><span data-ico="barcode" data-sz="24"></span><b>Etikett-Layout</b><small>A6 / A5 / 100×150 mm</small></button>
              <button class="q-tile purple" data-nav="scan"><span data-ico="camera" data-sz="24"></span><b>Mit Kamera scannen</b><small>(Smartphone)</small></button>
              <button class="q-tile amber" data-nav="profiles"><span data-ico="settings" data-sz="24"></span><b>Druckprofile</b><small>verwalten</small></button>
            </div>
          </div>

          <div class="sys-ok-card" id="sysStatusCard">
            <div style="display:flex;align-items:center;gap:14px;">
              <div class="sys-ok-badge" data-ico="check" data-sz="22"></div>
              <div>
                <div style="font-size:16px;font-weight:800;" id="sysStatusTitle">Alles läuft einwandfrei!</div>
                <div style="font-size:13px;color:var(--muted);margin-top:3px;" id="sysStatusDesc">PrintHub ist bereit für den nächsten Druck.</div>
              </div>
            </div>
            <img src="/static/img/printer-ready.png" alt="PrintHub Ready">
          </div>
        </div>
      </section>

      <!-- 2. PRINT (LABELS + DOCS) -->
      <section class="view" id="view-print">
        <div class="subtabs">
          <button class="subtab active" id="subLabelsBtn">Versandetiketten</button>
          <button class="subtab" id="subDocBtn">A4-Dokument / Bild</button>
        </div>

        <div id="panelLabels">
          <div class="card card-gap">
            <div class="card-head">
              <div class="card-title">Format &amp; Druckprofil</div>
              <div style="display:flex;gap:8px;flex-wrap:wrap;">
                <select id="profileSel" style="width:auto;"><option value="">— Profil wählen —</option></select>
                <button class="mini-btn" id="saveProfileBtn">Profil speichern</button>
              </div>
            </div>
            <div class="form-grid" style="margin-top:0;margin-bottom:10px;">
              <div class="field" style="grid-column:1/-1;">
                <label>Drucker auswählen</label>
                <select id="labelPrinterSel"></select>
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
                <button class="mini-btn" id="resetSheetBtn">Neuer Bogen</button>
              </div>
              <div class="sheet-grid" id="sheetGrid"></div>
            </div>
          </div>

          <div class="card card-gap">
            <label class="file-btn" id="dropZone" for="fileInput">
              <span>Etiketten (PDF / Bild) wählen oder hierher ziehen</span>
              <small>Automatische Carrier- &amp; Formaterkennung (DHL, Hermes, DPD, UPS, Amazon, Vinted)</small>
            </label>
            <input id="fileInput" type="file" accept=".pdf,image/*" multiple>
            <div class="analyze-banner" id="analyzeBanner"><span id="analyzeText"></span><button class="mini-btn" id="applyAnalyzeBtn">Empfehlung übernehmen</button></div>
            <div id="itemList"></div>
            <div style="margin-top:8px;display:none;" id="clearRow"><button class="mini-btn" id="clearItemsBtn">Liste leeren</button></div>
            <div class="form-grid">
              <div class="field"><label>Farbmodus</label><select id="labelColorMode"><option value="bw">Schwarzweiß</option><option value="color">Farbe</option></select></div>
              <div class="field"><label>Skalierung (<span id="scaleVal">98%</span>)</label><input type="range" id="scale" min="60" max="100" value="98"></div>
            </div>
            <div class="opts">
              <label><input type="checkbox" id="contrast" checked> <span>Barcode-Kontrast schärfen</span></label>
              <label><input type="checkbox" id="autocrop" checked> <span>Weißen Rand automatisch abschneiden</span></label>
            </div>
          </div>

          <div class="card card-gap preview-box" id="prevCard" style="display:none">
            <div class="card-head"><div class="card-title">Vorschau</div><span id="prevDim" style="font-size:12px;color:var(--muted);"></span></div>
            <img id="prevImg" alt="Preview">
          </div>
          <div style="display:flex;gap:10px;flex-wrap:wrap;">
            <button class="btn btn-primary" id="printBtn" disabled>Etiketten drucken</button>
            <button class="btn btn-secondary" id="dlBtn" disabled>Fertiges PDF herunterladen</button>
          </div>
        </div>

        <div id="panelDoc" style="display:none;">
          <div class="card card-gap">
            <div class="form-grid" style="margin-top:0;margin-bottom:10px;">
              <div class="field" style="grid-column:1/-1;">
                <label>Drucker auswählen</label>
                <select id="docPrinterSel"></select>
              </div>
            </div>
            <label class="file-btn" for="docInput">
              <span>PDF oder Bild für Vollseite drucken</span>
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
          <div class="card card-gap preview-box" id="docPrevCard" style="display:none">
            <div class="card-head"><div class="card-title">Vorschau (Seite 1)</div><span id="docPageCount"></span></div>
            <img id="docPrevImg" alt="Doc preview">
          </div>
          <button class="btn btn-primary" id="docPrintBtn" disabled>Dokument drucken</button>
        </div>
      </section>

      <!-- 3. SMART DOCUMENT SCANNER (PHASE 1) -->
      <section class="view" id="view-scan">
        <div class="card card-gap">
          <div class="card-head">
            <div class="card-title"><span data-ico="camera" data-sz="18"></span><span>Smart Document Scanner</span></div>
            <span style="font-size:11.5px;color:var(--muted);">100 % lokal · OpenCV.js</span>
          </div>
          <div style="display:flex;gap:10px;flex-wrap:wrap;margin-bottom:12px;">
            <label for="scanCamInput" class="btn btn-primary" style="cursor:pointer;display:inline-flex;align-items:center;gap:8px;margin:0;">
              Foto aufnehmen (HD-Kamera)
            </label>
            <input id="scanCamInput" type="file" accept="image/*" capture="environment" style="display:none;">
            <label for="scanInput" class="btn btn-secondary" style="cursor:pointer;display:inline-flex;align-items:center;gap:8px;margin:0;">
              Aus Galerie / PDF wählen
            </label>
            <button type="button" class="btn btn-secondary" id="jscStartCamBtn">Live-Vorschau (BETA)</button>
          </div>
          <div id="jscCamWrap" style="display:none;margin-bottom:14px;">
            <div style="position:relative;border-radius:14px;overflow:hidden;background:#000;width:100%;aspect-ratio:3/4;max-height:68vh;margin:0 auto;">
              <video id="jscCamVideo" autoplay playsinline webkit-playsinline muted style="position:absolute;top:0;left:0;width:100%;height:100%;min-width:100%;min-height:100%;object-fit:cover;display:block;"></video>
              <canvas id="jscCamOverlay" style="position:absolute;top:0;left:0;width:100%;height:100%;pointer-events:none;"></canvas>
              <div id="jscCamStatus" style="position:absolute;left:10px;right:10px;top:10px;padding:8px 12px;border-radius:10px;background:rgba(15,23,42,0.82);color:#fff;font-size:12.5px;font-weight:600;text-align:center;">Initialisiere...</div>
            </div>
            <div style="display:flex;justify-content:center;gap:10px;margin-top:10px;flex-wrap:wrap;">
              <button type="button" class="btn btn-primary" id="jscHdPhotoBtn" style="border-radius:999px;padding:12px 24px;">HD-Foto aufnehmen</button>
              <button type="button" class="btn btn-secondary" id="jscStopCamBtn">Schließen</button>
            </div>
          </div>
          <input id="scanInput" type="file" accept="image/*,.pdf" multiple style="display:none;">
          <small id="scanFname" style="color:var(--muted);display:block;">Primäre Aufnahme nutzt die volle Kamera-Auflösung (EXIF-korrigiert, kein Video-Frame).</small>
          <div class="opts" style="display:none;">
            <label><input type="checkbox" id="scanCrop" checked> <span>Zuschnitt</span></label>
            <label><input type="checkbox" id="scanEnhance" checked> <span>Verbessern</span></label>
            <label><input type="checkbox" id="scanBw" checked> <span>S/W</span></label>
          </div>
        </div>
        <div class="card card-gap" id="docEditorCard" style="display:none;">
          <div class="card-head">
            <div class="card-title">Dokument-Editor (Original getrennt erhalten)</div>
            <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap;">
              <select id="edDetectEngine" style="width:auto;padding:4px 8px;font-size:12px;">
                <option value="opencv">OpenCV (800px)</option>
                <option value="jscanify">jscanify</option>
              </select>
              <button type="button" class="mini-btn" id="edResetBtn">Zurücksetzen</button>
            </div>
          </div>
          <div id="edPagesStrip" style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:10px;"></div>
          <div style="border-radius:12px;overflow:hidden;border:1px solid var(--border);background:#0f172a;text-align:center;">
            <canvas id="docEditCanvas" style="max-width:100%;max-height:62vh;display:block;margin:0 auto;touch-action:none;"></canvas>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:12px;">
            <button type="button" class="btn btn-secondary" id="edAutoCropBtn">Auto-Kanten</button>
            <button type="button" class="btn btn-secondary" id="edCropBtn" style="flex:1;min-width:140px;">Ecken / Zuschneiden</button>
            <button type="button" class="btn btn-secondary" id="edRotLBtn">↶ 90°</button>
            <button type="button" class="btn btn-secondary" id="edRotRBtn">↷ 90°</button>
          </div>
          <div class="form-grid" style="margin-top:12px;">
            <div class="field">
              <label>Ausgabemodus</label>
              <select id="edFilter">
                <option value="gray" selected>Graustufen (Schattenkorrektur)</option>
                <option value="original">Farbe (Original)</option>
                <option value="bw">Schwarz-Weiß (Adaptiv)</option>
              </select>
            </div>
            <div class="field">
              <label>Helligkeit (<span id="edBrightVal">0</span>)</label>
              <input type="range" id="edBright" min="-60" max="60" value="0">
            </div>
            <div class="field">
              <label>Kontrast (<span id="edContrastVal">0</span>)</label>
              <input type="range" id="edContrast" min="-60" max="80" value="0">
            </div>
          </div>
        </div>
        <div class="card card-gap preview-box" id="scanPrevCard" style="display:none">
          <div class="card-head"><div class="card-title">Vorschau (PDF)</div><span id="scanPageCount"></span></div>
          <img id="scanPrevImg" alt="Scan preview">
        </div>
        <div style="display:flex;gap:10px;flex-wrap:wrap;">
          <button class="btn btn-primary" id="scanPrintBtn" disabled>Scan drucken</button>
          <button class="btn btn-secondary" id="scanDlBtn" disabled>Als PDF speichern</button>
          <button class="btn btn-secondary" id="scanArchiveBtn" disabled>Im Archiv speichern</button>
          <button class="btn btn-secondary" id="scanPaperlessBtn" disabled>An Paperless senden</button>
        </div>
      </section>

      <!-- 3b. LOCAL DOCUMENT ARCHIVE, PDF TOOLS & OCR -->
      <section class="view" id="view-docs">
        <div class="card card-gap">
          <div class="card-head">
            <div class="card-title"><span data-ico="file" data-sz="18"></span><span>Lokales Dokumentenarchiv, PDF-Werkzeuge &amp; OCR</span></div>
            <div style="display:flex;gap:8px;flex-wrap:wrap;">
              <label class="btn btn-primary" for="docArchUpload" style="margin:0;cursor:pointer;">+ Dokument hochladen</label>
              <input id="docArchUpload" type="file" accept=".pdf,image/*" multiple style="display:none;">
              <button class="btn btn-secondary" id="docMergeBtn" type="button">Ausgewählte zusammenführen</button>
            </div>
          </div>
          <div class="form-grid" style="margin-top:0;">
            <div class="field"><label>Suche (Titel, Dateiname, OCR-Text)</label><input type="text" id="docSearchInput" placeholder="z. B. Rechnung, DHL, 2026..."></div>
            <div class="field"><label>Sortierung</label><select id="docSortSel"><option value="newest">Neueste zuerst</option><option value="oldest">Älteste zuerst</option><option value="name">Name (A–Z)</option></select></div>
          </div>
          <div id="docOcrHint" style="font-size:12px;color:var(--muted);margin-top:8px;"></div>
        </div>
        <div id="docArchiveList" style="display:grid;gap:12px;"></div>
      </section>

      <!-- 4. QUEUE -->
      <section class="view" id="view-queue">
        <div class="card">
          <div class="card-head">
            <div class="card-title">Aktive CUPS-Warteschlange &amp; Aufträge</div>
            <div style="display:flex;gap:8px;flex-wrap:wrap;">
              <button class="mini-btn" id="clearDoneQueueBtn">Abgeschlossene leeren</button>
              <button class="mini-btn" id="refreshQueueBtn">Aktualisieren</button>
            </div>
          </div>
          <div style="overflow-x:auto;">
            <table class="q-table">
              <thead><tr><th>Status</th><th>Dokument</th><th>Drucker</th><th>Zeit</th><th>Aktion</th></tr></thead>
              <tbody id="queueTableBody"></tbody>
            </table>
          </div>
        </div>
      </section>

      <!-- 5. HISTORY -->
      <section class="view" id="view-history">
        <div class="card">
          <div class="card-head">
            <div class="card-title">Druckhistorie</div>
            <div style="display:flex;gap:8px;flex-wrap:wrap;">
              <select id="histFilterStatus" style="width:auto;"><option value="">Alle Status</option><option value="completed">Erfolgreich</option><option value="failed">Fehlgeschlagen</option><option value="cancelled">Abgebrochen</option></select>
              <button class="mini-btn" id="clearHistBtn">Verlauf leeren</button>
              <button class="mini-btn" id="refreshHistBtn">Aktualisieren</button>
            </div>
          </div>
          <div id="histList"></div>
        </div>
      </section>

      <!-- 6. PROFILES -->
      <section class="view" id="view-profiles">
        <div class="card">
          <div class="card-head"><div class="card-title">Gespeicherte Druckprofile</div></div>
          <div id="profilesList"></div>
        </div>
      </section>

      <!-- 7. PRINTERS -->
      <section class="view" id="view-printers">
        <div class="card card-gap">
          <div class="card-head"><div class="card-title">Gespeicherte Drucker</div><button class="mini-btn" id="discoverBtn">Im LAN suchen</button></div>
          <div id="printerList"></div>
          <div id="discoverList"></div>
        </div>
        <div class="card">
          <div class="card-head"><div class="card-title">Neuen Drucker hinzufügen</div></div>
          <div class="form-grid" style="margin-top:0;">
            <div class="field"><label>Name</label><input type="text" id="newPrinterName" placeholder="z. B. Epson EcoTank / Zebra ZD220"></div>
            <div class="field"><label>Druckertyp</label><select id="newPrinterType"><option value="standard">Standard (A4 Tinte/Laser)</option><option value="thermal">Thermodrucker (Etiketten)</option></select></div>
            <div class="field" style="grid-column: span 2;"><label>IP-Adresse oder IPP/IPPS-URL</label><input type="text" id="newPrinterUri" placeholder="192.168.1.50 oder ipp://192.168.1.50:631/ipp/print"></div>
          </div>
          <div style="margin-top:12px;"><button class="btn btn-primary" id="addPrinterBtn">Drucker speichern</button></div>
        </div>
      </section>

      <!-- 8. STATS -->
      <section class="view" id="view-stats">
        <div class="kpi-grid">
          <div class="kpi blue"><div class="kpi-icon" data-ico="barcode" data-sz="24"></div><div><div class="kpi-val" id="stLabels">0</div><div class="kpi-lbl">Etiketten gedruckt</div></div></div>
          <div class="kpi green"><div class="kpi-icon" data-ico="file" data-sz="24"></div><div><div class="kpi-val" id="stSheets">0</div><div class="kpi-lbl">A4-Bögen genutzt</div></div></div>
          <div class="kpi purple"><div class="kpi-icon" data-ico="leaf" data-sz="24"></div><div><div class="kpi-val" id="stSaved">0</div><div class="kpi-lbl">Blätter gespart</div></div></div>
          <div class="kpi amber"><div class="kpi-icon" data-ico="check" data-sz="24"></div><div><div class="kpi-val" id="stRate">—</div><div class="kpi-lbl">Erfolgsrate</div><div class="kpi-sub" id="stJobsSub">0 / 0 Jobs</div></div></div>
        </div>
        <div class="dash-row">
          <div class="card">
            <div class="card-head"><div class="card-title">Monatsverlauf (Dokumente &amp; Etiketten)</div></div>
            <div class="dual-bars" id="statsMonthBars"></div>
          </div>
          <div class="card">
            <div class="card-head"><div class="card-title">Nutzung pro Drucker</div></div>
            <div id="statsPrinterBox"></div>
          </div>
        </div>
        <div class="card card-gap">
          <div class="card-head"><div class="card-title">Jahresübersicht</div></div>
          <div id="statsYearBox"></div>
        </div>
        <div class="card">
          <div class="card-head"><div class="card-title">Geschätzte Druckkosten (Schätzung)</div></div>
          <div id="statsCostBox" style="font-size:13.5px;line-height:1.6;"></div>
        </div>
      </section>

      <!-- 9. HOME ASSISTANT -->
      <section class="view" id="view-ha">
        <div class="card card-gap">
          <div class="card-head"><div class="card-title">Home Assistant per Klick verbinden</div></div>
          <div class="form-grid" style="margin-top:0;">
            <div class="field"><label>Home-Assistant-URL</label><input type="text" id="haUrlInput" placeholder="https://ha.bilolab.duckdns.org"></div>
            <div class="field"><label>Long-Lived Access Token</label><input type="password" id="haTokenInput" placeholder="Token einfügen (leer lassen = gespeicherten behalten)"></div>
          </div>
          <div class="opts">
            <label><input type="checkbox" id="haAutoSync"> <span>Status nach jedem Druckauftrag automatisch an Home Assistant senden</span></label>
            <label><input type="checkbox" id="haNotifyErr"> <span>Benachrichtigung in Home Assistant bei Druckfehler auslösen</span></label>
          </div>
          <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:12px;">
            <button class="btn btn-primary" id="haConnectBtn">Verbinden &amp; Sensoren anlegen</button>
            <button class="btn btn-secondary" id="refreshHaBtn">Status-JSON testen</button>
          </div>
          <div id="haConnectResult" style="margin-top:10px;font-size:12.5px;color:var(--muted);"></div>
        </div>
        <div class="card">
          <div class="card-head"><div class="card-title">Live-Status (<code>/api/ha/status</code>) &amp; YAML-Alternative</div></div>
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
        <div class="card card-gap">
          <div class="card-head"><div class="card-title">Darstellung &amp; Sprache</div></div>
          <div class="form-grid" style="margin-top:0;">
            <div class="field"><label>Design</label><select id="settingsTheme"><option value="light">Hell (Light)</option><option value="dark">Dunkel (Dark)</option></select></div>
            <div class="field"><label>Sprache</label><select id="settingsLang"><option value="de">Deutsch</option><option value="en">English</option></select></div>
          </div>
        </div>
        <div class="card card-gap">
          <div class="card-head"><div class="card-title">Login &amp; Passwort</div></div>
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
        <div class="card card-gap">
          <div class="card-head"><div class="card-title">API-Token (Bearer / X-API-Key)</div></div>
          <div id="tokenStatusText" style="font-size:13px;color:var(--muted);margin-bottom:10px;">Kein UI-Token erstellt.</div>
          <div id="newTokenBox" style="display:none;padding:10px 12px;border-radius:10px;background:var(--accent-soft);margin-bottom:10px;font-size:12.5px;">
            <b>Neuer Token (wird nur einmal angezeigt):</b><br>
            <code id="newTokenVal" style="word-break:break-all;"></code>
            <button class="mini-btn" id="copyTokenBtn" style="margin-left:8px;">Kopieren</button>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            <button class="btn btn-primary" id="genTokenBtn">Neuen API-Token generieren</button>
            <button class="btn btn-secondary" id="revTokenBtn">Token widerrufen</button>
          </div>
        </div>
        <div class="card card-gap">
          <div class="card-head"><div class="card-title">Anfrage-Limits, Netzwerk &amp; Upload-Schutz</div></div>
          <div class="form-grid" style="margin-top:0;">
            <div class="field"><label>Anfrage-Limit pro IP (Req/Min, 0 = aus)</label><input type="number" id="setRpm" min="0" max="2000" value="120"></div>
            <div class="field"><label>Max. Login-Fehlversuche (5 Min)</label><input type="number" id="setLoginMax" min="3" max="50" value="10"></div>
            <div class="field"><label>Max. PDF-Seitenanzahl</label><input type="number" id="setMaxPages" min="1" max="1000" value="100"></div>
            <div class="field"><label>Max. Kopien pro Auftrag</label><input type="number" id="setMaxCopies" min="1" max="100" value="20"></div>
            <div class="field" style="grid-column: span 2;">
              <label>Erlaubte Subnetze (CIDR, kommagetrennt, leer = alle)</label>
              <div style="display:flex;gap:8px;"><input type="text" id="setSubnets" placeholder="z. B. 192.168.0.0/16,10.0.0.0/8,127.0.0.0/8"><button class="mini-btn" id="lanPresetBtn" type="button">Nur LAN</button></div>
            </div>
          </div>
          <div class="opts"><label><input type="checkbox" id="setTrustProxy"> <span>Reverse-Proxy-Header (<code>X-Forwarded-For</code>) vertrauen</span></label></div>
          <div style="margin-top:14px;"><button class="btn btn-primary" id="saveSettingsBtn">Einstellungen speichern</button></div>
        </div>
        <div class="card card-gap">
          <div class="card-head"><div class="card-title">Druckkosten-Schätzung (konfigurierbar)</div></div>
          <div class="form-grid" style="margin-top:0;">
            <div class="field"><label>S/W-Seite (geschätzt)</label><input type="number" step="0.01" min="0" id="setCostBw" value="0.03"></div>
            <div class="field"><label>Farb-Seite (geschätzt)</label><input type="number" step="0.01" min="0" id="setCostColor" value="0.12"></div>
            <div class="field"><label>Etikett (geschätzt)</label><input type="number" step="0.01" min="0" id="setCostLabel" value="0.02"></div>
            <div class="field"><label>Währung</label><input type="text" maxlength="6" id="setCurrency" value="EUR"></div>
          </div>
        </div>
        <div class="card card-gap">
          <div class="card-head"><div class="card-title">Optionale Paperless-ngx-Integration</div></div>
          <div class="form-grid" style="margin-top:0;">
            <div class="field"><label>Paperless-ngx URL</label><input type="text" id="plUrlInput" placeholder="http://192.168.0.131:8000"></div>
            <div class="field"><label>API-Token</label><input type="password" id="plTokenInput" placeholder="Token einfügen (leer = gespeicherten behalten)"></div>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:10px;align-items:center;">
            <button class="btn btn-secondary" type="button" id="plTestBtn">Paperless verbinden &amp; testen</button>
            <span id="plStatusTxt" style="font-size:12.5px;color:var(--muted);"></span>
          </div>
        </div>
        <div class="card">
          <div class="card-head"><div class="card-title">Backup &amp; Wartung</div></div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            <a class="btn btn-secondary" href="/api/backup/export" style="text-decoration:none;">Backup exportieren (JSON)</a>
            <label class="btn btn-secondary" for="backupImportFile" style="margin:0;">Backup importieren</label>
            <input type="file" id="backupImportFile" accept=".json">
            <button class="btn btn-secondary" id="cleanupHistBtn">Verlaufs-PDFs auf 20 kürzen</button>
          </div>
        </div>
      </section>

      <!-- 11. ABOUT -->
      <section class="view" id="view-about">
        <div class="card">
          <div class="card-head"><div class="card-title">Über PrintHub</div></div>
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

<script src="/static/icons.js"></script>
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

document.querySelectorAll("[data-ico]").forEach(el => {
  el.innerHTML = window.phSvg(el.dataset.ico, parseInt(el.dataset.sz || "18", 10));
});

const LAYOUT_META = {
  "2x2": { cols: 2, count: 4, dim: "210 × 297 mm" }, "1x2": { cols: 1, count: 2, dim: "210 × 297 mm" },
  "2x4": { cols: 2, count: 8, dim: "210 × 297 mm" }, "1x1_a4": { cols: 1, count: 1, dim: "210 × 297 mm" },
  "1x1_a5": { cols: 1, count: 1, dim: "148 × 210 mm" }, "1x1_a6": { cols: 1, count: 1, dim: "105 × 148 mm" },
  "1x1_a7": { cols: 1, count: 1, dim: "74 × 105 mm" }, "100x150": { cols: 1, count: 1, dim: "100 × 150 mm" },
  "100x100": { cols: 1, count: 1, dim: "100 × 100 mm" }, "102x152": { cols: 1, count: 1, dim: "102 × 152 mm" },
  "80x100": { cols: 1, count: 1, dim: "80 × 100 mm" }, "custom": { cols: 1, count: 1, dim: "Custom mm" }
};

let lang = localStorage.getItem("ph_lang") || "de";
let theme = localStorage.getItem("ph_theme") || "light";
let chartRange = "7d";
let currentLayout = localStorage.getItem("ph_layout") || "2x2";
if (!LAYOUT_META[currentLayout]) currentLayout = "2x2";
let usedSlots = [], items = [], scanFiles = [], docFile = null, prevTimer = null, lastAnalyze = null, cachedStats = {};

function applyTheme(th) {
  theme = th === "dark" ? "dark" : "light";
  document.documentElement.setAttribute("data-theme", theme);
  localStorage.setItem("ph_theme", theme);
  document.getElementById("themeLightBtn").classList.toggle("active", theme === "light");
  document.getElementById("themeDarkBtn").classList.toggle("active", theme === "dark");
  document.getElementById("settingsTheme").value = theme;
}
applyTheme(theme);
document.getElementById("themeLightBtn").onclick = () => applyTheme("light");
document.getElementById("themeDarkBtn").onclick = () => applyTheme("dark");
document.getElementById("settingsTheme").onchange = (e) => applyTheme(e.target.value);

document.getElementById("langLbl").textContent = lang === "de" ? "Deutsch" : "English";
document.getElementById("settingsLang").value = lang;
document.getElementById("langBtn").onclick = () => {
  lang = lang === "de" ? "en" : "de"; localStorage.setItem("ph_lang", lang);
  document.getElementById("langLbl").textContent = lang === "de" ? "Deutsch" : "English";
  document.getElementById("settingsLang").value = lang;
};
document.getElementById("settingsLang").onchange = (e) => {
  lang = e.target.value; localStorage.setItem("ph_lang", lang);
  document.getElementById("langLbl").textContent = lang === "de" ? "Deutsch" : "English";
};

window.toast = function(msg, ok = true) {
  const el = document.getElementById("toast");
  el.textContent = msg; el.className = "toast " + (ok ? "ok" : "err");
  clearTimeout(el._t); el._t = setTimeout(() => { el.className = "toast"; }, 4200);
};

const sidebar = document.getElementById("sidebar");
const sbBackdrop = document.getElementById("sbBackdrop");
function closeMenu() { sidebar.classList.remove("open"); sbBackdrop.classList.remove("open"); }
document.getElementById("menuBtn").onclick = () => { sidebar.classList.toggle("open"); sbBackdrop.classList.toggle("open"); };
sbBackdrop.onclick = closeMenu;

const VIEW_TITLES = {
  dashboard: ["Willkommen bei PrintHub!", "Deine zentrale Drucklösung – lokal, sicher und flexibel."],
  print: ["Drucken", "Versandetiketten, Thermodruck und A4-Dokumente."],
  scan: ["Dokument scannen", "HD-Fotoscanner, OpenCV-Kantenerkennung, Perspektivkorrektur & Multi-Seiten-PDF."],
  docs: ["Dokumente & OCR", "Lokales Archiv, PDF-Werkzeuge (Merge/Split/Rotate) & Tesseract OCR (DE/EN)."],
  queue: ["Druckwarteschlange", "Aktive CUPS-Aufträge und laufende Jobs."],
  history: ["Druckhistorie", "Vergangene Druckaufträge, Downloads & Wiederholen."],
  profiles: ["Druckprofile", "Gespeicherte Vorlagen für Etiketten und Dokumente."],
  printers: ["Drucker verwalten", "Netzwerkdrucker suchen, hinzufügen und konfigurieren."],
  stats: ["Statistiken", "Erfasste Druckaufträge, Blätter und Einsparungen."],
  ha: ["Home Assistant", "1-Klick-Verbindung & REST-Status-API."],
  settings: ["Einstellungen", "Sicherheit, API-Token, Anfrage-Limits & Backup."],
  about: ["Über PrintHub", "Systeminformationen und Projektübersicht."]
};

function showView(v, sub) {
  document.querySelectorAll(".nav-item").forEach(b => b.classList.toggle("active", b.dataset.view === v));
  document.querySelectorAll(".view").forEach(s => s.classList.toggle("active", s.id === "view-" + v));
  const [t, s] = VIEW_TITLES[v] || ["PrintHub", ""];
  document.getElementById("pageTitle").textContent = t;
  document.getElementById("pageSub").textContent = s;
  closeMenu();
  if (v !== "scan") window.PrintHubEditor?.stopCamera?.();
  if (v === "print" && sub === "doc") switchPrintSub("doc");
  if (v === "print" && sub === "labels") switchPrintSub("labels");
  if (v === "queue" || v === "history" || v === "dashboard") loadDashboardAndJobs();
  if (v === "profiles") loadProfiles();
  if (v === "printers") loadPrinters();
  if (v === "docs") loadDocuments();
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

document.querySelectorAll("#chartRangeTabs .seg-btn").forEach(btn => {
  btn.onclick = () => {
    document.querySelectorAll("#chartRangeTabs .seg-btn").forEach(x => x.classList.remove("active"));
    btn.classList.add("active");
    chartRange = btn.dataset.range;
    const titles = { "7d": "Druckstatistik (letzte 7 Tage)", "30d": "Druckstatistik (letzte 30 Tage)", "12m": "Druckstatistik (12 Monate)" };
    document.getElementById("chartTitle").textContent = titles[chartRange];
    renderDualBars("dashChart", cachedStats, chartRange);
  };
});

window.loadDashboardAndJobs = async function() {
  try {
    const [haRes, jobsRes] = await Promise.all([fetch("/api/ha/status"), fetch("/jobs")]);
    const ha = await haRes.json();
    const jb = await jobsRes.json();

    const totalP = ha.total_printers || 0;
    const onlineP = ha.online_printers || 0;
    document.getElementById("kpiPrinters").textContent = String(totalP);
    document.getElementById("kpiPrintersSub").textContent = totalP ? (onlineP === totalP ? "Alle online" : `${onlineP} von ${totalP} online`) : "Kein Drucker";

    const st = ha.stats || {};
    cachedStats = st;
    const comp = st.jobs_completed || 0, fail = st.jobs_failed || 0, totJ = comp + fail;
    document.getElementById("kpiJobs").textContent = String(totJ);
    document.getElementById("kpiJobsSub").textContent = comp + " erfolgreich";
    document.getElementById("kpiSaved").textContent = String(st.labels_saved || 0);
    document.getElementById("kpiLabelsSub").textContent = (st.labels_printed || 0) + " Etiketten";
    document.getElementById("kpiRate").textContent = totJ ? Math.round((comp / totJ) * 100) + "%" : "—";
    document.getElementById("kpiRateSub").textContent = fail + " fehlgeschlagen";

    const qLen = (jb.queue || []).length;
    const qb = document.getElementById("queueBadge");
    qb.textContent = String(qLen); qb.style.display = qLen > 0 ? "inline-block" : "none";
    document.getElementById("dashQueueCount").textContent = String(qLen);

    // System Status Card
    const sysT = document.getElementById("sysStatusTitle");
    const sysD = document.getElementById("sysStatusDesc");
    const sbTxt = document.getElementById("sbSysText");
    if (totalP === 0) {
      sysT.textContent = "Kein Drucker verbunden";
      sysD.textContent = "Füge unter „Drucker verwalten“ deinen Drucker hinzu.";
      sbTxt.textContent = "Bereit (0 Drucker)";
    } else if (onlineP === 0) {
      sysT.textContent = "Drucker offline";
      sysD.textContent = "Kein konfigurierter Drucker ist aktuell erreichbar.";
      sbTxt.textContent = "Drucker offline";
    } else {
      sysT.textContent = "Alles läuft einwandfrei!";
      sysD.textContent = "PrintHub ist bereit für den nächsten Druck.";
      sbTxt.textContent = "Alle Systeme online";
    }

    // Printer Cards (model-matched image!)
    const dp = document.getElementById("dashPrinters");
    dp.innerHTML = "";
    const printers = ha.printers || [];
    if (!printers.length) {
      dp.innerHTML = '<div style="color:var(--muted);font-size:13px;">Noch kein Drucker verbunden.</div>';
    } else {
      printers.forEach(p => {
        const card = document.createElement("div"); card.className = "p-card";
        const imgUrl = p.image || "/static/img/printer-ready.png";
        const subText = p.model || (p.type === "thermal" ? "Etiketten (Thermo)" : "A4-Dokumente");
        let statHtml = `<div class="p-stat">${window.phSvg("droplet", 13)}<span>Status: Nicht verfügbar</span></div>`;
        if (p.inks && p.inks.length) {
          const avg = Math.round(p.inks.reduce((a, b) => a + b.level, 0) / p.inks.length);
          statHtml = `<div class="p-bar"><div class="p-fill" style="width:${avg}%;"></div></div><div class="p-stat">${window.phSvg("droplet", 13)}<span>Tinte/Status: ${avg}%</span></div>`;
        }
        card.innerHTML = `
          <div class="p-img-wrap"><img src="${imgUrl}" alt=""><span class="dot ${p.online ? 'on' : 'off'}"></span></div>
          <div><div class="p-name"></div><div class="p-sub"></div></div>
          ${statHtml}
          <button class="details-btn" type="button">Details ${window.phSvg("arrow-right", 13)}</button>`;
        card.querySelector(".p-name").textContent = p.name;
        card.querySelector(".p-sub").textContent = subText;
        card.querySelector("img").alt = p.name;
        card.querySelector(".details-btn").onclick = () => showView("printers");
        dp.appendChild(card);
      });
    }

    renderDualBars("dashChart", st, chartRange);
    renderQueueTable("dashQueueBody", (jb.jobs || []).slice(0, 4));
    renderQueueTable("queueTableBody", jb.jobs || []);
    renderRecentList("dashHistory", (jb.jobs || []).slice(0, 4));

    const filterSt = document.getElementById("histFilterStatus").value;
    const filtered = filterSt ? (jb.jobs || []).filter(x => x.status === filterSt) : (jb.jobs || []);
    renderRecentList("histList", filtered, true);
  } catch {}
};

function renderDualBars(containerId, stats, range) {
  const box = document.getElementById(containerId);
  if (!box) return;
  box.innerHTML = "";
  let entries = [];
  if (range === "12m") {
    const bm = stats.by_month || {};
    entries = Object.keys(bm).sort().slice(-12).map(k => ({ lbl: k.slice(5), docs: bm[k].docs || 0, labels: bm[k].labels || 0 }));
  } else {
    const bd = stats.by_day || {};
    const limit = range === "30d" ? 14 : 7;
    entries = Object.keys(bd).sort().slice(-limit).map(k => ({ lbl: k.slice(8) + "." + k.slice(5, 7), docs: bd[k].docs || 0, labels: bd[k].labels || 0 }));
  }
  if (!entries.length) {
    box.innerHTML = '<div style="color:var(--muted);font-size:13px;align-self:center;margin:auto;">Noch keine Druckdaten erfasst.</div>';
    return;
  }
  const maxV = Math.max(1, ...entries.map(e => Math.max(e.docs, e.labels)));
  entries.forEach(e => {
    const col = document.createElement("div"); col.className = "db-col";
    const hD = e.docs ? Math.max(6, Math.round((e.docs / maxV) * 125)) : 3;
    const hL = e.labels ? Math.max(6, Math.round((e.labels / maxV) * 125)) : 3;
    col.innerHTML = `<div class="db-pair"><div class="db-b doc" style="height:${hD}px" title="Dokumente: ${e.docs}"></div><div class="db-b lbl" style="height:${hL}px" title="Etiketten: ${e.labels}"></div></div><div class="db-lbl"></div>`;
    col.querySelector(".db-lbl").textContent = e.lbl;
    box.appendChild(col);
  });
}

function renderQueueTable(tbodyId, list) {
  const tb = document.getElementById(tbodyId);
  if (!tb) return;
  tb.innerHTML = "";
  if (!list.length) {
    tb.innerHTML = '<tr><td colspan="5" style="color:var(--muted);">Keine Aufträge in der Warteschlange.</td></tr>';
    return;
  }
  list.forEach(h => {
    const tr = document.createElement("tr");
    const stIco = h.status === "failed" ? window.phSvg("x", 15) : (h.status === "cancelled" ? window.phSvg("stop", 15) : window.phSvg("check", 15));
    const stLbl = h.status === "failed" ? "Fehlgeschlagen" : (h.status === "cancelled" ? "Abgebrochen" : "Erfolgreich");
    tr.innerHTML = `<td><span style="display:inline-flex;align-items:center;gap:5px;">${stIco}<span>${stLbl}</span></span></td><td class="qt-doc"></td><td class="qt-pr"></td><td>${h.time || ""}</td><td></td>`;
    tr.querySelector(".qt-doc").textContent = h.title;
    tr.querySelector(".qt-pr").textContent = h.printer_name || "—";
    const actTd = tr.lastElementChild;
    actTd.style.cssText = "display:flex;gap:6px;flex-wrap:wrap;";
    const btn = document.createElement("button");
    btn.className = "q-pill-btn";
    btn.innerHTML = h.status === "failed" ? `${window.phSvg("retry", 12)} Erneut` : `${window.phSvg("printer", 12)} Erneut`;
    btn.onclick = () => retryJob(h.id);
    actTd.appendChild(btn);
    const delBtn = document.createElement("button");
    delBtn.className = "mini-btn";
    delBtn.textContent = "Löschen";
    delBtn.onclick = () => deleteJob(h.id);
    actTd.appendChild(delBtn);
    tb.appendChild(tr);
  });
}

function renderRecentList(containerId, list, withActions = false) {
  const box = document.getElementById(containerId);
  if (!box) return;
  box.innerHTML = "";
  if (!list.length) {
    box.innerHTML = '<div style="color:var(--muted);font-size:13px;">Keine Druckaufträge vorhanden.</div>';
    return;
  }
  list.forEach(h => {
    const row = document.createElement("div"); row.className = "recent-row";
    const upper = (h.title || "").toUpperCase();
    const tag = upper.includes("DHL") ? "DHL" : (upper.includes("HERMES") ? "Hermes" : (h.mode || "PDF"));
    const tagCls = upper.includes("DHL") ? "dhl" : (upper.includes("HERMES") ? "hermes" : "");
    const stColor = h.status === "failed" ? "#ef4444" : "#22c55e";
    const stIco = h.status === "failed" ? window.phSvg("x", 18) : window.phSvg("check", 18);
    row.innerHTML = `<div style="display:flex;align-items:center;gap:10px;min-width:0;flex:1;"><span class="carrier-tag ${tagCls}">${tag.slice(0,8)}</span><div style="min-width:0;flex:1;"><div class="list-title"></div><div class="list-sub"></div></div></div><div style="display:flex;align-items:center;gap:8px;"><span style="font-size:11.5px;color:var(--muted);">${h.time || ""}</span><span style="color:${stColor};">${stIco}</span></div>`;
    row.querySelector(".list-title").textContent = h.title;
    row.querySelector(".list-sub").textContent = h.printer_name || h.mode || "";
    if (withActions) {
      const dl = document.createElement("a"); dl.className = "mini-btn"; dl.style.textDecoration = "none";
      dl.href = "/history/download/" + encodeURIComponent(h.id); dl.textContent = "PDF";
      row.lastElementChild.prepend(dl);
      const del = document.createElement("button"); del.className = "mini-btn"; del.textContent = "Löschen";
      del.onclick = () => deleteJob(h.id);
      row.lastElementChild.appendChild(del);
    }
    box.appendChild(row);
  });
}

window.deleteJob = async (id) => {
  const r = await fetch("/jobs/" + encodeURIComponent(id), { method: "DELETE" });
  const d = await r.json();
  toast(d.ok ? "Auftrag gelöscht" : (d.error || "Fehler"), d.ok);
  loadDashboardAndJobs();
};
document.getElementById("clearDoneQueueBtn").onclick = async () => {
  const r = await fetch("/jobs/clear", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({mode: "completed"}) });
  const d = await r.json();
  toast(d.ok ? `${d.removed} abgeschlossene gelöscht` : "Fehler", d.ok);
  loadDashboardAndJobs();
};
document.getElementById("clearHistBtn").onclick = async () => {
  if (!confirm("Gesamten Druckverlauf wirklich löschen?")) return;
  const r = await fetch("/jobs/clear", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({mode: "all"}) });
  const d = await r.json();
  toast(d.ok ? `Verlauf geleert (${d.removed})` : "Fehler", d.ok);
  loadDashboardAndJobs();
};

window.retryJob = async (id) => {
  const r = await fetch("/jobs/" + encodeURIComponent(id) + "/retry", { method: "POST" });
  const d = await r.json();
  toast(d.ok ? "Erneut gedruckt" : (d.error || "Fehler"), d.ok);
  loadDashboardAndJobs();
};

// Labels, Docs, Profiles, Printers, Settings, HA
const layoutSel = document.getElementById("layoutSel");
layoutSel.value = currentLayout;
document.getElementById("customFormatRow").style.display = currentLayout === "custom" ? "grid" : "none";
layoutSel.onchange = async () => {
  currentLayout = layoutSel.value; localStorage.setItem("ph_layout", currentLayout);
  document.getElementById("customFormatRow").style.display = currentLayout === "custom" ? "grid" : "none";
  await loadState(); items.forEach(it => { it.slot = Math.min(it.slot, LAYOUT_META[currentLayout].count); });
  renderItems(); schedulePreview();
};
["customW", "customH", "marginMm", "labelColorMode", "contrast", "autocrop"].forEach(id => document.getElementById(id).addEventListener("change", schedulePreview));
document.getElementById("scale").oninput = (e) => { document.getElementById("scaleVal").textContent = e.target.value + "%"; };
document.getElementById("scale").onchange = schedulePreview;

async function loadState() { usedSlots = (await (await fetch("/state?layout=" + encodeURIComponent(currentLayout))).json()).used_slots || []; renderSheet(); }
function renderSheet() {
  const lm = LAYOUT_META[currentLayout]; const grid = document.getElementById("sheetGrid");
  const assigned = items.map(it => it.slot);
  grid.style.gridTemplateColumns = `repeat(${lm.cols}, 1fr)`; grid.innerHTML = "";
  for (let s = 1; s <= lm.count; s++) {
    const b = document.createElement("button"); b.type = "button";
    const u = usedSlots.includes(s);
    const a = assigned.includes(s);
    b.className = "sheet-slot" + (u ? " used" : "");
    if (a) {
      b.style.borderColor = "#2563eb";
      b.style.background = "rgba(37,99,235,0.14)";
      b.style.color = "var(--text)";
      b.style.fontWeight = "700";
      b.textContent = "Slot " + s + " (gewählt)";
    } else {
      b.textContent = "Slot " + s + (u ? " (belegt)" : " (frei)");
    }
    b.onclick = async () => {
      const r = await fetch("/state/toggle", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({slot: s, layout: currentLayout}) });
      usedSlots = (await r.json()).used_slots || []; renderSheet();
    };
    grid.appendChild(b);
  }
}
document.getElementById("resetSheetBtn").onclick = async () => {
  const r = await fetch("/state/reset", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({layout: currentLayout}) });
  usedSlots = (await r.json()).used_slots || []; renderSheet(); toast("Neuer Bogen bereit");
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
      try { const d = await (await fetch("/pdf_info", { method: "POST", body: fd })).json(); if (d.ok) pages = d.pages || 1; } catch {}
    }
    items.push({ file: f, name: f.name, pages, page: 1, slot: nextFreeSlot(items.map(x => x.slot)), rot: "auto" });
  }
  if (fileList.length) {
    const fd = new FormData(); fd.append("file", fileList[0]);
    try {
      const a = await (await fetch("/analyze", { method: "POST", body: fd })).json();
      if (a.ok) {
        lastAnalyze = a;
        document.getElementById("analyzeText").textContent = `Erkannt: ${a.carrier} · ${a.width_mm}×${a.height_mm} mm (${a.orientation})` + (a.thermal_ready ? " · Thermo-geeignet" : "");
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
    currentLayout = lastAnalyze.detected_format; layoutSel.value = currentLayout; await loadState();
    const taken = [];
    items.forEach(it => { it.slot = nextFreeSlot(taken); taken.push(it.slot); });
  }
  if (lastAnalyze.recommended_printer) { await fetch("/printers/active", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({id: lastAnalyze.recommended_printer.id}) }); loadDashboardAndJobs(); }
  renderItems(); schedulePreview(); toast("Empfehlung übernommen");
};
function renderItems() {
  renderSheet();
  const list = document.getElementById("itemList"); list.innerHTML = "";
  document.getElementById("clearRow").style.display = items.length ? "block" : "none";
  document.getElementById("printBtn").disabled = !items.length; document.getElementById("dlBtn").disabled = !items.length;
  const cnt = LAYOUT_META[currentLayout].count;
  items.forEach((it, idx) => {
    const row = document.createElement("div"); row.className = "list-row";
    const meta = document.createElement("div"); meta.className = "list-meta";
    meta.innerHTML = `<div class="list-title"></div><div class="list-sub">Slot ${it.slot}/${cnt} · Seite ${it.page}/${it.pages}</div>`;
    meta.querySelector(".list-title").textContent = it.name;
    const rm = document.createElement("button"); rm.className = "mini-btn"; rm.textContent = "Entfernen";
    rm.onclick = () => { items.splice(idx, 1); renderItems(); schedulePreview(); };
    row.appendChild(meta); row.appendChild(rm); list.appendChild(row);
  });
}
function buildLabelForm() {
  const fd = new FormData();
  const meta = items.map((it, idx) => { fd.append("file_" + idx, it.file); return { idx, slot: it.slot, page: it.page, rot: it.rot, name: it.name }; });
  fd.append("meta", JSON.stringify(meta)); fd.append("layout", currentLayout);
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
  const d = await (await fetch("/preview", { method: "POST", body: buildLabelForm() })).json();
  if (d.ok) {
    document.getElementById("prevImg").src = "data:image/png;base64," + d.preview;
    document.getElementById("prevDim").textContent = currentLayout === "custom" ? (document.getElementById("customW").value + "×" + document.getElementById("customH").value + " mm") : LAYOUT_META[currentLayout].dim;
    document.getElementById("prevCard").style.display = "block";
  }
}
document.getElementById("printBtn").onclick = async () => {
  const d = await (await fetch("/print", { method: "POST", body: buildLabelForm() })).json();
  if (d.ok) { usedSlots = d.used_slots || usedSlots; renderSheet(); toast("An Drucker gesendet"); loadDashboardAndJobs(); }
  else toast(d.error || "Fehler", false);
};
document.getElementById("dlBtn").onclick = async () => {
  const r = await fetch("/download", { method: "POST", body: buildLabelForm() }); if (!r.ok) return;
  const blob = await r.blob(); const u = URL.createObjectURL(blob); const a = document.createElement("a"); a.href = u; a.download = "printhub_labels.pdf"; a.click(); URL.revokeObjectURL(u);
};

document.getElementById("docInput").onchange = async (e) => {
  docFile = e.target.files[0] || null;
  document.getElementById("docFname").textContent = docFile ? docFile.name : "Rechnungen, Verträge …";
  document.getElementById("docPrintBtn").disabled = !docFile;
  if (!docFile) { document.getElementById("docPrevCard").style.display = "none"; return; }
  const fd = new FormData(); fd.append("file", docFile);
  const d = await (await fetch("/doc_preview", { method: "POST", body: fd })).json();
  if (d.ok) { document.getElementById("docPrevImg").src = "data:image/png;base64," + d.preview; document.getElementById("docPageCount").textContent = d.pages + "×"; document.getElementById("docPrevCard").style.display = "block"; }
};
document.getElementById("docPrintBtn").onclick = async () => {
  if (!docFile) return;
  const fd = new FormData(); fd.append("file", docFile);
  fd.append("duplex", document.getElementById("docDuplex").value); fd.append("copies", document.getElementById("docCopies").value || "1");
  fd.append("pages", document.getElementById("docPages").value.trim()); fd.append("bw", document.getElementById("docColorMode").value === "bw" ? "1" : "0");
  const d = await (await fetch("/doc_print", { method: "POST", body: fd })).json();
  toast(d.ok ? "Dokument gedruckt" : (d.error || "Fehler"), d.ok); loadDashboardAndJobs();
};

// Fallback upload scanner
function buildScanForm(action) {
  const fd = new FormData(); scanFiles.forEach((f, idx) => fd.append("file_" + idx, f));
  fd.append("autocrop", document.getElementById("scanCrop").checked ? "1" : "0");
  fd.append("enhance", document.getElementById("scanEnhance").checked ? "1" : "0");
  fd.append("bw", document.getElementById("scanBw").checked ? "1" : "0");
  fd.append("action", action); return fd;
}
async function updateScanPreview() {
  if (!scanFiles.length) return;
  const d = await (await fetch("/scan/process", { method: "POST", body: buildScanForm("preview") })).json();
  if (d.ok) { document.getElementById("scanPrevImg").src = "data:image/png;base64," + d.preview; document.getElementById("scanPageCount").textContent = d.pages + " Seite(n)"; document.getElementById("scanPrevCard").style.display = "block"; }
}
document.getElementById("scanInput").onchange = async (e) => {
  const files = Array.from(e.target.files || []);
  const isImg = (f) => (f.type && f.type.startsWith("image/")) || /\\.(jpe?g|png|webp|bmp|gif|tiff?)$/i.test(f.name || "");
  const imgs = files.filter(isImg);
  const pdfs = files.filter(f => !isImg(f));
  if (imgs.length && window.PrintHubEditor) {
    await window.PrintHubEditor.addImageFiles(imgs);
    document.getElementById("scanFname").textContent = imgs.length + " Foto(s) im Editor geladen";
    document.getElementById("scanPrevCard").style.display = "none";
  }
  scanFiles = pdfs;
  const hasAny = (imgs.length > 0) || scanFiles.length > 0 || (window.PrintHubEditor && window.PrintHubEditor.hasActive());
  document.getElementById("scanPrintBtn").disabled = !hasAny;
  document.getElementById("scanDlBtn").disabled = !hasAny;
  document.getElementById("scanArchiveBtn").disabled = !hasAny;
  document.getElementById("scanPaperlessBtn").disabled = !hasAny;
  if (scanFiles.length) {
    document.getElementById("scanFname").textContent = scanFiles.length + " PDF(s) gewählt";
    updateScanPreview();
  } else if (!imgs.length) {
    document.getElementById("scanFname").textContent = "Optional mit automatischem Zuschnitt, Schatten-Entfernung & S/W-Dokumentmodus";
    document.getElementById("scanPrevCard").style.display = "none";
  }
  e.target.value = "";
};
["scanCrop","scanEnhance","scanBw"].forEach(id => document.getElementById(id).onchange = updateScanPreview);
document.getElementById("scanDlBtn").onclick = async () => {
  if (!scanFiles.length && window.PrintHubEditor && window.PrintHubEditor.hasActive()) {
    return window.PrintHubEditor.submitEdited("download");
  }
  const r = await fetch("/scan/process", { method: "POST", body: buildScanForm("download") }); if (!r.ok) return;
  const blob = await r.blob(); const u = URL.createObjectURL(blob); const a = document.createElement("a"); a.href = u; a.download = "printhub_scan.pdf"; a.click(); URL.revokeObjectURL(u);
};
document.getElementById("scanPrintBtn").onclick = async () => {
  if (!scanFiles.length && window.PrintHubEditor && window.PrintHubEditor.hasActive()) {
    return window.PrintHubEditor.submitEdited("print");
  }
  const d = await (await fetch("/scan/process", { method: "POST", body: buildScanForm("print") })).json();
  toast(d.ok ? "Scan gedruckt" : (d.error || "Fehler"), d.ok); loadDashboardAndJobs();
};
document.getElementById("scanArchiveBtn").onclick = async () => {
  if (!scanFiles.length && window.PrintHubEditor && window.PrintHubEditor.hasActive()) {
    return window.PrintHubEditor.submitEdited("archive");
  }
  const d = await (await fetch("/scan/process", { method: "POST", body: buildScanForm("archive") })).json();
  toast(d.ok ? "Im Archiv gespeichert" : (d.error || "Fehler"), d.ok);
};
document.getElementById("scanPaperlessBtn").onclick = async () => {
  if (!scanFiles.length && window.PrintHubEditor && window.PrintHubEditor.hasActive()) {
    return window.PrintHubEditor.submitEdited("paperless");
  }
  const r = await fetch("/scan/process", { method: "POST", body: buildScanForm("download") });
  if (!r.ok) return toast("PDF-Export fehlgeschlagen", false);
  const fd = new FormData(); fd.append("file", await r.blob(), "printhub_scan.pdf");
  const pd = await (await fetch("/api/paperless/send", { method: "POST", body: fd })).json();
  toast(pd.ok ? (pd.message || "An Paperless gesendet!") : (pd.error || pd.message || "Fehler"), pd.ok);
};

async function loadProfiles() {
  const list = (await (await fetch("/profiles")).json()).profiles || [];
  const sel = document.getElementById("profileSel"); sel.innerHTML = '<option value="">— Profil wählen —</option>';
  const box = document.getElementById("profilesList"); box.innerHTML = "";
  list.forEach(p => {
    const o = document.createElement("option"); o.value = p.id; o.textContent = p.name; o.dataset.prof = JSON.stringify(p); sel.appendChild(o);
    const row = document.createElement("div"); row.className = "list-row";
    row.innerHTML = `<div class="list-meta"><div class="list-title"></div><div class="list-sub"></div></div>`;
    row.querySelector(".list-title").textContent = p.name; row.querySelector(".list-sub").textContent = `${p.layout} · Rand ${p.margin_mm ?? 4} mm · ${p.bw ? 'S/W' : 'Farbe'}`;
    if (!p.builtin) {
      const del = document.createElement("button"); del.className = "mini-btn"; del.textContent = "Löschen";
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
  await loadState(); schedulePreview(); toast("Profil: " + p.name);
};
document.getElementById("saveProfileBtn").onclick = async () => {
  const name = prompt("Name für das Druckprofil:"); if (!name) return;
  const d = await (await fetch("/profiles", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({ name, layout: currentLayout, margin_mm: parseFloat(document.getElementById("marginMm").value || "4"), bw: document.getElementById("labelColorMode").value === "bw" }) })).json();
  if (d.ok) { loadProfiles(); toast("Profil gespeichert"); }
};

async function loadPrinters() {
  const d = await (await fetch("/printers")).json();
  const box = document.getElementById("printerList"); box.innerHTML = "";
  const lSel = document.getElementById("labelPrinterSel");
  const dSel = document.getElementById("docPrinterSel");
  if (lSel) lSel.innerHTML = "";
  if (dSel) dSel.innerHTML = "";
  (d.printers || []).forEach(p => {
    const label = p.name + (p.type === "thermal" ? " (Thermo)" : "");
    [lSel, dSel].forEach(sel => {
      if (!sel) return;
      const o = document.createElement("option");
      o.value = p.id; o.textContent = label;
      if (p.id === d.active_id) o.selected = true;
      sel.appendChild(o);
    });
    const row = document.createElement("div"); row.className = "list-row";
    row.innerHTML = `<div class="list-meta"><div class="list-title"></div><div class="list-sub"></div></div>`;
    row.querySelector(".list-title").textContent = (p.id === d.active_id ? "[Standard] " : "") + p.name;
    row.querySelector(".list-sub").textContent = (p.type === "thermal" ? "Thermo · " : "Standard · ") + p.uri;
    const btns = document.createElement("div"); btns.style.cssText = "display:flex;gap:6px;";
    if (p.id !== d.active_id) {
      const sb = document.createElement("button"); sb.className = "mini-btn"; sb.textContent = "Als Standard";
      sb.onclick = async () => { await fetch("/printers/active", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({id: p.id}) }); loadPrinters(); loadDashboardAndJobs(); };
      btns.appendChild(sb);
    } else {
      const badge = document.createElement("span"); badge.className = "mini-btn";
      badge.style.cssText = "background:rgba(34,197,94,0.16);color:#16a34a;border-color:rgba(34,197,94,0.35);cursor:default;";
      badge.textContent = "Standard ✓";
      btns.appendChild(badge);
    }
    const tb = document.createElement("button"); tb.className = "mini-btn"; tb.textContent = "Testseite";
    tb.onclick = async () => {
      const r = await fetch("/printers/" + encodeURIComponent(p.id) + "/testpage", { method: "POST" });
      const rd = await r.json();
      toast(rd.ok ? "Testseite gesendet" : (rd.error || "Fehler"), rd.ok);
    };
    btns.appendChild(tb);
    const db = document.createElement("button"); db.className = "mini-btn"; db.textContent = "Löschen";
    db.onclick = async () => { await fetch("/printers/" + encodeURIComponent(p.id), { method: "DELETE" }); loadPrinters(); loadDashboardAndJobs(); };
    btns.appendChild(db); row.appendChild(btns); box.appendChild(row);
  });
}
["labelPrinterSel", "docPrinterSel"].forEach(id => {
  const el = document.getElementById(id);
  if (!el) return;
  el.onchange = async (e) => {
    const pid = e.target.value;
    if (!pid) return;
    await fetch("/printers/active", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({id: pid}) });
    await loadPrinters(); await loadState(); loadDashboardAndJobs();
    toast("Drucker gewechselt");
  };
});
document.getElementById("addPrinterBtn").onclick = async () => {
  const name = document.getElementById("newPrinterName").value.trim(), uri = document.getElementById("newPrinterUri").value.trim(), type = document.getElementById("newPrinterType").value;
  const d = await (await fetch("/printers", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({name, uri, type}) })).json();
  if (d.ok) { document.getElementById("newPrinterName").value = ""; document.getElementById("newPrinterUri").value = ""; loadPrinters(); loadDashboardAndJobs(); toast("Drucker gespeichert"); }
  else toast(d.error || "Fehler", false);
};
document.getElementById("discoverBtn").onclick = async () => {
  const box = document.getElementById("discoverList"); box.innerHTML = '<div style="font-size:12px;color:var(--muted);margin-top:8px;">Suche läuft...</div>';
  const found = (await (await fetch("/printers/discover")).json()).printers || []; box.innerHTML = "";
  if (!found.length) { box.innerHTML = '<div style="font-size:12px;color:var(--muted);margin-top:8px;">Keine Drucker gefunden.</div>'; return; }
  found.forEach(fp => {
    const row = document.createElement("div"); row.className = "list-row";
    row.innerHTML = `<div class="list-meta"><div class="list-title"></div><div class="list-sub"></div></div>`;
    row.querySelector(".list-title").textContent = fp.name; row.querySelector(".list-sub").textContent = fp.uri;
    const ab = document.createElement("button"); ab.className = "mini-btn"; ab.textContent = "Übernehmen";
    ab.onclick = () => { document.getElementById("newPrinterName").value = fp.name; document.getElementById("newPrinterUri").value = fp.uri; };
    row.appendChild(ab); box.appendChild(row);
  });
};

async function loadStatsView() {
  const res = await (await fetch("/api/stats")).json();
  const s = res.stats || {};
  const c = res.costs || {};
  const comp = s.jobs_completed || 0, fail = s.jobs_failed || 0, tot = comp + fail;
  document.getElementById("stLabels").textContent = String(s.labels_printed || 0);
  document.getElementById("stSheets").textContent = String(s.a4_sheets_used || 0);
  document.getElementById("stSaved").textContent = String(s.labels_saved || 0);
  document.getElementById("stRate").textContent = tot ? Math.round((comp / tot) * 100) + "%" : "—";
  document.getElementById("stJobsSub").textContent = comp + " OK · " + fail + " Fehler";
  renderDualBars("statsMonthBars", s, "12m");
  const pb = document.getElementById("statsPrinterBox"); pb.innerHTML = "";
  const printers = Object.entries(s.by_printer || {});
  if (!printers.length) pb.innerHTML = '<div style="color:var(--muted);font-size:13px;">Noch keine Druckaufträge erfasst.</div>';
  else {
    const maxP = Math.max(1, ...printers.map(([, v]) => v));
    printers.forEach(([name, cnt]) => {
      const row = document.createElement("div"); row.style.marginBottom = "10px";
      row.innerHTML = `<div style="display:flex;justify-content:space-between;font-size:13px;font-weight:600;"><span></span><span></span></div><div class="p-bar" style="height:8px;"><div class="p-fill" style="background:var(--accent);"></div></div>`;
      row.querySelectorAll("span")[0].textContent = name; row.querySelectorAll("span")[1].textContent = cnt + " Aufträge";
      row.querySelector(".p-fill").style.width = Math.round((cnt / maxP) * 100) + "%"; pb.appendChild(row);
    });
  }
  const yb = document.getElementById("statsYearBox"); yb.innerHTML = "";
  const years = Object.entries(s.by_year || {}).sort().reverse();
  if (!years.length) yb.innerHTML = '<div style="color:var(--muted);font-size:13px;">Noch keine Jahresdaten erfasst.</div>';
  else years.forEach(([yr, y]) => {
    const row = document.createElement("div"); row.className = "list-row";
    row.innerHTML = `<div class="list-meta"><div class="list-title"></div><div class="list-sub"></div></div>`;
    row.querySelector(".list-title").textContent = yr;
    row.querySelector(".list-sub").textContent = `${y.jobs || 0} Aufträge · ${y.labels || 0} Etiketten · ${y.sheets || 0} A4-Bögen · ${y.saved || 0} gespart`;
    yb.appendChild(row);
  });
  const cb = document.getElementById("statsCostBox");
  if (cb) {
    const cur = c.currency || "EUR";
    cb.innerHTML = `<div><b>Geschätzte Gesamtkosten:</b> ${(c.estimated_total ?? 0).toFixed(2)} ${cur} <span style="color:var(--muted);font-size:12px;">(Schätzung – Dokumente: ${(c.estimated_docs ?? 0).toFixed(2)} ${cur}, A4-Bögen: ${(c.estimated_sheets ?? 0).toFixed(2)} ${cur}, Etiketten: ${(c.estimated_labels ?? 0).toFixed(2)} ${cur})</span></div><div style="color:#16a34a;margin-top:4px;"><b>Geschätzte Ersparnis durch Mehrfach-Etiketten:</b> ${(c.estimated_saved ?? 0).toFixed(2)} ${cur}</div>`;
  }
}

async function loadHaStatus() { document.getElementById("haJsonBox").textContent = JSON.stringify(await (await fetch("/api/ha/status")).json(), null, 2); }
document.getElementById("refreshHaBtn").onclick = loadHaStatus;
document.getElementById("refreshQueueBtn").onclick = loadDashboardAndJobs;
document.getElementById("refreshHistBtn").onclick = loadDashboardAndJobs;
document.getElementById("histFilterStatus").onchange = loadDashboardAndJobs;

async function loadSettingsUI() {
  try {
    const d = await (await fetch("/api/settings")).json(); if (!d.ok) return; const s = d.settings || {};
    document.getElementById("setAuthEnabled").checked = !!s.auth_enabled; document.getElementById("setUsername").value = s.username || "admin";
    document.getElementById("setSessionHours").value = s.session_hours || 24; document.getElementById("setRpm").value = s.rate_limit_rpm ?? 120;
    document.getElementById("setLoginMax").value = s.login_max_attempts ?? 10; document.getElementById("setMaxPages").value = s.max_pdf_pages ?? 100;
    document.getElementById("setMaxCopies").value = s.max_copies ?? 20; document.getElementById("setSubnets").value = s.allowed_subnets || "";
    document.getElementById("setTrustProxy").checked = !!s.trust_proxy;
    document.getElementById("tokenStatusText").textContent = s.api_token_set ? ("Aktiver API-Token vorhanden (" + (s.api_token_prefix || "ph_...") + ")") : "Kein UI-API-Token aktiv.";
    document.getElementById("haUrlInput").value = s.ha_url || ""; document.getElementById("haAutoSync").checked = !!s.ha_auto_sync; document.getElementById("haNotifyErr").checked = !!s.ha_notify_errors;
    if (s.ha_token_set) document.getElementById("haConnectResult").textContent = "Home-Assistant-Token ist gespeichert.";
    document.getElementById("setCostBw").value = s.cost_per_page_bw ?? 0.03;
    document.getElementById("setCostColor").value = s.cost_per_page_color ?? 0.12;
    document.getElementById("setCostLabel").value = s.cost_per_label ?? 0.02;
    document.getElementById("setCurrency").value = s.currency || "EUR";
    document.getElementById("plUrlInput").value = s.paperless_url || "";
    if (s.paperless_token_set) document.getElementById("plStatusTxt").textContent = "Paperless-Token gespeichert.";
  } catch {}
}
document.getElementById("lanPresetBtn").onclick = () => { document.getElementById("setSubnets").value = "192.168.0.0/16,10.0.0.0/8,172.16.0.0/12,127.0.0.0/8"; };
document.getElementById("saveSettingsBtn").onclick = async () => {
  const payload = {
    auth_enabled: document.getElementById("setAuthEnabled").checked, username: document.getElementById("setUsername").value.trim(),
    session_hours: parseInt(document.getElementById("setSessionHours").value || "24", 10), current_password: document.getElementById("setCurPw").value,
    new_password: document.getElementById("setNewPw").value, rate_limit_rpm: parseInt(document.getElementById("setRpm").value || "120", 10),
    login_max_attempts: parseInt(document.getElementById("setLoginMax").value || "10", 10), max_pdf_pages: parseInt(document.getElementById("setMaxPages").value || "100", 10),
    max_copies: parseInt(document.getElementById("setMaxCopies").value || "20", 10), allowed_subnets: document.getElementById("setSubnets").value.trim(),
    trust_proxy: document.getElementById("setTrustProxy").checked,
    cost_per_page_bw: parseFloat(document.getElementById("setCostBw").value || "0.03"),
    cost_per_page_color: parseFloat(document.getElementById("setCostColor").value || "0.12"),
    cost_per_label: parseFloat(document.getElementById("setCostLabel").value || "0.02"),
    currency: document.getElementById("setCurrency").value.trim() || "EUR",
  };
  const d = await (await fetch("/api/settings", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify(payload) })).json();
  if (d.ok) { document.getElementById("setCurPw").value = ""; document.getElementById("setNewPw").value = ""; toast("Einstellungen gespeichert"); loadSettingsUI(); loadInfo(); }
  else toast(d.error || "Fehler", false);
};
document.getElementById("genTokenBtn").onclick = async () => {
  const d = await (await fetch("/api/settings/token", { method: "POST" })).json();
  if (d.ok) { document.getElementById("newTokenVal").textContent = d.token; document.getElementById("newTokenBox").style.display = "block"; loadSettingsUI(); toast("Neuer API-Token erstellt"); }
};
document.getElementById("copyTokenBtn").onclick = () => { navigator.clipboard?.writeText(document.getElementById("newTokenVal").textContent); toast("Token kopiert"); };
document.getElementById("revTokenBtn").onclick = async () => { await fetch("/api/settings/token", { method: "DELETE" }); document.getElementById("newTokenBox").style.display = "none"; loadSettingsUI(); toast("Token widerrufen"); };
document.getElementById("haConnectBtn").onclick = async () => {
  const d = await (await fetch("/api/ha/connect", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({ ha_url: document.getElementById("haUrlInput").value.trim(), ha_token: document.getElementById("haTokenInput").value.trim(), ha_auto_sync: document.getElementById("haAutoSync").checked, ha_notify_errors: document.getElementById("haNotifyErr").checked }) })).json();
  const resEl = document.getElementById("haConnectResult");
  if (d.ok) { document.getElementById("haTokenInput").value = ""; resEl.textContent = "Verbunden! Übertragene Entitäten: " + (d.pushed || []).join(", "); toast("Home Assistant verbunden!"); }
  else { resEl.textContent = d.error || "Verbindung fehlgeschlagen"; toast(d.error || "Fehler", false); }
};
document.getElementById("backupImportFile").onchange = async (e) => {
  const f = e.target.files[0]; if (!f) return;
  try {
    const d = await (await fetch("/api/backup/import", { method: "POST", headers: {"Content-Type":"application/json"}, body: await f.text() })).json();
    toast(d.ok ? "Backup wiederhergestellt" : (d.error || "Fehler"), d.ok); loadPrinters(); loadProfiles(); loadState();
  } catch { toast("Ungültige Backup-Datei", false); }
  e.target.value = "";
};
document.getElementById("cleanupHistBtn").onclick = async () => {
  const d = await (await fetch("/api/history/cleanup", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({keep: 20}) })).json();
  toast(d.ok ? ("Bereinigt (" + d.removed_files + " PDFs entfernt)") : "Fehler", d.ok); loadDashboardAndJobs();
};

document.getElementById("plTestBtn").onclick = async () => {
  const d = await (await fetch("/api/paperless/test", {
    method: "POST", headers: {"Content-Type":"application/json"},
    body: JSON.stringify({ paperless_url: document.getElementById("plUrlInput").value.trim(), paperless_token: document.getElementById("plTokenInput").value.trim(), save: true }),
  })).json();
  document.getElementById("plStatusTxt").textContent = d.message || (d.ok ? "Verbunden" : "Fehler");
  if (d.ok) document.getElementById("plTokenInput").value = "";
  toast(d.message || (d.ok ? "Verbunden" : "Fehler"), d.ok);
};

window.loadDocuments = async function() {
  const q = document.getElementById("docSearchInput")?.value.trim() || "";
  const sort = document.getElementById("docSortSel")?.value || "newest";
  const d = await (await fetch(`/api/documents?q=${encodeURIComponent(q)}&sort=${encodeURIComponent(sort)}`)).json();
  if (!d.ok) return;
  const hint = document.getElementById("docOcrHint");
  if (hint) hint.textContent = d.ocr_available ? "Lokales Tesseract OCR (DE + EN) ist aktiv." : "Hinweis: Tesseract ist auf diesem Host nicht installiert (im Docker-Image automatisch enthalten).";
  const box = document.getElementById("docArchiveList");
  box.innerHTML = "";
  if (!d.documents.length) { box.innerHTML = '<div class="card" style="color:var(--muted);">Noch keine archivierten Dokumente vorhanden.</div>'; return; }
  d.documents.forEach(doc => {
    const card = document.createElement("div"); card.className = "card";
    const thumb = doc.has_thumb ? `<img src="/api/documents/${encodeURIComponent(doc.id)}/thumb" style="width:56px;height:76px;object-fit:cover;border-radius:8px;border:1px solid var(--border);flex-shrink:0;">` : "";
    card.innerHTML = `<div style="display:flex;gap:12px;align-items:flex-start;flex-wrap:wrap;"><input type="checkbox" class="doc-merge-chk" value="${doc.id}" style="margin-top:6px;">${thumb}<div style="flex:1;min-width:200px;"><div style="font-weight:700;font-size:15px;" class="dt"></div><div style="font-size:12px;color:var(--muted);margin-top:2px;">${doc.pages} Seite(n) · ${Math.round((doc.size_bytes||0)/1024)} KB · ${doc.created_at} ${doc.ocr_chars ? "· OCR: " + doc.ocr_chars + " Zeichen" : ""}</div><div class="doc-ocr-prev" style="font-size:12px;color:var(--muted);margin-top:6px;max-height:42px;overflow:hidden;"></div><div class="doc-btns" style="display:flex;gap:6px;flex-wrap:wrap;margin-top:10px;"></div></div></div>`;
    card.querySelector(".dt").textContent = doc.title;
    if (doc.ocr_text) card.querySelector(".doc-ocr-prev").textContent = doc.ocr_text.slice(0, 180);
    const btns = card.querySelector(".doc-btns");
    const addB = (txt, fn) => { const b = document.createElement("button"); b.type="button"; b.className="mini-btn"; b.textContent=txt; b.onclick=fn; btns.appendChild(b); };
    addB("Drucken", async () => { const r = await (await fetch(`/api/documents/${encodeURIComponent(doc.id)}/print`, {method:"POST",headers:{"Content-Type":"application/json"},body:"{}"})).json(); toast(r.ok?"Gedruckt":(r.error||"Fehler"), r.ok); loadDashboardAndJobs(); });
    const dl = document.createElement("a"); dl.className="mini-btn"; dl.style.textDecoration="none"; dl.href=`/api/documents/${encodeURIComponent(doc.id)}/download`; dl.textContent="PDF"; btns.appendChild(dl);
    addB("OCR (DE+EN)", async () => { toast("Starte lokales OCR..."); const r = await (await fetch(`/api/documents/${encodeURIComponent(doc.id)}/ocr`, {method:"POST",headers:{"Content-Type":"application/json"},body:'{"lang":"deu+eng"}'})).json(); toast(r.ok?"OCR abgeschlossen":(r.error||"Fehler"), r.ok); loadDocuments(); });
    addB("OCR-Text", async () => { const val = prompt("OCR-Text bearbeiten:", doc.ocr_text || ""); if (val === null) return; await fetch(`/api/documents/${encodeURIComponent(doc.id)}`, {method:"PATCH",headers:{"Content-Type":"application/json"},body:JSON.stringify({ocr_text:val})}); loadDocuments(); });
    addB("Drehen 90°", async () => { await fetch(`/api/documents/${encodeURIComponent(doc.id)}/rotate`, {method:"POST",headers:{"Content-Type":"application/json"},body:'{"angle":90}'}); loadDocuments(); });
    addB("Aufteilen", async () => { const spec = prompt(`Welche Seiten extrahieren? (1–${doc.pages}, z. B. 1-2):`, "1"); if (!spec) return; const r = await (await fetch(`/api/documents/${encodeURIComponent(doc.id)}/split`, {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({pages:spec})})).json(); toast(r.ok?"Auszug erstellt":(r.error||"Fehler"), r.ok); loadDocuments(); });
    addB("An Paperless", async () => { const r = await (await fetch("/api/paperless/send", {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({doc_id:doc.id})})).json(); toast(r.ok?(r.message||"Gesendet"):(r.error||r.message||"Fehler"), r.ok); });
    addB("Umbenennen", async () => { const nt = prompt("Neuer Dokumentname:", doc.title); if (!nt) return; await fetch(`/api/documents/${encodeURIComponent(doc.id)}`, {method:"PATCH",headers:{"Content-Type":"application/json"},body:JSON.stringify({title:nt})}); loadDocuments(); });
    addB("Löschen", async () => { if (!confirm("Dokument endgültig löschen?")) return; await fetch(`/api/documents/${encodeURIComponent(doc.id)}`, {method:"DELETE"}); loadDocuments(); });
    box.appendChild(card);
  });
};
document.getElementById("docArchUpload").onchange = async (e) => {
  for (const f of Array.from(e.target.files || [])) {
    const fd = new FormData(); fd.append("file", f);
    await fetch("/api/documents", { method: "POST", body: fd });
  }
  e.target.value = "";
  loadDocuments();
  toast("In Dokumentenarchiv gespeichert");
};
document.getElementById("docMergeBtn").onclick = async () => {
  const ids = Array.from(document.querySelectorAll(".doc-merge-chk:checked")).map(x => x.value);
  if (ids.length < 2) return toast("Mindestens 2 Dokumente ankreuzen", false);
  const title = prompt("Name des zusammengeführten PDFs:", "Kombiniert") || "Kombiniert";
  const r = await (await fetch("/api/documents/merge", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({ids, title}) })).json();
  toast(r.ok ? "PDFs zusammengeführt!" : (r.error || "Fehler"), r.ok);
  loadDocuments();
};
document.getElementById("docSearchInput").oninput = () => { clearTimeout(window._docST); window._docST = setTimeout(loadDocuments, 220); };
document.getElementById("docSortSel").onchange = loadDocuments;

async function loadInfo() {
  try {
    const d = await (await fetch("/api/info")).json();
    document.getElementById("hostIpText").textContent = window.location.hostname || d.hostname || "localhost";
    document.getElementById("sbVersion").textContent = d.version || "v1.2.0";
    document.getElementById("aboutInfo").textContent = `Version: ${d.version} · Host: ${d.hostname} · Login-Schutz: ${d.auth_enabled ? "Aktiv" : "Deaktiviert"}`;
    document.getElementById("authBox").innerHTML = d.auth_enabled
      ? 'Login-Schutz ist <b>aktiv</b>. <form method="post" action="/auth/logout" style="display:inline;"><input type="hidden" name="_csrf" value="' + (document.querySelector('meta[name="csrf-token"]')?.content || '') + '"><button class="mini-btn" type="submit">Abmelden</button></form>'
      : 'Login-Schutz ist aktuell deaktiviert.';
  } catch {}
}

loadInfo(); loadSettingsUI(); loadProfiles(); loadState(); loadPrinters(); loadDashboardAndJobs();
</script>
<script src="/static/doc-editor.js"></script>
<script>window.PrintHubEditor?.init();</script>
</body>
</html>"""

LOGIN_HTML = """<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1">
<meta name="theme-color" content="#132544">
<title>PrintHub – Login</title>
<style>
  * { box-sizing: border-box; }
  body { margin: 0; min-height: 100vh; display: flex; align-items: center; justify-content: center; padding: 20px; font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, sans-serif; background: radial-gradient(circle at top right, #132038 0%, #0b0f17 55%); color: #f1f5f9; }
  .card { width: 100%; max-width: 380px; padding: 28px 24px; border-radius: 20px; background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.1); box-shadow: 0 20px 50px rgba(0,0,0,0.45); }
  h1 { margin: 0 0 6px; font-size: 22px; }
  p { margin: 0 0 20px; color: #94a3b8; font-size: 14px; }
  label { display: block; font-size: 13px; color: #cbd5e1; margin-bottom: 6px; }
  input { width: 100%; padding: 11px 13px; margin-bottom: 14px; border-radius: 10px; font-size: 15px; background: rgba(15,23,42,0.8); border: 1px solid rgba(255,255,255,0.14); color: #f8fafc; }
  button { width: 100%; padding: 12px; border: 0; border-radius: 12px; font-size: 15px; font-weight: 600; background: linear-gradient(135deg, #0284c7, #2563eb); color: #fff; cursor: pointer; }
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
