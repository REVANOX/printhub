import io
import os
import re

import fitz
from PIL import Image, ImageChops

from printhub.pdf_engine import validate_upload
from printhub.storage import load_printers

PT_TO_MM = 25.4 / 72.0

CARRIER_RULES = [
    ("DHL", [r"\bdhl\b", r"paket\.de", r"sendungsnummer", r"\b0034\d{16}\b", r"\bJJD\d+\b"]),
    ("Hermes", [r"\bhermes\b", r"myhermes", r"hermesworld"]),
    ("DPD", [r"\bdpd\b", r"dpd\.de", r"predict"]),
    ("UPS", [r"\bups\b", r"\b1Z[0-9A-Z]{16}\b"]),
    ("Amazon", [r"\bamazon\b", r"amzn", r"amazon logistics"]),
    ("Vinted", [r"\bvinted\b", r"vinted go", r"homerr"]),
    ("GLS", [r"\bgls\b", r"gls-group"]),
    ("FedEx", [r"\bfedex\b"]),
    ("Deutsche Post", [r"deutsche post", r"internetmarke", r"warenpost"]),
]


def _detect_carrier(text: str, filename: str) -> str:
    haystack = f"{filename}\n{text}".lower()
    for carrier, patterns in CARRIER_RULES:
        for pat in patterns:
            if re.search(pat, haystack, re.IGNORECASE):
                return carrier
    return "Unknown"


def _detect_position(img: Image.Image) -> str:
    bg = Image.new("RGB", img.size, (255, 255, 255))
    diff = ImageChops.difference(img, bg).convert("L").point(lambda p: 255 if p > 18 else 0)
    bbox = diff.getbbox()
    if not bbox:
        return "full"
    x0, y0, x1, y1 = bbox
    w_ratio = (x1 - x0) / max(1, img.width)
    h_ratio = (y1 - y0) / max(1, img.height)
    if w_ratio > 0.7 and h_ratio > 0.7:
        return "full"
    cx = (x0 + x1) / (2.0 * max(1, img.width))
    cy = (y0 + y1) / (2.0 * max(1, img.height))
    if w_ratio > 0.65 and h_ratio <= 0.55:
        return "top-half" if cy < 0.5 else "bottom-half"
    horiz = "left" if cx < 0.5 else "right"
    vert = "top" if cy < 0.5 else "bottom"
    return f"{vert}-{horiz}"


def analyze_document(file_bytes: bytes, filename: str) -> dict:
    kind = validate_upload(file_bytes, filename)
    text = ""
    pages = 1
    has_barcode = False

    if kind == "pdf":
        with fitz.open(stream=file_bytes, filetype="pdf") as doc:
            pages = len(doc)
            page = doc[0]
            text = page.get_text("text") or ""
            w_mm = round(page.rect.width * PT_TO_MM, 1)
            h_mm = round(page.rect.height * PT_TO_MM, 1)
            has_barcode = bool(page.get_images()) or len(page.get_drawings()) > 15 or bool(re.search(r"\b[0-9A-Z]{10,}\b", text))
            pix = page.get_pixmap(dpi=72, alpha=False)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    else:
        with Image.open(io.BytesIO(file_bytes)) as opened:
            img = opened.convert("RGB")
            dpi_x = (opened.info.get("dpi") or (300, 300))[0] or 300
            w_mm = round(img.width * 25.4 / dpi_x, 1)
            h_mm = round(img.height * 25.4 / dpi_x, 1)
            has_barcode = True

    carrier = _detect_carrier(text, filename)
    orientation = "landscape" if w_mm > h_mm else "portrait"
    short_mm, long_mm = min(w_mm, h_mm), max(w_mm, h_mm)
    is_thermal_ready = (70 <= short_mm <= 115) and (90 <= long_mm <= 170)
    position = _detect_position(img)

    if abs(short_mm - 100) <= 6 and abs(long_mm - 150) <= 8:
        detected_format = "100x150"
    elif abs(short_mm - 100) <= 6 and abs(long_mm - 100) <= 6:
        detected_format = "100x100"
    elif abs(short_mm - 105) <= 6 and abs(long_mm - 148.5) <= 6:
        detected_format = "1x1_a6"
    elif abs(short_mm - 148) <= 8 and abs(long_mm - 210) <= 8:
        detected_format = "1x1_a5"
    else:
        detected_format = "2x2"

    printers = load_printers().get("printers", [])
    thermal_printer = next((p for p in printers if p.get("type") == "thermal"), None)
    standard_printer = next((p for p in printers if p.get("type", "standard") == "standard"), None)

    if is_thermal_ready and thermal_printer:
        rec_profile = "thermal_100x150"
        rec_printer = thermal_printer
    else:
        rec_profile = "a4_labels_4up" if carrier != "Unknown" or is_thermal_ready else "a4_doc_duplex"
        rec_printer = standard_printer or (printers[0] if printers else None)

    return {
        "ok": True,
        "kind": kind,
        "carrier": carrier,
        "pages": pages,
        "width_mm": w_mm,
        "height_mm": h_mm,
        "orientation": orientation,
        "position": position,
        "has_barcode": has_barcode,
        "thermal_ready": is_thermal_ready,
        "detected_format": detected_format,
        "recommended_profile": rec_profile,
        "recommended_printer": rec_printer,
    }
