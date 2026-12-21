import json
import os
import re
import subprocess
import tempfile
import urllib.request
from urllib.parse import urlparse

from printhub.config import PAGE_RANGE_RE
from printhub.printers import cups_queue_name, register_cups_printer

_REQ_ID_RE = re.compile(r"request id is ([A-Za-z0-9_.-]+)")


def extract_cups_job_id(output: str) -> str:
    m = _REQ_ID_RE.search(output or "")
    return m.group(1) if m else ""


def send_to_lp(
    pdf_bytes: bytes,
    printer: dict,
    bw: bool = False,
    duplex: bool = False,
    copies: int = 1,
    page_ranges: str = "",
    media: str = "A4",
):
    if not printer:
        return False, "No printer configured"
    uri = printer.get("uri", "")
    if uri.startswith("fichero://"):
        parsed = urlparse(uri)
        port = parsed.port or 8096
        url = f"http://{parsed.hostname}:{port}/print?copies={max(1, min(10, copies))}&bw={1 if bw else 0}"
        try:
            req = urllib.request.Request(
                url,
                data=pdf_bytes,
                headers={"Content-Type": "application/pdf", "User-Agent": "PrintHub/1.1"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=120) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            if body.get("ok"):
                return True, f"BLE printed {body.get('pages', 1)} page(s)"
            return False, body.get("error") or "BLE bridge error"
        except Exception as exc:
            return False, f"BLE bridge error: {exc}"
    register_cups_printer(printer["id"], uri)
    q = cups_queue_name(printer["id"])
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(pdf_bytes)
        tmp_path = tmp.name
    try:
        cmd = ["lp", "-d", q, "-n", str(max(1, min(20, copies))), "-o", f"media={media}", "-o", "fit-to-page"]
        cmd += ["-o", "print-color-mode=monochrome" if bw else "print-color-mode=color"]
        cmd += ["-o", "sides=two-sided-long-edge" if duplex else "sides=one-sided"]
        cleaned_pages = re.sub(r"\s+", "", page_ranges or "")
        if cleaned_pages and PAGE_RANGE_RE.fullmatch(cleaned_pages):
            cmd += ["-P", cleaned_pages]
        cmd += ["--", tmp_path]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
        msg = (res.stdout or res.stderr or "lp failed").strip()
        return res.returncode == 0, msg
    except subprocess.TimeoutExpired:
        return False, "Printer command timed out"
    except FileNotFoundError:
        return False, "CUPS lp command not available"
    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
