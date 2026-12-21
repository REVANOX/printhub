import base64
import io

import fitz
from PIL import Image, ImageChops, ImageEnhance, ImageFilter, ImageOps

from printhub.pdf_engine import validate_upload


def _auto_crop_document(img: Image.Image) -> Image.Image:
    gray = img.convert("L").filter(ImageFilter.GaussianBlur(radius=3))
    w, h = gray.size
    border_samples = []
    for x in range(0, w, max(1, w // 20)):
        border_samples.append(gray.getpixel((x, 2)))
        border_samples.append(gray.getpixel((x, h - 3)))
    bg_val = sum(border_samples) // max(1, len(border_samples))
    bg = Image.new("L", (w, h), bg_val)
    diff = ImageChops.difference(gray, bg).point(lambda p: 255 if p > 28 else 0)
    bbox = diff.getbbox()
    if not bbox:
        return img
    bw = bbox[2] - bbox[0]
    bh = bbox[3] - bbox[1]
    if bw < w * 0.25 or bh < h * 0.25:
        return img
    pad = max(8, int(min(w, h) * 0.015))
    return img.crop((
        max(0, bbox[0] - pad),
        max(0, bbox[1] - pad),
        min(w, bbox[2] + pad),
        min(h, bbox[3] + pad),
    ))


def process_scan_pages(pages_data: list[dict], bw: bool = True, enhance: bool = True, autocrop: bool = True) -> tuple[bytes, str, int]:
    if not pages_data:
        raise ValueError("No scan images provided")
    if len(pages_data) > 30:
        raise ValueError("Maximum 30 scan pages per document")

    processed_imgs: list[Image.Image] = []
    for item in pages_data:
        raw = item["bytes"]
        fname = item.get("filename") or "scan.jpg"
        kind = validate_upload(raw, fname)
        if kind == "pdf":
            with fitz.open(stream=raw, filetype="pdf") as doc:
                pix = doc[0].get_pixmap(dpi=200, alpha=False)
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        else:
            with Image.open(io.BytesIO(raw)) as opened:
                img = ImageOps.exif_transpose(opened).convert("RGB")

        rot = str(item.get("rot", "0"))
        if rot in ("90", "180", "270"):
            img = img.rotate(-int(rot), expand=True)

        if autocrop:
            img = _auto_crop_document(img)

        if enhance:
            img = ImageOps.autocontrast(img, cutoff=1)
            img = ImageEnhance.Sharpness(img).enhance(1.35)

        if bw:
            img = img.convert("L").convert("RGB")

        processed_imgs.append(img)

    prev = processed_imgs[0].copy()
    prev.thumbnail((700, 1000))
    pbuf = io.BytesIO()
    prev.save(pbuf, format="PNG")
    preview_b64 = base64.b64encode(pbuf.getvalue()).decode("ascii")

    with fitz.open() as pdf:
        for img in processed_imgs:
            ibuf = io.BytesIO()
            img.save(ibuf, format="JPEG", quality=88)
            pg = pdf.new_page(width=595.28, height=841.89)
            pg.insert_image(fitz.Rect(20, 20, 575.28, 821.89), stream=ibuf.getvalue(), keep_proportion=True)
        pdf_bytes = pdf.tobytes()

    return pdf_bytes, preview_b64, len(processed_imgs)
