import io
import json
import re
from unittest.mock import patch

import fitz
import pytest
from PIL import Image

from printhub import create_app


def make_test_pdf(pages: int = 1) -> bytes:
    with fitz.open() as doc:
        for i in range(pages):
            page = doc.new_page(width=200, height=300)
            page.insert_text((20, 40), f"Label {i + 1}")
        return doc.tobytes()


def make_test_png(color=(20, 120, 220)) -> bytes:
    img = Image.new("RGB", (120, 80), color)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.delenv("PRINTHUB_AUTH_ENABLED", raising=False)
    monkeypatch.delenv("PRINTHUB_PASSWORD", raising=False)
    monkeypatch.delenv("PRINTHUB_PASSWORD_HASH", raising=False)
    monkeypatch.delenv("PRINTHUB_API_TOKEN", raising=False)
    monkeypatch.delenv("PRINTHUB_ALLOWED_SUBNETS", raising=False)
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


def test_health_and_pwa(client):
    assert client.get("/health").get_json() == {"ok": True}
    assert client.get("/manifest.webmanifest").status_code == 200
    assert client.get("/icon-192.png").status_code == 200
    assert client.get("/icon-512.png").status_code == 200


def test_uri_validation_and_printers_crud(client):
    bad = client.post("/printers", json={"uri": "http://192.168.1.50/evil", "name": "Bad"})
    assert bad.status_code == 400

    bad_cmd = client.post("/printers", json={"uri": "ipp://192.168.1.50;rm -rf /", "name": "Bad"})
    assert bad_cmd.status_code == 400

    with patch("printhub.routes.register_cups_printer") as reg:
        ok = client.post("/printers", json={"uri": "192.168.1.50", "name": "Epson"})
        assert ok.status_code == 200
        pid = ok.get_json()["printer"]["id"]
        assert ok.get_json()["printer"]["uri"] == "ipp://192.168.1.50:631/ipp/print"
        reg.assert_called_once()

    printers = client.get("/printers").get_json()
    assert len(printers["printers"]) == 1
    assert client.post("/printers/active", json={"id": pid}).status_code == 200

    with patch("printhub.routes.unregister_cups_printer"):
        assert client.delete(f"/printers/{pid}").status_code == 200
    assert client.get("/printers").get_json()["printers"] == []


def test_upload_validation_rejects_spoofed_files_and_page_limits(client, monkeypatch):
    bad_pdf = client.post(
        "/pdf_info",
        data={"file": (io.BytesIO(b"NOT_A_PDF"), "fake.pdf")},
        content_type="multipart/form-data",
    )
    assert bad_pdf.status_code == 400

    bad_img = client.post(
        "/doc_preview",
        data={"file": (io.BytesIO(b"not-a-png"), "fake.png")},
        content_type="multipart/form-data",
    )
    assert bad_img.status_code == 400

    monkeypatch.setenv("PRINTHUB_MAX_PDF_PAGES", "2")
    too_many = client.post(
        "/pdf_info",
        data={"file": (io.BytesIO(make_test_pdf(pages=3)), "big.pdf")},
        content_type="multipart/form-data",
    )
    assert too_many.status_code == 400


