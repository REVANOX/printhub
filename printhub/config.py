import os
import re

MM_TO_PT = 72.0 / 25.4


def mm_to_px(mm: float, dpi: int = 300) -> int:
    return max(1, int(round(mm * dpi / 25.4)))


def mm_to_pt(mm: float) -> float:
    return round(mm * MM_TO_PT, 2)


A4_W, A4_H = 2480, 3508  # 210x297mm @ 300 DPI
A6_W, A6_H = 1240, 1754  # 105x148.5mm @ 300 DPI
MARGIN = 47              # ~4mm safe printer margin

LAYOUTS = {
    "2x2": {"label": "A4 · 2×2 (4 Etiketten)", "cols": 2, "rows": 2, "w_mm": 210.0, "h_mm": 297.0, "w": A4_W, "h": A4_H, "pt_w": 595.28, "pt_h": 841.89, "media": "A4"},
    "1x2": {"label": "A4 · 1×2 (2 Etiketten)", "cols": 1, "rows": 2, "w_mm": 210.0, "h_mm": 297.0, "w": A4_W, "h": A4_H, "pt_w": 595.28, "pt_h": 841.89, "media": "A4"},
    "2x4": {"label": "A4 · 2×4 (8 Etiketten)", "cols": 2, "rows": 4, "w_mm": 210.0, "h_mm": 297.0, "w": A4_W, "h": A4_H, "pt_w": 595.28, "pt_h": 841.89, "media": "A4"},
    "1x1_a4": {"label": "A4 · 1×1 (Vollseite)", "cols": 1, "rows": 1, "w_mm": 210.0, "h_mm": 297.0, "w": A4_W, "h": A4_H, "pt_w": 595.28, "pt_h": 841.89, "media": "A4"},
    "1x1_a5": {"label": "A5 · 1×1 (148×210 mm)", "cols": 1, "rows": 1, "w_mm": 148.0, "h_mm": 210.0, "w": mm_to_px(148), "h": mm_to_px(210), "pt_w": mm_to_pt(148), "pt_h": mm_to_pt(210), "media": "A5"},
    "1x1_a6": {"label": "A6 · 1×1 (105×148 mm)", "cols": 1, "rows": 1, "w_mm": 105.0, "h_mm": 148.5, "w": A6_W, "h": A6_H, "pt_w": 297.64, "pt_h": 420.94, "media": "A6"},
    "1x1_a7": {"label": "A7 · 1×1 (74×105 mm)", "cols": 1, "rows": 1, "w_mm": 74.0, "h_mm": 105.0, "w": mm_to_px(74), "h": mm_to_px(105), "pt_w": mm_to_pt(74), "pt_h": mm_to_pt(105), "media": "A7"},
    "100x150": {"label": "Thermo · 100×150 mm (4×6\")", "cols": 1, "rows": 1, "w_mm": 100.0, "h_mm": 150.0, "w": mm_to_px(100), "h": mm_to_px(150), "pt_w": mm_to_pt(100), "pt_h": mm_to_pt(150), "media": "om_100x150mm_100x150mm", "thermal": True},
    "100x100": {"label": "Thermo · 100×100 mm", "cols": 1, "rows": 1, "w_mm": 100.0, "h_mm": 100.0, "w": mm_to_px(100), "h": mm_to_px(100), "pt_w": mm_to_pt(100), "pt_h": mm_to_pt(100), "media": "om_100x100mm_100x100mm", "thermal": True},
    "102x152": {"label": "Thermo · 102×152 mm (4×6\" US)", "cols": 1, "rows": 1, "w_mm": 102.0, "h_mm": 152.0, "w": mm_to_px(102), "h": mm_to_px(152), "pt_w": mm_to_pt(102), "pt_h": mm_to_pt(152), "media": "na_index-4x6_4x6in", "thermal": True},
    "80x100": {"label": "Thermo · 80×100 mm", "cols": 1, "rows": 1, "w_mm": 80.0, "h_mm": 100.0, "w": mm_to_px(80), "h": mm_to_px(100), "pt_w": mm_to_pt(80), "pt_h": mm_to_pt(100), "media": "om_80x100mm_80x100mm", "thermal": True},
}

JOB_ID_RE = re.compile(r"^[a-f0-9]{10}$")
PRINTER_ID_RE = re.compile(r"^[a-zA-Z0-9_-]{1,24}$")
PROFILE_ID_RE = re.compile(r"^[a-zA-Z0-9_-]{1,32}$")
HOST_RE = re.compile(r"^[a-zA-Z0-9._-]+$")
PAGE_RANGE_RE = re.compile(r"^\d+(-\d+)?(,\d+(-\d+)?)*$")

MAX_HISTORY = 200
MAX_IMAGE_PIXELS = 40_000_000


def resolve_layout(
    layout_key: str,
    custom_w_mm: float = 0,
    custom_h_mm: float = 0,
    cols: int = 1,
    rows: int = 1,
    orientation: str = "portrait",
) -> dict:
    if layout_key == "custom" and custom_w_mm >= 20 and custom_h_mm >= 20:
        w_mm = max(20.0, min(500.0, float(custom_w_mm)))
        h_mm = max(20.0, min(500.0, float(custom_h_mm)))
        c = max(1, min(6, int(cols or 1)))
        r = max(1, min(6, int(rows or 1)))
        base = {
            "label": f"Custom {int(w_mm)}×{int(h_mm)} mm",
            "cols": c,
            "rows": r,
            "w_mm": w_mm,
            "h_mm": h_mm,
            "w": mm_to_px(w_mm),
            "h": mm_to_px(h_mm),
            "pt_w": mm_to_pt(w_mm),
            "pt_h": mm_to_pt(h_mm),
            "media": f"Custom.{int(round(w_mm))}x{int(round(h_mm))}mm",
        }
    else:
        base = dict(LAYOUTS.get(layout_key, LAYOUTS["2x2"]))

    if orientation == "landscape" and base["w"] < base["h"]:
        base["w"], base["h"] = base["h"], base["w"]
        base["pt_w"], base["pt_h"] = base["pt_h"], base["pt_w"]
        base["w_mm"], base["h_mm"] = base["h_mm"], base["w_mm"]
        base["cols"], base["rows"] = base["rows"], base["cols"]
    return base


def get_data_dir() -> str:
    return os.environ.get("DATA_DIR", "/data")


def get_max_content_length() -> int:
    mb = int(os.environ.get("PRINTHUB_MAX_UPLOAD_MB", "60"))
    return max(1, min(250, mb)) * 1024 * 1024


def get_max_pdf_pages() -> int:
    env_val = os.environ.get("PRINTHUB_MAX_PDF_PAGES", "").strip()
    if env_val:
        return max(1, min(1000, int(env_val)))
    try:
        from printhub.settings_store import load_settings
        return max(1, min(1000, int(load_settings().get("max_pdf_pages", 100))))
    except Exception:
        return 100
