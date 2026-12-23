# Changelog

## v1.2.0 (2026-12-23)

### Added
- **HD Photo Scanner & OpenCV.js Pipeline (`printhub/static/doc-editor.js`):** Primary high-resolution photo capture (`capture="environment"`), OpenCV 800px edge detection (`GaussianBlur 5×5` → `Canny 50/150` → `Dilate 3×3` → `findContours` → `approxPolyDP 2%` → convex quad ≥ 20%), `jscanify` comparison toggle, `cv.warpPerspective` at full original resolution, `GaussianBlur(sigma=25)` + `cv.divide(..., 255)` shadow removal, zoom loupe, and multi-page tray.
- **Local Document Archive, PDF Tools & Tesseract OCR (`printhub/documents.py`):** SQLite-backed document archive (`printhub_docs.db`), thumbnails, full-text search & sorting, PDF merge/split/rotate/reorder/metadata via PyMuPDF, and local `tesseract-ocr` (`deu` + `eng`) with searchable PDF text-layer generation.
- **Printable Test Page (`POST /printers/<id>/testpage`):** One-click test page per printer in Printer Management.
- **Configurable Cost Estimation (`printhub/stats.py`):** Estimated B&W/color/label costs and savings clearly labeled as estimates.
- **Optional Paperless-ngx Integration (`printhub/paperless.py`):** Configure URL + token in Settings, test connection, and send scanned or archived PDFs via `POST /api/documents/post_document/`.
- **HTTPS Reverse Proxy Example:** Added `compose.caddy.yml` and `Caddyfile.example` for automatic HTTPS on smartphone cameras.
- **Queue & History Cleanup (`DELETE /jobs/<id>`, `POST /jobs/clear`):** Delete individual jobs or clear completed/all history from UI and API.

### Fixed
- **Full-Width Desktop Dashboard (`printhub/static/dashboard.css`):** Removed `1320px` max-width cap so the dashboard fills widescreen desktop monitors cleanly.
- **Printer Management UX:** Renamed inactive printer button from `"Aktiv"` to `"Als Standard"` and added a green `"Standard ✓"` badge to the active printer.

## v1.1.0 (2026-12-21)

### Added
- **Smart Document Scanner (`printhub/static/scanner-live.js`):** Live browser camera scanner with rear-camera selection (`facingMode: environment`), continuous autofocus wait, 2D Laplacian focus gate, Otsu + Morphological Closing document detection, 4-edge boundary contrast guard (`hasBoundaryContrast`), and outward safety margin to prevent clipped headers.
- **Scanner Post-Processing & Modes:** Bilinear perspective warp, 2D Integral-Image adaptive thresholding (`Schwarz-Weiß Dokument`), `Magic Color` (CamScanner-style white background + vivid logos), and flattened `Graustufen`.
- **Manual Crop & Touch Handles:** PDF-crop-style darkened outer mask, 4 draggable corner handles, 4 draggable edge-midpoint bars, and a live magnifier loupe while dragging corners.
- **Photo Upload Scanner Pipeline:** Uploaded images are automatically routed through the same smart scanner pipeline (with EXIF orientation support) and open directly in the interactive review UI; removed `capture="environment"` from `#scanInput` for full photo-library access.
- **Real IPP Printer Icons (`/printers/<pid>/icon`):** Automatically extracts and caches `printer-icons` PNGs directly from connected IPP/AirPrint printers with SSRF host validation, falling back to expanded model-based printer images.
- **Redesigned Dashboard UI:** New sidebar dashboard layout (Light/Dark theme), visual KPI cards, printer overview cards, stats charts, and SVG icons.
- **Settings, Token & Home Assistant Sync:** Full Settings view with UI API token management, rate limiting, backup/export, and 1-click Home Assistant sync.

### Fixed
- **iOS Safari Camera Preview:** Switched portrait camera constraints to native 3:4 (`1080×1440`) inside a full-width `aspect-ratio: 3/4` container with `autoplay playsinline webkit-playsinline muted` and `object-fit: cover` overlay mapping to remove black bars and excessive zoom.
- **Home Assistant YAML Snippet:** Fixed Jinja2 `UndefinedError` for `value_json` on `GET /`.
- **Stats Tab:** Replaced raw JSON dump with visual KPI cards, charts, and printer breakdown.

## v1.0.0 (2026-12-21)

### Added
- **Modular Architecture (`printhub/`):** Split monolithic app into `config`, `security`, `storage`, `printers`, `pdf_engine`, `printing`, `jobs`, `label_analyzer`, `scanner`, `stats`, `routes`, and `ui`.
- **Security & Hardening:** Optional login (`PRINTHUB_AUTH_ENABLED`), Bearer/API key support (`PRINTHUB_API_TOKEN`), CSRF protection, login rate limiting, optional LAN subnet restriction (`PRINTHUB_ALLOWED_SUBNETS`), magic-byte upload validation, decompression-bomb and PDF page-count limits.
- **Extended Formats & Profiles:** Added A4 1×1, A5, A7, thermal formats (`100×150 mm`, `100×100 mm`, `102×152 mm`, `80×100 mm`), custom mm dimensions, adjustable margins, printer types (`standard` / `thermal`), and saved print profiles (`/profiles`).
- **CUPS Queue & Persistent Jobs:** Live CUPS queue monitoring, job cancellation (`POST /jobs/<id>/cancel`), failed-job retry (`POST /jobs/<id>/retry`), and persistent job history up to 200 entries.
- **Smart Label Analyzer (`POST /analyze`):** Local detection of shipping carriers (DHL, Hermes, DPD, UPS, Amazon, Vinted, GLS, FedEx, Deutsche Post), label dimensions, position, barcodes, thermal readiness, and automatic profile/printer recommendations without modifying original barcodes.
- **Smartphone Scanner (`POST /scan/process`):** Mobile photo capture, auto-crop, contrast/sharpness enhancement, B&W document mode, multi-page PDF export, and direct printing.
- **Home Assistant & Savings Stats:** Added `GET /api/ha/status` and `GET /api/stats` tracking labels printed, A4 sheets used, and labels saved.
- **Testing & CI:** Added `pytest` suite (`tests/test_printhub.py`) and CI gate before Docker builds.
