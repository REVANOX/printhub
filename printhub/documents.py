"""Local SQLite Document Archive, PDF Tools (PyMuPDF), and local Tesseract OCR."""
import io
import os
import re
import shutil
import sqlite3
import subprocess
import tempfile
import uuid
from datetime import datetime

import fitz
from PIL import Image, ImageOps

from printhub.config import get_data_dir
from printhub.pdf_engine import validate_upload
from printhub.security import clean_text

DOC_ID_RE = re.compile(r"^[a-zA-Z0-9_-]{4,32}$")
ALLOWED_OCR_LANGS = {"deu", "eng", "deu+eng", "eng+deu"}


def _docs_dir() -> str:
    d = os.path.join(get_data_dir(), "docs")
    os.makedirs(d, exist_ok=True)
    os.makedirs(os.path.join(d, "thumbs"), exist_ok=True)
    return d


def _db_path() -> str:
    return os.path.join(get_data_dir(), "printhub_docs.db")


def get_doc_pdf_path(doc_id: str) -> str:
    return os.path.join(_docs_dir(), f"{doc_id}.pdf")


def get_doc_thumb_path(doc_id: str) -> str:
    return os.path.join(_docs_dir(), "thumbs", f"{doc_id}.png")


def _connect() -> sqlite3.Connection:
    os.makedirs(get_data_dir(), exist_ok=True)
    conn = sqlite3.connect(_db_path(), timeout=10)
    conn.row_factory = sqlite3.Row
    _migrate(conn)
    return conn


