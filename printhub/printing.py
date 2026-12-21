import os
import re
import subprocess
import tempfile

from printhub.config import PAGE_RANGE_RE
from printhub.printers import cups_queue_name, register_cups_printer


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
    register_cups_printer(printer["id"], printer["uri"])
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
        return res.returncode == 0, (res.stderr or res.stdout or "lp failed").strip()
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
