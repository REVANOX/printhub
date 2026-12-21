# PrintHub

**Self-hosted Universal Print Server & Shipping Label Manager (IPP / AirPrint / CUPS / Docker)**

PrintHub lets you print shipping labels, A4 documents, images, and smartphone camera scans to any IPP/AirPrint or thermal network printer over your local network — with zero cloud dependencies.

---

## Features

- **Shipping Label Grid & Thermal Formats:**
  - A4 label sheets (`2×2` 4-up, `1×2` 2-up, `2×4` 8-up, `1×1`), A5, A6, A7
  - Thermal label formats: `100×150 mm (4×6")`, `100×100 mm`, `102×152 mm`, `80×100 mm`, plus **custom mm** dimensions and configurable margins
  - Persistent slot tracking per printer & layout (reuse partially used A4 label sheets!)
- **Smart Label Analyzer (`/analyze`):**
  - Local PDF/image analysis for DHL, Hermes, DPD, UPS, Amazon, Vinted, GLS, FedEx, Deutsche Post
  - Detects format, orientation, label position, barcodes, thermal readiness, and recommends the matching profile & printer without altering original barcodes
- **Print Profiles (`/profiles`):**
  - Built-in & custom presets for standard (inkjet/laser) and thermal printers
- **Universal Document & Smartphone Scanner (`/scan/process`):**
  - Print multi-page PDFs or images with duplex, copies, page ranges, and B&W/Color selection
  - Capture documents directly from your smartphone camera with auto-crop, contrast/sharpness optimization, multi-page PDF export, and 1-tap printing
- **CUPS Queue & Job History (`/jobs`):**
  - Live CUPS queue status, cancel active jobs, retry failed jobs, reprint or download past jobs
- **Home Assistant & Savings Statistics (`/api/ha/status`, `/api/stats`):**
  - Track labels printed, A4 sheets used, and labels saved
  - Ready-to-use REST status endpoint for Home Assistant sensors & notifications
- **Security First:**
  - Optional login (`PRINTHUB_AUTH_ENABLED`), API token (`PRINTHUB_API_TOKEN`), CSRF protection, login rate limiting, optional LAN subnet allowlist (`PRINTHUB_ALLOWED_SUBNETS`), magic-byte & PDF page-limit validation

---

## Quick Start (Docker Compose)

```yaml
services:
  printhub:
    image: ghcr.io/revanox/printhub:latest
    container_name: printhub
    restart: unless-stopped
    environment:
      TZ: Europe/Berlin
      # Optional security settings:
      # PRINTHUB_AUTH_ENABLED: "true"
      # PRINTHUB_USERNAME: admin
      # PRINTHUB_PASSWORD: "change-me"
      # PRINTHUB_API_TOKEN: "optional-api-token"
      # PRINTHUB_ALLOWED_SUBNETS: "192.168.0.0/16,10.0.0.0/8,127.0.0.0/8"
    volumes:
      - ./data:/data
    ports:
      - "8095:8095"
```

```bash
docker compose up -d
```

Open `http://<HOST-IP>:8095` in your browser (or install as a PWA on iOS/Android).

---

## Home Assistant Integration Example

```yaml
rest:
  - resource: http://<HOST-IP>:8095/api/ha/status
    scan_interval: 30
    headers:
      Authorization: "Bearer <YOUR_PRINTHUB_API_TOKEN>"
    sensor:
      - name: "PrintHub Active Printer"
        value_template: "{{ value_json.active_printer.state if value_json.active_printer else 'none' }}"
      - name: "PrintHub Queue"
        value_template: "{{ value_json.queue_length }}"
      - name: "PrintHub Labels Saved"
        value_template: "{{ value_json.stats.labels_saved }}"
```

---

## Development & Tests

```bash
pip install -r requirements-dev.txt
python -m pytest -v
```

See [CHANGELOG.md](CHANGELOG.md) for release history.