def test_preview_download_and_print_flow(client):
    pdf_bytes = make_test_pdf(pages=1)
    meta = json.dumps([{"idx": 0, "slot": 1, "page": 1, "rot": "auto", "name": "DHL"}])

    prev = client.post(
        "/preview",
        data={"meta": meta, "layout": "2x2", "file_0": (io.BytesIO(pdf_bytes), "dhl.pdf")},
        content_type="multipart/form-data",
    )
    assert prev.status_code == 200
    assert prev.get_json()["ok"] is True
    assert len(prev.get_json()["preview"]) > 100

    dl = client.post(
        "/download",
        data={"meta": meta, "layout": "2x2", "file_0": (io.BytesIO(pdf_bytes), "dhl.pdf")},
        content_type="multipart/form-data",
    )
    assert dl.status_code == 200
    assert dl.data.startswith(b"%PDF-")

    with patch("printhub.routes.register_cups_printer"):
        client.post("/printers", json={"uri": "192.168.1.50", "name": "Epson"})

    with patch("printhub.routes.send_to_lp", return_value=(True, "request id is ph-1")) as mock_lp:
        pr = client.post(
            "/print",
            data={"meta": meta, "layout": "2x2", "file_0": (io.BytesIO(pdf_bytes), "dhl.pdf")},
            content_type="multipart/form-data",
        )
        assert pr.status_code == 200
        assert pr.get_json()["used_slots"] == [1]
        mock_lp.assert_called_once()

    hist = client.get("/history").get_json()["history"]
    assert len(hist) == 1
    jid = hist[0]["id"]
    assert client.get(f"/history/download/{jid}").status_code == 200
    with patch("printhub.routes.send_to_lp", return_value=(True, "ok")):
        assert client.post(f"/history/reprint/{jid}").status_code == 200


def test_doc_preview_and_print_png(client):
    png = make_test_png()
    prev = client.post(
        "/doc_preview",
        data={"file": (io.BytesIO(png), "scan.png")},
        content_type="multipart/form-data",
    )
    assert prev.status_code == 200
    assert prev.get_json()["pages"] == 1

    with patch("printhub.routes.register_cups_printer"):
        client.post("/printers", json={"uri": "192.168.1.50", "name": "Epson"})

    with patch("printhub.routes.send_to_lp", return_value=(True, "ok")):
        pr = client.post(
            "/doc_print",
            data={"file": (io.BytesIO(png), "scan.png"), "bw": "1", "copies": "2"},
            content_type="multipart/form-data",
        )
        assert pr.status_code == 200


def test_auth_csrf_and_api_token(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("PRINTHUB_AUTH_ENABLED", "true")
    monkeypatch.setenv("PRINTHUB_USERNAME", "admin")
    monkeypatch.setenv("PRINTHUB_PASSWORD", "s3cret-pass")
    monkeypatch.setenv("PRINTHUB_API_TOKEN", "api-tok-123")
    app = create_app()
    app.config["TESTING"] = True
    c = app.test_client()

    assert c.get("/health").status_code == 200
    assert c.get("/").status_code == 302
    assert c.get("/printers").status_code == 401

    # API token bypasses session & CSRF
    assert c.get("/printers", headers={"Authorization": "Bearer api-tok-123"}).status_code == 200

    # Login page provides CSRF token
    login_page = c.get("/auth/login").get_data(as_text=True)
    m = re.search(r'name="_csrf" value="([^"]+)"', login_page)
    assert m
    csrf = m.group(1)

    # Wrong password returns 401
    bad_login = c.post("/auth/login", data={"_csrf": csrf, "username": "admin", "password": "wrong"})
    assert bad_login.status_code == 401

    # Valid login redirects to /
    ok_login = c.post("/auth/login", data={"_csrf": csrf, "username": "admin", "password": "s3cret-pass"})
    assert ok_login.status_code == 302
    assert c.get("/printers").status_code == 200

    # POST without CSRF token is rejected with 403
    no_csrf = c.post("/state/reset", json={"layout": "2x2"})
    assert no_csrf.status_code == 403

    # POST with valid CSRF token succeeds
    with_csrf = c.post("/state/reset", json={"layout": "2x2"}, headers={"X-CSRF-Token": csrf})
    assert with_csrf.status_code == 200


def test_allowed_subnets(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("PRINTHUB_ALLOWED_SUBNETS", "192.168.0.0/16")
    app = create_app()
    app.config["TESTING"] = True
    c = app.test_client()

    assert c.get("/health", environ_base={"REMOTE_ADDR": "8.8.8.8"}).status_code == 403
    assert c.get("/health", environ_base={"REMOTE_ADDR": "192.168.1.25"}).status_code == 200
