# PrintHub 🖨️

**Mobile-first Web App & Docker Container for Smart Shipping Label & A4 Document Printing (IPP / AirPrint Printers)**  
*(Deutsch / English UI included)*

PrintHub lets you print shipping labels (DHL, Hermes, DPD, UPS, Amazon, Vinted, etc.) onto multi-label sheets (e.g. **4× A6 on A4**) or thermal printers (**A6 / 100×150 mm**) directly from your phone or PC — without wasting unused labels on a sheet!

---

## ✨ Features

- **Multi-Printer Support (`⚙️ Printers`):** Works with any IPP / AirPrint network printer (Epson, HP, Brother, Canon, Kyocera, etc.). Add printers by IP/URI or scan your LAN.
- **Flexible Label Grids:**
  - `2×2` — 4× A6 labels on A4 (`210 × 297 mm`)
  - `1×2` — 2× A5 labels on A4
  - `2×4` — 8× A7 labels on A4
  - `1×1 A6` — Direct A6 / `105 × 148 mm` thermal label output
- **Synced Sheet Tracker:** Remembers which slots on your current sheet are already used across phone & PC.
- **Smart Label Processing:**
  - Auto-crops white margins from A4 shipping PDFs
  - Auto-rotates or manual rotation (`0° / 90° / 180° / 270°`)
  - Page selector & 1-tap multi-page split for multi-label PDFs
  - Black & White ink-saver mode + Barcode contrast boost
  - Live 150-DPI preview, 300-DPI print & PDF download
- **Full-Page A4 Document Mode (`📄 A4 Doc`):** Print normal PDFs or images with **Duplex (2-sided)**, **Copies (1–20)**, **Page Range**, and **B&W**.
- **Live Status & Ink Levels:** Displays real-time IPP printer state and ink/toner levels.
- **Print History (`🕒 History`):** Keeps your last 10 jobs for 1-tap reprinting or downloading.
- **PWA & Bilingual (`DE / EN`):** Installable on iOS/Android home screens as a fullscreen app.

---

## 🚀 Quick Start (Docker Compose)

```yaml
services:
  printhub:
    build: .
    container_name: printhub
    restart: unless-stopped
    environment:
      PRINTER_NAME: My Network Printer
      PRINTER_URI: ipp://192.168.1.50:631/ipp/print
    volumes:
      - ./data:/data
    ports:
      - "8095:8095"
```

```bash
docker compose up -d --build
```

Open **`http://<YOUR-SERVER-IP>:8095`** in your browser.  
*(Tip: For automatic LAN mDNS discovery via `ippfind`, you can optionally use `network_mode: host`.)*

---

## 🏠 Home Assistant Integration

You can embed PrintHub directly in Home Assistant:
1. Add a **Webpage** card or Sidebar **Iframe Panel** pointing to `http://<YOUR-SERVER-IP>:8095` (or your HTTPS reverse proxy URL).
2. Or poll `/printer_status` for JSON printer state & ink levels.
