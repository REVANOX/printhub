import base64
import io

import fitz
from PIL import Image, ImageChops, ImageEnhance, ImageFilter, ImageOps

from printhub.pdf_engine import validate_upload


def _detect_paper_bbox(img: Image.Image) -> tuple[int, int, int, int] | None:
    """Locate a bright, low-saturation document sheet against a darker/colored surface."""
    small = img.copy()
    small.thumbnail((400, 400))
    sw, sh = small.size
    hsv = small.convert("HSV")
    _, s_band, v_band = hsv.split()

    # Paper is bright (V > 135) and neutral/low saturation (S < 65)
    v_px = v_band.getdata()
    s_px = s_band.getdata()
    mask_data = [255 if (v > 135 and s < 65) else 0 for v, s in zip(v_px, s_px)]
    mask = Image.new("L", (sw, sh))
    mask.putdata(mask_data)
    mask = mask.filter(ImageFilter.MedianFilter(size=5))
    bbox = mask.getbbox()
    if not bbox:
        return None
    bw, bh = bbox[2] - bbox[0], bbox[3] - bbox[1]
    if bw < sw * 0.25 or bh < sh * 0.25 or (bw > sw * 0.96 and bh > sh * 0.96):
        return None

    sx = img.width / sw
    sy = img.height / sh
    pad_x = int(img.width * 0.01)
    pad_y = int(img.height * 0.01)
    return (
        max(0, int(bbox[0] * sx) - pad_x),
        max(0, int(bbox[1] * sy) - pad_y),
        min(img.width, int(bbox[2] * sx) + pad_x),
        min(img.height, int(bbox[3] * sy) + pad_y),
    )


def _flatten_illumination(gray: Image.Image) -> Image.Image:
    """Remove uneven smartphone shadows by dividing by a blurred background estimate."""
    radius = max(15, min(60, min(gray.size) // 25))
    bg = gray.filter(ImageFilter.GaussianBlur(radius=radius))
    g_bytes = gray.tobytes()
    b_bytes = bg.tobytes()
    out = bytearray(len(g_bytes))
    for i, (gv, bv) in enumerate(zip(g_bytes, b_bytes)):
        denom = bv if bv > 24 else 24
        val = (gv * 245) // denom
        if val > 225:
            val = 255
        elif val < 45:
            val = 0
        else:
            val = min(255, int((val - 45) * 255 / 180))
        out[i] = val
    return Image.frombytes("L", gray.size, bytes(out))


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
            bbox = _detect_paper_bbox(img)
            if bbox:
                img = img.crop(bbox)

        # Limit max working dimension for fast, clean PDF output
        if max(img.size) > 2400:
            img.thumbnail((2400, 2400), Image.Resampling.LANCZOS)

        if bw:
            gray = img.convert("L")
            if enhance:
                gray = _flatten_illumination(gray)
                gray = ImageEnhance.Sharpness(gray).enhance(1.3)
            img = gray.convert("RGB")
        elif enhance:
            img = ImageOps.autocontrast(img, cutoff=1)
            img = ImageEnhance.Sharpness(img).enhance(1.3)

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