def _migrate(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_version (
            version INTEGER NOT NULL
        )
        """
    )
    row = conn.execute("SELECT version FROM schema_version LIMIT 1").fetchone()
    ver = int(row["version"]) if row else 0
    if ver < 1:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                filename TEXT NOT NULL,
                pages INTEGER NOT NULL DEFAULT 1,
                size_bytes INTEGER NOT NULL DEFAULT 0,
                ocr_text TEXT NOT NULL DEFAULT '',
                ocr_lang TEXT NOT NULL DEFAULT '',
                source TEXT NOT NULL DEFAULT 'upload',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute("DELETE FROM schema_version")
        conn.execute("INSERT INTO schema_version (version) VALUES (1)")
        conn.commit()


def _to_pdf_bytes(raw: bytes, filename: str) -> tuple[bytes, int]:
    kind = validate_upload(raw, filename)
    if kind == "pdf":
        with fitz.open(stream=raw, filetype="pdf") as doc:
            pages = len(doc)
        return raw, pages
    with Image.open(io.BytesIO(raw)) as opened:
        img = ImageOps.exif_transpose(opened).convert("RGB")
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=92)
        with fitz.open() as pdf:
            w_pt = 595.28
            h_pt = max(100.0, w_pt * (img.height / max(1, img.width)))
            pg = pdf.new_page(width=w_pt, height=h_pt)
            pg.insert_image(fitz.Rect(0, 0, w_pt, h_pt), stream=buf.getvalue(), keep_proportion=True)
            return pdf.tobytes(), 1


def _render_thumbnail(pdf_bytes: bytes, thumb_path: str) -> None:
    try:
        with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:
            if len(doc) < 1:
                return
            pix = doc[0].get_pixmap(dpi=72, alpha=False)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            img.thumbnail((240, 340), Image.Resampling.LANCZOS)
            img.save(thumb_path, format="PNG")
    except Exception:
        pass


def _row_to_dict(row: sqlite3.Row) -> dict:
    d = dict(row)
    d["has_thumb"] = os.path.isfile(get_doc_thumb_path(d["id"]))
    d["ocr_chars"] = len(d.get("ocr_text") or "")
    return d


def save_document(raw: bytes, filename: str, title: str = "", source: str = "upload") -> dict:
    pdf_bytes, pages = _to_pdf_bytes(raw, filename)
    doc_id = uuid.uuid4().hex[:12]
    clean_name = clean_text(filename or "dokument.pdf", 80) or "dokument.pdf"
    if not clean_name.lower().endswith(".pdf"):
        clean_name = os.path.splitext(clean_name)[0] + ".pdf"
    clean_title = clean_text(title or os.path.splitext(clean_name)[0], 80) or "Dokument"
    now = datetime.now().isoformat(timespec="seconds")

    pdf_path = get_doc_pdf_path(doc_id)
    with open(pdf_path, "wb") as f:
        f.write(pdf_bytes)
    _render_thumbnail(pdf_bytes, get_doc_thumb_path(doc_id))

    # Extract any existing embedded PDF text immediately
    embedded_text = ""
    try:
        with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:
            embedded_text = "\n".join(pg.get_text("text").strip() for pg in doc if pg.get_text("text").strip()).strip()
    except Exception:
        pass

    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO documents (id, title, filename, pages, size_bytes, ocr_text, ocr_lang, source, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (doc_id, clean_title, clean_name, pages, len(pdf_bytes), embedded_text[:50000], "", clean_text(source, 24), now, now),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
        return _row_to_dict(row)


def list_documents(query: str = "", sort: str = "newest") -> list[dict]:
    order = {
        "newest": "created_at DESC",
        "oldest": "created_at ASC",
        "name": "LOWER(title) ASC",
    }.get(sort, "created_at DESC")
    q = (query or "").strip().lower()
    with _connect() as conn:
        if q:
            like = f"%{q}%"
            rows = conn.execute(
                f"SELECT * FROM documents WHERE LOWER(title) LIKE ? OR LOWER(ocr_text) LIKE ? OR LOWER(filename) LIKE ? ORDER BY {order}",
                (like, like, like),
            ).fetchall()
        else:
            rows = conn.execute(f"SELECT * FROM documents ORDER BY {order}").fetchall()
        return [_row_to_dict(r) for r in rows]


def get_document(doc_id: str) -> dict | None:
    if not DOC_ID_RE.fullmatch(doc_id or ""):
        return None
    with _connect() as conn:
        row = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
        return _row_to_dict(row) if row else None


def rename_document(doc_id: str, new_title: str) -> dict | None:
    title = clean_text(new_title, 80)
    if not title or not DOC_ID_RE.fullmatch(doc_id or ""):
        return None
    now = datetime.now().isoformat(timespec="seconds")
    with _connect() as conn:
        cur = conn.execute("UPDATE documents SET title = ?, updated_at = ? WHERE id = ?", (title, now, doc_id))
        conn.commit()
        if cur.rowcount == 0:
            return None
        row = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
        return _row_to_dict(row)


def update_ocr_text(doc_id: str, ocr_text: str) -> dict | None:
    if not DOC_ID_RE.fullmatch(doc_id or ""):
        return None
    now = datetime.now().isoformat(timespec="seconds")
    text = (ocr_text or "")[:50000]
    with _connect() as conn:
        cur = conn.execute("UPDATE documents SET ocr_text = ?, updated_at = ? WHERE id = ?", (text, now, doc_id))
        conn.commit()
        if cur.rowcount == 0:
            return None
        row = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
        return _row_to_dict(row)


def delete_document(doc_id: str) -> bool:
    if not DOC_ID_RE.fullmatch(doc_id or ""):
        return False
    with _connect() as conn:
        cur = conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
        conn.commit()
        if cur.rowcount == 0:
            return False
    for path in (get_doc_pdf_path(doc_id), get_doc_thumb_path(doc_id)):
        if os.path.isfile(path):
            try:
                os.remove(path)
            except OSError:
                pass
    return True


def _refresh_doc_pdf(doc_id: str, pdf_bytes: bytes) -> dict | None:
    with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:
        pages = len(doc)
    pdf_path = get_doc_pdf_path(doc_id)
    with open(pdf_path, "wb") as f:
        f.write(pdf_bytes)
    _render_thumbnail(pdf_bytes, get_doc_thumb_path(doc_id))
    now = datetime.now().isoformat(timespec="seconds")
    with _connect() as conn:
        conn.execute(
            "UPDATE documents SET pages = ?, size_bytes = ?, updated_at = ? WHERE id = ?",
            (pages, len(pdf_bytes), now, doc_id),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
        return _row_to_dict(row) if row else None


def get_pdf_metadata(doc_id: str) -> dict | None:
    doc_info = get_document(doc_id)
    if not doc_info:
        return None
    pdf_path = get_doc_pdf_path(doc_id)
    with fitz.open(pdf_path) as doc:
        page_sizes = [
            {
                "page": i + 1,
                "width_mm": round(pg.rect.width * 25.4 / 72.0, 1),
                "height_mm": round(pg.rect.height * 25.4 / 72.0, 1),
                "rotation": pg.rotation,
            }
            for i, pg in enumerate(doc)
        ]
        meta = dict(doc.metadata or {})
    return {
        "id": doc_id,
        "title": doc_info["title"],
        "pages": doc_info["pages"],
        "size_bytes": doc_info["size_bytes"],
        "metadata": meta,
        "page_sizes": page_sizes,
    }


def rotate_document(doc_id: str, angle: int = 90, page_num: int | None = None) -> dict | None:
    if not get_document(doc_id):
        return None
    angle = int(angle) % 360
    pdf_path = get_doc_pdf_path(doc_id)
    with fitz.open(pdf_path) as doc:
        for i, pg in enumerate(doc):
            if page_num is None or (i + 1) == page_num:
                pg.set_rotation((pg.rotation + angle) % 360)
        out = doc.tobytes()
    return _refresh_doc_pdf(doc_id, out)


def reorder_or_delete_pages(doc_id: str, keep_pages: list[int]) -> dict | None:
    if not get_document(doc_id):
        return None
    pdf_path = get_doc_pdf_path(doc_id)
    with fitz.open(pdf_path) as doc:
        zero_based = [p - 1 for p in keep_pages if 1 <= p <= len(doc)]
        if not zero_based:
            raise ValueError("Mindestens eine gültige Seite erforderlich")
        doc.select(zero_based)
        out = doc.tobytes()
    return _refresh_doc_pdf(doc_id, out)


def split_document(doc_id: str, pages_spec: str) -> dict:
    parent = get_document(doc_id)
    if not parent:
        raise ValueError("Dokument nicht gefunden")
    pdf_path = get_doc_pdf_path(doc_id)
    with fitz.open(pdf_path) as src:
        total = len(src)
        selected = []
        for part in (pages_spec or "").split(","):
            part = part.strip()
            if not part:
                continue
            if "-" in part:
                a, b = part.split("-", 1)
                lo, hi = max(1, int(a)), min(total, int(b))
                selected.extend(range(lo - 1, hi))
            else:
                p = int(part)
                if 1 <= p <= total:
                    selected.append(p - 1)
        if not selected:
            raise ValueError("Keine gültigen Seiten angegeben")
        with fitz.open() as out_doc:
            for idx in selected:
                out_doc.insert_pdf(src, from_page=idx, to_page=idx)
            out_bytes = out_doc.tobytes()
    return save_document(out_bytes, f"{parent['title']}_split.pdf", title=f"{parent['title']} (Auszug)", source="split")


def merge_documents(doc_ids: list[str], title: str = "Zusammengeführtes PDF") -> dict:
    if len(doc_ids) < 2:
        raise ValueError("Mindestens 2 Dokumente zum Zusammenführen wählen")
    with fitz.open() as merged:
        for did in doc_ids:
            if not get_document(did):
                raise ValueError(f"Dokument {did} nicht gefunden")
            with fitz.open(get_doc_pdf_path(did)) as src:
                merged.insert_pdf(src)
        out_bytes = merged.tobytes()
    return save_document(out_bytes, "merged.pdf", title=title, source="merge")


def tesseract_available() -> bool:
    return shutil.which("tesseract") is not None


def run_ocr_on_document(doc_id: str, lang: str = "deu+eng") -> dict:
    doc_info = get_document(doc_id)
    if not doc_info:
        raise ValueError("Dokument nicht gefunden")
    if lang not in ALLOWED_OCR_LANGS:
        lang = "deu+eng"

    pdf_path = get_doc_pdf_path(doc_id)
    if not tesseract_available():
        # Graceful fallback: extract any embedded PDF text without failing hard
        with fitz.open(pdf_path) as doc:
            txt = "\n".join(pg.get_text("text").strip() for pg in doc if pg.get_text("text").strip()).strip()
        if not txt:
            raise RuntimeError("Tesseract OCR ist auf diesem System nicht installiert (im Docker-Image enthalten)")
        updated = update_ocr_text(doc_id, txt)
        return {"doc": updated, "searchable_pdf": False, "engine": "pymupdf-text"}

    extracted_parts = []
    with fitz.open(pdf_path) as src, fitz.open() as searchable_pdf, tempfile.TemporaryDirectory() as tmpdir:
        for idx, page in enumerate(src):
            pix = page.get_pixmap(dpi=200, alpha=False)
            img_path = os.path.join(tmpdir, f"p_{idx}.png")
            pix.save(img_path)

            # Extract plain text
            txt_res = subprocess.run(
                ["tesseract", img_path, "stdout", "-l", lang],
                capture_output=True, text=True, timeout=30,
            )
            if txt_res.returncode != 0 and "+" in lang:
                txt_res = subprocess.run(
                    ["tesseract", img_path, "stdout", "-l", "eng"],
                    capture_output=True, text=True, timeout=30,
                )
            if txt_res.returncode == 0 and txt_res.stdout.strip():
                extracted_parts.append(txt_res.stdout.strip())

            # Build searchable PDF page with invisible text layer
            out_base = os.path.join(tmpdir, f"ocr_{idx}")
            pdf_res = subprocess.run(
                ["tesseract", img_path, out_base, "-l", lang, "pdf"],
                capture_output=True, timeout=30,
            )
            if pdf_res.returncode == 0 and os.path.isfile(out_base + ".pdf"):
                with fitz.open(out_base + ".pdf") as ocr_pg_doc:
                    searchable_pdf.insert_pdf(ocr_pg_doc)
            else:
                searchable_pdf.insert_pdf(src, from_page=idx, to_page=idx)

        new_pdf_bytes = searchable_pdf.tobytes()

    _refresh_doc_pdf(doc_id, new_pdf_bytes)
    full_text = "\n\n".join(extracted_parts).strip()[:50000]
    now = datetime.now().isoformat(timespec="seconds")
    with _connect() as conn:
        conn.execute(
            "UPDATE documents SET ocr_text = ?, ocr_lang = ?, updated_at = ? WHERE id = ?",
            (full_text, lang, now, doc_id),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
        return {"doc": _row_to_dict(row), "searchable_pdf": True, "engine": f"tesseract:{lang}"}
