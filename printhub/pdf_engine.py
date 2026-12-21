import base64
import io
import json
import os

import fitz  # PyMuPDF
from PIL import Image, ImageChops, ImageDraw, ImageOps

from printhub.config import MAX_IMAGE_PIXELS, get_max_pdf_pages, mm_to_px, resolve_layout
from printhub.security import clean_text

Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS

ALLOWED_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tif", ".tiff"}
ALLOWED_EXTS = {".pdf"} | ALLOWED_IMAGE_EXTS


def validate_upload(file_bytes: bytes, filename: str) -> str:
    if not file_bytes:
        raise ValueError("Empty file")
    ext = os.path.splitext((filename or "").lower())[1]
    if ext not in ALLOWED_EXTS:
        raise ValueError("Unsupported file type")

    if ext == ".pdf":
        if not file_bytes[:1024].lstrip().startswith(b"%PDF-"):
            raise ValueError("Invalid PDF header")
        with fitz.open(stream=file_bytes, filetype="pdf") as doc:
            pages = len(doc)
            if pages <= 0:
                raise ValueError("Empty PDF")
            if pages > get_max_pdf_pages():
                raise ValueError(f"PDF exceeds maximum of {get_max_pdf_pages()} pages")
        return "pdf"

    head = file_bytes[:16]
    is_img = (
        head.startswith(b"\x89PNG\r\n\x1a\n")
        or head.startswith(b"\xff\xd8\xff")
        or (head[:4] == b"RIFF" and head[8:12] == b"WEBP")
        or head.startswith(b"GIF8")
        or head.startswith(b"BM")
        or head.startswith(b"II*\x00")
        or head.startswith(b"MM\x00*")
    )
    if not is_img:
        raise ValueError("Invalid image file")
    with Image.open(io.BytesIO(file_bytes)) as img:
        img.verify()
    return "image"


def get_pdf_page_count(file_bytes: bytes) -> int:
    if not file_bytes or not file_bytes[:1024].lstrip().startswith(b"%PDF-"):
        raise ValueError("Invalid PDF header")
    with fitz.open(stream=file_bytes, filetype="pdf") as doc:
        pages = len(doc)
        if pages > get_max_pdf_pages():
            raise ValueError(f"PDF exceeds maximum of {get_max_pdf_pages()} pages")
        return max(1, pages)


def render_label_image(
    file_bytes: bytes,
    filename: str,
    page_num: int,
    autocrop: bool,
    rot: str,
    bw: bool,
    contrast: bool,
    dpi: int = 300,
) -> Image.Image:
    kind = validate_upload(file_bytes, filename)
    if kind == "pdf":
        with fitz.open(stream=file_bytes, filetype="pdf") as doc:
            idx = max(0, min(page_num - 1, len(doc) - 1))
            pix = doc[idx].get_pixmap(dpi=dpi, alpha=False)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    else:
        with Image.open(io.BytesIO(file_bytes)) as opened:
            img = opened.convert("RGB")

    if autocrop:
        bg = Image.new("RGB", img.size, (255, 255, 255))
        diff = ImageChops.difference(img, bg).convert("L").point(lambda p: 255 if p > 18 else 0)
        bbox = diff.getbbox()
        if bbox:
            pad = max(6, int(15 * (dpi / 300)))
            img = img.crop((
                max(0, bbox[0] - pad),
                max(0, bbox[1] - pad),
                min(img.width, bbox[2] + pad),
                min(img.height, bbox[3] + pad),
            ))

    if rot == "auto":
        if img.width > img.height:
            img = img.rotate(90, expand=True)
    elif rot in ("90", "180", "270"):
        img = img.rotate(-int(rot), expand=True)

    if bw:
        gray = img.convert("L")
        if contrast:
            gray = ImageOps.autocontrast(gray, cutoff=1)
        img = gray.convert("RGB")
    elif contrast:
        img = ImageOps.autocontrast(img, cutoff=1)
    return img


