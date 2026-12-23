"""Optional local Paperless-ngx integration (no cloud dependencies)."""
import json
import urllib.error
import urllib.request
import uuid
from urllib.parse import quote_plus, urlparse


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


def list_paperless_documents(
    base_url: str, token: str, query: str = "", page: int = 1, page_size: int = 25
) -> tuple[bool, dict | str]:
    url = validate_paperless_url(base_url)
    if not url:
        return False, "Ungültige Paperless-URL"
    if not token:
        return False, "Paperless API-Token fehlt"
    page = max(1, int(page or 1))
    page_size = max(1, min(100, int(page_size or 25)))
    endpoint = f"{url}/api/documents/?page={page}&page_size={page_size}&ordering=-created"
    if (query or "").strip():
        endpoint += f"&query={quote_plus(query.strip())}"
    req = urllib.request.Request(
        endpoint,
        headers={"Authorization": f"Token {token}", "Accept": "application/json"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            if not (200 <= resp.status < 300):
                return False, f"HTTP {resp.status}"
            data = json.loads(resp.read().decode("utf-8"))
            docs = []
            for item in data.get("results", []):
                docs.append({
                    "id": item.get("id"),
                    "title": item.get("title") or item.get("original_file_name") or f"Dokument #{item.get('id')}",
                    "original_file_name": item.get("original_file_name") or "",
                    "created": (item.get("created") or item.get("added") or "")[:19].replace("T", " "),
                    "page_count": item.get("page_count") or 1,
                })
            return True, {
                "count": data.get("count", len(docs)),
                "has_next": bool(data.get("next")),
                "has_prev": bool(data.get("previous")),
                "documents": docs,
            }
    except urllib.error.HTTPError as e:
        return False, f"HTTP {e.code}"
    except Exception as e:
        return False, str(e)[:120]


def fetch_paperless_document_pdf(base_url: str, token: str, doc_id: int) -> tuple[bool, bytes | str, str]:
    url = validate_paperless_url(base_url)
    if not url or not token:
        return False, "Paperless nicht konfiguriert", "document.pdf"
    req = urllib.request.Request(
        f"{url}/api/documents/{int(doc_id)}/download/",
        headers={"Authorization": f"Token {token}"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            if not (200 <= resp.status < 300):
                return False, f"HTTP {resp.status}", "document.pdf"
            cd = resp.headers.get("Content-Disposition", "")
            fname = f"paperless_{int(doc_id)}.pdf"
            if 'filename="' in cd:
                fname = cd.split('filename="', 1)[1].split('"', 1)[0] or fname
            return True, resp.read(), fname
    except urllib.error.HTTPError as e:
        return False, f"HTTP {e.code}", "document.pdf"
    except Exception as e:
        return False, str(e)[:120], "document.pdf"


def fetch_paperless_thumbnail(base_url: str, token: str, doc_id: int) -> tuple[bool, bytes, str]:
    url = validate_paperless_url(base_url)
    if not url or not token:
        return False, b"", "image/webp"
    req = urllib.request.Request(
        f"{url}/api/documents/{int(doc_id)}/thumb/",
        headers={"Authorization": f"Token {token}"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            if 200 <= resp.status < 300:
                ctype = resp.headers.get("Content-Type", "image/webp")
                return True, resp.read(), ctype
            return False, b"", "image/webp"
    except Exception:
        return False, b"", "image/webp"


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


def list_paperless_documents(
    base_url: str, token: str, query: str = "", page: int = 1, page_size: int = 25
) -> tuple[bool, dict | str]:
    url = validate_paperless_url(base_url)
    if not url:
        return False, "Ungültige Paperless-URL"
    if not token:
        return False, "Paperless API-Token fehlt"
    page = max(1, int(page or 1))
    page_size = max(1, min(100, int(page_size or 25)))
    endpoint = f"{url}/api/documents/?page={page}&page_size={page_size}&ordering=-created"
    if (query or "").strip():
        endpoint += f"&query={quote_plus(query.strip())}"
    req = urllib.request.Request(
        endpoint,
        headers={"Authorization": f"Token {token}", "Accept": "application/json"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            if not (200 <= resp.status < 300):
                return False, f"HTTP {resp.status}"
            data = json.loads(resp.read().decode("utf-8"))
            docs = []
            for item in data.get("results", []):
                docs.append({
                    "id": item.get("id"),
                    "title": item.get("title") or item.get("original_file_name") or f"Dokument #{item.get('id')}",
                    "original_file_name": item.get("original_file_name") or "",
                    "created": (item.get("created") or item.get("added") or "")[:19].replace("T", " "),
                    "page_count": item.get("page_count") or 1,
                })
            return True, {
                "count": data.get("count", len(docs)),
                "has_next": bool(data.get("next")),
                "has_prev": bool(data.get("previous")),
                "documents": docs,
            }
    except urllib.error.HTTPError as e:
        return False, f"HTTP {e.code}"
    except Exception as e:
        return False, str(e)[:120]


def fetch_paperless_document_pdf(base_url: str, token: str, doc_id: int) -> tuple[bool, bytes | str, str]:
    url = validate_paperless_url(base_url)
    if not url or not token:
        return False, "Paperless nicht konfiguriert", "document.pdf"
    req = urllib.request.Request(
        f"{url}/api/documents/{int(doc_id)}/download/",
        headers={"Authorization": f"Token {token}"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            if not (200 <= resp.status < 300):
                return False, f"HTTP {resp.status}", "document.pdf"
            cd = resp.headers.get("Content-Disposition", "")
            fname = f"paperless_{int(doc_id)}.pdf"
            if 'filename="' in cd:
                fname = cd.split('filename="', 1)[1].split('"', 1)[0] or fname
            return True, resp.read(), fname
    except urllib.error.HTTPError as e:
        return False, f"HTTP {e.code}", "document.pdf"
    except Exception as e:
        return False, str(e)[:120], "document.pdf"


def fetch_paperless_thumbnail(base_url: str, token: str, doc_id: int) -> tuple[bool, bytes, str]:
    url = validate_paperless_url(base_url)
    if not url or not token:
        return False, b"", "image/webp"
    req = urllib.request.Request(
        f"{url}/api/documents/{int(doc_id)}/thumb/",
        headers={"Authorization": f"Token {token}"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            if 200 <= resp.status < 300:
                ctype = resp.headers.get("Content-Type", "image/webp")
                return True, resp.read(), ctype
            return False, b"", "image/webp"
    except Exception:
        return False, b"", "image/webp"
