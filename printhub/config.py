import os
import re

A4_W, A4_H = 2480, 3508  # 210x297mm @ 300 DPI
A6_W, A6_H = 1240, 1754  # 105x148.5mm @ 300 DPI
MARGIN = 47              # ~4mm safe printer margin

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

MAX_HISTORY = 10
MAX_IMAGE_PIXELS = 40_000_000


def get_data_dir() -> str:
    return os.environ.get("DATA_DIR", "/data")


def get_max_content_length() -> int:
    mb = int(os.environ.get("PRINTHUB_MAX_UPLOAD_MB", "60"))
    return max(1, min(250, mb)) * 1024 * 1024


def get_max_pdf_pages() -> int:
    return max(1, min(1000, int(os.environ.get("PRINTHUB_MAX_PDF_PAGES", "100"))))
