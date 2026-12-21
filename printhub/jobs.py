import re
import subprocess

from printhub.storage import load_history, save_history_list

_CUPS_ID_RE = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")


def get_cups_active_queue():
    jobs = []
    try:
        res = subprocess.run(["lpstat", "-W", "not-completed", "-o"], capture_output=True, text=True, timeout=5)
        if res.returncode == 0:
            for line in res.stdout.splitlines():
                parts = line.split()
                if parts:
                    jobs.append({
                        "cups_job_id": parts[0],
                        "owner": parts[1] if len(parts) > 1 else "",
                        "size": parts[2] if len(parts) > 2 else "",
                        "raw": line.strip(),
                    })
    except Exception:
        pass
    return jobs


def cancel_cups_job(cups_job_id: str):
    if not cups_job_id or not _CUPS_ID_RE.fullmatch(cups_job_id):
        return False, "Invalid CUPS job ID"
    try:
        res = subprocess.run(["cancel", cups_job_id], capture_output=True, text=True, timeout=5)
        return res.returncode == 0, (res.stderr or res.stdout or "cancelled").strip()
    except Exception:
        return False, "Cancel command unavailable"


def update_job_status(job_id: str, status: str, error: str = ""):
    hist = load_history()
    updated = None
    for entry in hist:
        if entry.get("id") == job_id:
            entry["status"] = status
            if error:
                entry["error"] = error[:120]
            updated = entry
            break
    if updated is not None:
        save_history_list(hist)
    return updated
