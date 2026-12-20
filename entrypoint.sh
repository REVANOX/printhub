#!/bin/sh
set -e

cupsd
sleep 2

# Pre-register saved printers (and default PRINTER_URI if present)
python3 - <<'PY'
from app import load_printers, register_cups_printer
data = load_printers()
for p in data.get("printers", []):
    register_cups_printer(p["id"], p["uri"])
PY

exec gunicorn -w 2 -b 0.0.0.0:8095 --timeout 120 app:app