def compose_batch(form, files, preview_only: bool = False):
    try:
        meta = json.loads(form.get("meta", "[]"))
        if not isinstance(meta, list) or len(meta) > 36:
            raise ValueError("Invalid metadata")
    except Exception:
        raise ValueError("Invalid metadata")

    layout_key = form.get("layout", "2x2")
    custom_w_mm = float(form.get("custom_w_mm", 0) or 0)
    custom_h_mm = float(form.get("custom_h_mm", 0) or 0)
    cols = int(form.get("cols", 1) or 1)
    rows = int(form.get("rows", 1) or 1)
    orientation = form.get("orientation", "portrait")
    lay = resolve_layout(layout_key, custom_w_mm, custom_h_mm, cols, rows, orientation)

    bw = form.get("bw", "1") == "1"
    contrast = form.get("contrast", "1") == "1"
    autocrop = form.get("autocrop", "1") == "1"
    scale_pct = max(50, min(100, int(form.get("scale", 98)))) / 100.0
    margin_mm = max(0.0, min(25.0, float(form.get("margin_mm", 4.0) or 4.0)))

    dpi = 150 if preview_only else 300
    cw = max(1, lay["w"] // 2) if preview_only else lay["w"]
    ch = max(1, lay["h"] // 2) if preview_only else lay["h"]
    margin = mm_to_px(margin_mm, dpi=dpi)

    canvas = Image.new("RGB", (cw, ch), (255, 255, 255))
    qw, qh = cw // lay["cols"], ch // lay["rows"]
    max_w = max(10, int((qw - 2 * margin) * scale_pct))
    max_h = max(10, int((qh - 2 * margin) * scale_pct))

    slots_used, names = [], []
    max_slot = lay["cols"] * lay["rows"]
    for item in meta:
        idx = int(item.get("idx", -1))
        f = files.get(f"file_{idx}")
        if not f:
            continue
        slot = max(1, min(max_slot, int(item.get("slot", 1))))
        page_num = int(item.get("page", 1))
        rot = str(item.get("rot", "auto"))
        names.append(clean_text(item.get("name", f.filename or "Label"), 40))
        label = render_label_image(f.read(), f.filename or "label.pdf", page_num, autocrop, rot, bw, contrast, dpi=dpi)

        s = min(max_w / label.width, max_h / label.height)
        new_w, new_h = max(1, int(label.width * s)), max(1, int(label.height * s))
        resized = label.resize((new_w, new_h), Image.Resampling.LANCZOS)

        col = (slot - 1) % lay["cols"]
        row = (slot - 1) // lay["cols"]
        ox = col * qw + (qw - new_w) // 2
        oy = row * qh + (qh - new_h) // 2
        canvas.paste(resized, (ox, oy))
        slots_used.append(slot)

    if preview_only:
        prev = canvas.copy()
        prev.thumbnail((700, 1000))
        draw = ImageDraw.Draw(prev)
        for c in range(1, lay["cols"]):
            x = (prev.width * c) // lay["cols"]
            draw.line([(x, 0), (x, prev.height)], fill=(180, 195, 210), width=2)
        for r in range(1, lay["rows"]):
            y = (prev.height * r) // lay["rows"]
            draw.line([(0, y), (prev.width, y)], fill=(180, 195, 210), width=2)
        pbuf = io.BytesIO()
        prev.save(pbuf, format="PNG")
        return None, base64.b64encode(pbuf.getvalue()).decode("ascii"), slots_used, bw, names, layout_key, lay["media"]

    img_buf = io.BytesIO()
    canvas.save(img_buf, format="PNG")
    with fitz.open() as pdf:
        p = pdf.new_page(width=lay["pt_w"], height=lay["pt_h"])
        p.insert_image(fitz.Rect(0, 0, lay["pt_w"], lay["pt_h"]), stream=img_buf.getvalue())
        return pdf.tobytes(), None, slots_used, bw, names, layout_key, lay["media"]


def render_doc_preview(raw: bytes, filename: str):
    kind = validate_upload(raw, filename)
    if kind == "pdf":
        with fitz.open(stream=raw, filetype="pdf") as doc:
            pages = len(doc)
            pix = doc[0].get_pixmap(dpi=120, alpha=False)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    else:
        pages = 1
        with Image.open(io.BytesIO(raw)) as opened:
            img = opened.convert("RGB")
            img.thumbnail((700, 1000))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return pages, base64.b64encode(buf.getvalue()).decode("ascii")


def build_doc_pdf(raw: bytes, filename: str, bw: bool) -> bytes:
    kind = validate_upload(raw, filename)
    if kind == "pdf":
        return raw
    with Image.open(io.BytesIO(raw)) as opened:
        img = opened.convert("L" if bw else "RGB").convert("RGB")
    ibuf = io.BytesIO()
    img.save(ibuf, format="PNG")
    with fitz.open() as pdf:
        pg = pdf.new_page(width=595.28, height=841.89)
        pg.insert_image(fitz.Rect(20, 20, 575.28, 821.89), stream=ibuf.getvalue(), keep_proportion=True)
        return pdf.tobytes()


def make_icon(size: int) -> bytes:
    img = Image.new("RGBA", (size, size), (14, 165, 233, 255))
    draw = ImageDraw.Draw(img)
    pad = size // 8
    draw.rounded_rectangle([pad, pad, size - pad, size - pad], radius=size // 6, fill=(15, 23, 42, 255))
    w = size
    draw.rounded_rectangle([w * 0.25, w * 0.36, w * 0.75, w * 0.64], radius=w // 20, fill=(56, 189, 248, 255))
    draw.rectangle([w * 0.34, w * 0.22, w * 0.66, w * 0.36], fill=(241, 245, 249, 255))
    draw.rectangle([w * 0.34, w * 0.56, w * 0.66, w * 0.78], fill=(241, 245, 249, 255))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
