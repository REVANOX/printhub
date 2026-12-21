# Changelog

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
