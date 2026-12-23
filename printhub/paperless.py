"""Optional local Paperless-ngx integration (no cloud dependencies)."""
import json
import urllib.error
import urllib.request
import uuid
from urllib.parse import urlparse


def validate_paperless_url(raw: str) -> str:
    url = (raw or "").strip().rstrip("/")
    if not url or any(ch.isspace() for ch in url):
        return ""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return ""
    return url


def test_paperless_connection(base_url: str, token: str) -> tuple[bool, str]:
    url = validate_paperless_url(base_url)
    if not url:
        return False, "Ungültige Paperless-URL"
    if not token:
        return False, "Paperless API-Token fehlt"
    req = urllib.request.Request(
        f"{url}/api/documents/?page_size=1",
        headers={"Authorization": f"Token {token}", "Accept": "application/json"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            if 200 <= resp.status < 300:
                data = json.loads(resp.read().decode("utf-8"))
                cnt = data.get("count", "?")
                return True, f"Verbunden ({cnt} Dokumente in Paperless)"
            return False, f"HTTP {resp.status}"
    except urllib.error.HTTPError as e:
        return False, f"HTTP {e.code}"
    except Exception as e:
        return False, str(e)[:120]


def send_to_paperless(base_url: str, token: str, pdf_bytes: bytes, filename: str = "printhub_scan.pdf", title: str = "") -> tuple[bool, str]:
    url = validate_paperless_url(base_url)
    if not url:
        return False, "Ungültige Paperless-URL"
    if not token:
        return False, "Paperless API-Token fehlt"
    if not pdf_bytes:
        return False, "Keine PDF-Daten vorhanden"

    boundary = "----PrintHubBoundary" + uuid.uuid4().hex[:12]
    safe_name = (filename or "printhub_scan.pdf").replace('"', "_")
    parts = []
    if title:
        safe_title = title.replace("\r", " ").replace("\n", " ")[:80]
        parts.append(
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"title\"\r\n\r\n{safe_title}\r\n".encode("utf-8")
        )
    parts.append(
        (
            f"--{boundary}\r\n"
            f"Content-Disposition: form-data; name=\"document\"; filename=\"{safe_name}\"\r\n"
            f"Content-Type: application/pdf\r\n\r\n"
        ).encode("utf-8")
        + pdf_bytes
        + f"\r\n--{boundary}--\r\n".encode("utf-8")
    )
    body = b"".join(parts)

    req = urllib.request.Request(
        f"{url}/api/documents/post_document/",
        data=body,
        headers={
            "Authorization": f"Token {token}",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            if 200 <= resp.status < 300:
                task_id = resp.read().decode("utf-8", errors="ignore").strip().strip('"')
                return True, f"An Paperless gesendet (Task {task_id[:12]})" if task_id else "An Paperless gesendet"
            return False, f"HTTP {resp.status}"
    except urllib.error.HTTPError as e:
        return False, f"HTTP {e.code}"
    except Exception as e:
        return False, str(e)[:120]
