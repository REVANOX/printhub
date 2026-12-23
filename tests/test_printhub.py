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
    home = client.get("/")
    assert home.status_code == 200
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


def test_extended_and_custom_formats(client):
    fmts = client.get("/formats").get_json()["formats"]
    for key in ("2x2", "1x2", "2x4", "1x1_a5", "1x1_a6", "1x1_a7", "100x150", "100x100", "102x152", "80x100"):
        assert key in fmts

    pdf_bytes = make_test_pdf(pages=1)
    meta = json.dumps([{"idx": 0, "slot": 1, "page": 1, "rot": "auto", "name": "Thermo"}])
    dl = client.post(
        "/download",
        data={
            "meta": meta,
            "layout": "custom",
            "custom_w_mm": "100",
            "custom_h_mm": "150",
            "margin_mm": "2",
            "file_0": (io.BytesIO(pdf_bytes), "thermo.pdf"),
        },
        content_type="multipart/form-data",
    )
    assert dl.status_code == 200
    with fitz.open(stream=dl.data, filetype="pdf") as out_doc:
        rect = out_doc[0].rect
        assert abs(rect.width - 283.46) < 1.5
        assert abs(rect.height - 425.20) < 1.5


def test_profiles_printer_types_and_jobs_queue(client):
    # Add thermal printer & update type/default
    with patch("printhub.routes.register_cups_printer"):
        res = client.post("/printers", json={"uri": "192.168.1.77", "name": "Zebra", "type": "thermal"})
        assert res.status_code == 200
        pid = res.get_json()["printer"]["id"]
        assert res.get_json()["printer"]["type"] == "thermal"

    upd = client.patch(f"/printers/{pid}", json={"name": "Zebra GK420", "type": "thermal", "is_default": True})
    assert upd.status_code == 200
    assert upd.get_json()["printer"]["name"] == "Zebra GK420"

    with patch("printhub.routes.query_printer_status", return_value={"id": pid, "ok": True, "online": True, "state": "idle", "inks": [], "paper": "ok"}):
        all_st = client.get("/printers/status").get_json()
        assert all_st["ok"] is True
        assert len(all_st["printers"]) == 1

    # Profiles CRUD
    profs = client.get("/profiles").get_json()["profiles"]
    assert any(p["id"] == "thermal_100x150" for p in profs)
    created = client.post("/profiles", json={"name": "Mein Thermo", "layout": "100x150", "printer_type": "thermal", "margin_mm": 1.5})
    assert created.status_code == 200
    prof_id = created.get_json()["profile"]["id"]
    assert client.delete(f"/profiles/{prof_id}").status_code == 200

    # Failed print -> saved with status=failed -> retry succeeds -> cancel
    pdf_bytes = make_test_pdf(pages=1)
    meta = json.dumps([{"idx": 0, "slot": 1, "page": 1, "rot": "auto", "name": "RetryLabel"}])
    with patch("printhub.routes.send_to_lp", return_value=(False, "Printer offline")):
        fail_res = client.post(
            "/print",
            data={"meta": meta, "layout": "100x150", "file_0": (io.BytesIO(pdf_bytes), "r.pdf")},
            content_type="multipart/form-data",
        )
        assert fail_res.status_code == 500

    with patch("printhub.routes.get_cups_active_queue", return_value=[]):
        jobs_data = client.get("/jobs").get_json()
    assert len(jobs_data["jobs"]) == 1
    jid = jobs_data["jobs"][0]["id"]
    assert jobs_data["jobs"][0]["status"] == "failed"

    with patch("printhub.routes.send_to_lp", return_value=(True, "request id is ph_Zebra-12")):
        retry_res = client.post(f"/jobs/{jid}/retry")
        assert retry_res.status_code == 200
        assert retry_res.get_json()["job"]["status"] == "completed"

    with patch("printhub.routes.cancel_cups_job", return_value=(True, "cancelled")):
        cancel_res = client.post(f"/jobs/{jid}/cancel")
        assert cancel_res.status_code == 200
        assert cancel_res.get_json()["job"]["status"] == "cancelled"


def test_label_analyzer_carrier_and_thermal_detection(client):
    with patch("printhub.routes.register_cups_printer"):
        client.post("/printers", json={"uri": "192.168.1.77", "name": "Zebra", "type": "thermal"})

    with fitz.open() as doc:
        p = doc.new_page(width=283.46, height=425.20)  # 100x150 mm
        p.insert_text((20, 40), "DHL Paket Sendungsnummer 00340434161094012345")
        dhl_pdf = doc.tobytes()

    res = client.post(
        "/analyze",
        data={"file": (io.BytesIO(dhl_pdf), "dhl_label.pdf")},
        content_type="multipart/form-data",
    )
    assert res.status_code == 200
    data = res.get_json()
    assert data["carrier"] == "DHL"
    assert data["thermal_ready"] is True
    assert data["detected_format"] == "100x150"
    assert data["recommended_profile"] == "thermal_100x150"
    assert data["recommended_printer"]["name"] == "Zebra"


def test_scanner_stats_and_ha_status(client):
    png1 = make_test_png((250, 250, 250))
    png2 = make_test_png((220, 230, 240))

    prev = client.post(
        "/scan/process",
        data={"file_0": (io.BytesIO(png1), "s1.png"), "file_1": (io.BytesIO(png2), "s2.png"), "action": "preview"},
        content_type="multipart/form-data",
    )
    assert prev.status_code == 200
    assert prev.get_json()["pages"] == 2

    dl = client.post(
        "/scan/process",
        data={"file_0": (io.BytesIO(png1), "s1.png"), "action": "download"},
        content_type="multipart/form-data",
    )
    assert dl.status_code == 200
    assert dl.data.startswith(b"%PDF-")

    with patch("printhub.routes.register_cups_printer"):
        client.post("/printers", json={"uri": "192.168.1.50", "name": "Epson"})

    pdf_bytes = make_test_pdf(pages=1)
    meta = json.dumps([
        {"idx": 0, "slot": 1, "page": 1, "rot": "auto", "name": "L1"},
        {"idx": 1, "slot": 2, "page": 1, "rot": "auto", "name": "L2"},
    ])
    with patch("printhub.routes.send_to_lp", return_value=(True, "request id is ph_Epson-1")):
        pr = client.post(
            "/print",
            data={
                "meta": meta,
                "layout": "2x2",
                "file_0": (io.BytesIO(pdf_bytes), "l1.pdf"),
                "file_1": (io.BytesIO(pdf_bytes), "l2.pdf"),
            },
            content_type="multipart/form-data",
        )
        assert pr.status_code == 200

    stats = client.get("/api/stats").get_json()["stats"]
    assert stats["labels_printed"] == 2
    assert stats["a4_sheets_used"] == 1
    assert stats["labels_saved"] == 1

    with patch("printhub.routes.query_printer_status", return_value={"id": "x", "name": "Epson", "online": True, "state": "idle", "inks": [], "paper": "ok"}), \
         patch("printhub.routes.get_cups_active_queue", return_value=[]):
        ha = client.get("/api/ha/status").get_json()
        assert ha["ok"] is True
        assert ha["online_printers"] == 1
        assert ha["stats"]["labels_saved"] == 1


def test_api_info_and_paperless_scan_crop(client):
    info = client.get("/api/info").get_json()
    assert info["ok"] is True
    assert info["version"] == "v1.2.0"

    # Simulate a dark wooden desk with a bright white paper sheet in the middle
    img = Image.new("RGB", (300, 300), (80, 50, 30))
    for x in range(60, 240):
        for y in range(40, 260):
            img.putpixel((x, y), (235, 235, 235))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")

    res = client.post(
        "/scan/process",
        data={"file_0": (io.BytesIO(buf.getvalue()), "desk_scan.jpg"), "action": "preview"},
        content_type="multipart/form-data",
    )
    assert res.status_code == 200
    assert res.get_json()["pages"] == 1


def test_ui_settings_api_token_rate_limit_backup_and_ha_connect(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.delenv("PRINTHUB_AUTH_ENABLED", raising=False)
    monkeypatch.delenv("PRINTHUB_PASSWORD", raising=False)
    monkeypatch.delenv("PRINTHUB_PASSWORD_HASH", raising=False)
    monkeypatch.delenv("PRINTHUB_API_TOKEN", raising=False)
    app = create_app()
    app.config["TESTING"] = True
    c = app.test_client()

    from printhub.security import _REQ_TIMESTAMPS
    _REQ_TIMESTAMPS.clear()

    # Set password + enable auth via UI settings
    res = c.post("/api/settings", json={"username": "revan", "new_password": "my-strong-password", "auth_enabled": True, "rate_limit_rpm": 50})
    assert res.status_code == 200
    s = res.get_json()["settings"]
    assert s["auth_enabled"] is True
    assert s["password_set"] is True
    assert "password_hash" not in s

    # Unauthenticated request now blocked
    assert c.get("/api/settings").status_code == 401

    # Login via /auth/login
    lp = c.get("/auth/login").get_data(as_text=True)
    csrf = re.search(r'name="_csrf" value="([^"]+)"', lp).group(1)
    assert c.post("/auth/login", data={"_csrf": csrf, "username": "revan", "password": "my-strong-password"}).status_code == 302

    # Generate UI API token & authenticate with Bearer
    tok_res = c.post("/api/settings/token", headers={"X-CSRF-Token": csrf})
    assert tok_res.status_code == 200
    raw_tok = tok_res.get_json()["token"]
    assert raw_tok.startswith("ph_")

    c2 = app.test_client()
    assert c2.get("/api/settings", headers={"Authorization": f"Bearer {raw_tok}"}).status_code == 200

    # Backup export & import
    exp = c2.get("/api/backup/export", headers={"Authorization": f"Bearer {raw_tok}"})
    assert exp.status_code == 200
    imp = c2.post("/api/backup/import", data=exp.data, content_type="application/json", headers={"Authorization": f"Bearer {raw_tok}"})
    assert imp.status_code == 200

    # 1-Click HA connect
    with patch("printhub.routes.push_ha_states", return_value=(True, ["sensor.printhub_active_printer"], "OK")):
        ha_res = c2.post(
            "/api/ha/connect",
            json={"ha_url": "https://ha.example.com", "ha_token": "ha-long-lived-tok", "ha_auto_sync": True},
            headers={"Authorization": f"Bearer {raw_tok}"},
        )
        assert ha_res.status_code == 200
        assert ha_res.get_json()["settings"]["ha_token_set"] is True
        assert "ha_token" not in ha_res.get_json()["settings"]

    # Revoke token -> Bearer no longer works
    assert c.delete("/api/settings/token", headers={"X-CSRF-Token": csrf}).status_code == 200
    assert c2.get("/api/settings", headers={"Authorization": f"Bearer {raw_tok}"}).status_code == 401


def test_static_assets_and_printer_model_image_resolution(client):
    for asset in (
        "/static/dashboard.css",
        "/static/icons.js",
        "/static/doc-editor.js",
        "/static/vendor/jscanify.js",
        "/static/vendor/opencv.js",
        "/static/img/epson-ecotank.png",
        "/static/img/brother-ql820nwb.png",
        "/static/img/zebra-zd220.png",
        "/static/img/printer-ready.png",
    ):
        assert client.get(asset).status_code == 200

    from printhub.printers import resolve_printer_image
    assert resolve_printer_image("Epson ET-3950", "EPSON ET-3950 Series", "standard") == "/static/img/epson-ecotank.png"
    assert resolve_printer_image("Label", "Brother QL-820NWB", "thermal") == "/static/img/brother-ql820nwb.png"
    assert resolve_printer_image("Zebra", "Zebra ZD220", "thermal") == "/static/img/zebra-zd220.png"
    assert resolve_printer_image("HP OfficeJet", "HP", "standard") == "/static/img/printer-ready.png"


def test_document_archive_pdf_tools_and_ocr_metadata(client):
    # Create 2-page PDF
    doc = fitz.open()
    p1 = doc.new_page(width=400, height=600)
    p1.insert_text((40, 80), "Rechnung 2026-001 PrintHub Test", fontsize=14)
    p2 = doc.new_page(width=400, height=600)
    p2.insert_text((40, 80), "Seite Zwei Versandbeleg", fontsize=14)
    pdf_bytes = doc.tobytes()
    doc.close()

    up1 = client.post(
        "/api/documents",
        data={"file": (io.BytesIO(pdf_bytes), "rechnung.pdf"), "title": "Rechnung 2026"},
        content_type="multipart/form-data",
    )
    assert up1.status_code == 200
    d1 = up1.get_json()["document"]
    assert d1["pages"] == 2
    assert "Rechnung 2026-001" in d1["ocr_text"]

    # Search by OCR text
    srch = client.get("/api/documents?q=Versandbeleg").get_json()
    assert len(srch["documents"]) == 1

    # Rotate & Metadata
    assert client.post(f"/api/documents/{d1['id']}/rotate", json={"angle": 90}).status_code == 200
    meta = client.get(f"/api/documents/{d1['id']}/meta").get_json()["meta"]
    assert meta["page_sizes"][0]["rotation"] == 90

    # Split page 1 & Merge
    sp = client.post(f"/api/documents/{d1['id']}/split", json={"pages": "1"}).get_json()["document"]
    assert sp["pages"] == 1
    mg = client.post("/api/documents/merge", json={"ids": [d1["id"], sp["id"]], "title": "Merged Doc"}).get_json()["document"]
    assert mg["pages"] == 3

    # Rename & Update OCR text & Thumbnail & Download & Delete
    assert client.patch(f"/api/documents/{mg['id']}", json={"title": "Final Doc", "ocr_text": "Custom OCR Text"}).status_code == 200
    assert client.get(f"/api/documents/{mg['id']}/thumb").status_code == 200
    assert client.get(f"/api/documents/{mg['id']}/download").status_code == 200
    assert client.delete(f"/api/documents/{mg['id']}").status_code == 200


def test_jobs_delete_clear_testpage_costs_and_paperless(client):
    p_res = client.post("/printers", json={"name": "Test Printer", "uri": "192.168.1.99", "type": "standard"}).get_json()
    pid = p_res["printer"]["id"]
    with patch("printhub.routes.send_to_lp", return_value=(True, "ok")):
        res = client.post(f"/printers/{pid}/testpage")
        assert res.status_code == 200

    # Costs in /api/stats
    st = client.get("/api/stats").get_json()
    assert st["ok"] is True
    assert st["costs"]["is_estimate"] is True
    assert "currency" in st["costs"]

    # Paperless settings: token is never returned in plaintext
    with patch("printhub.routes.test_paperless_connection", return_value=(True, "Verbunden (42 Dokumente)")):
        pl = client.post("/api/paperless/test", json={"paperless_url": "http://192.168.0.131:8000", "paperless_token": "secret-pl-tok"})
        assert pl.status_code == 200
        assert pl.get_json()["settings"]["paperless_token_set"] is True
        assert "paperless_token" not in pl.get_json()["settings"]

    # Delete / Clear jobs
    doc = fitz.open()
    doc.new_page().insert_text((30, 50), "Job Test")
    with patch("printhub.routes.send_to_lp", return_value=(True, "queued")):
        client.post("/doc_print", data={"file": (io.BytesIO(doc.tobytes()), "j.pdf")}, content_type="multipart/form-data")
    doc.close()
    jobs = client.get("/jobs").get_json()["jobs"]
    assert len(jobs) >= 1
    assert client.delete(f"/jobs/{jobs[0]['id']}").status_code == 200
    clr = client.post("/jobs/clear", json={"mode": "all"}).get_json()
    assert clr["ok"] is True
    assert client.get("/jobs").get_json()["jobs"] == []


def test_synthetic_scanner_benchmark_scenarios():
    from PIL import Image, ImageDraw
    from printhub.scanner import process_scan_pages

    scenarios = []
    # 1. Dark desk with bright paper + shadow gradient
    im1 = Image.new("RGB", (800, 1000), (25, 25, 30))
    d1 = ImageDraw.Draw(im1)
    d1.rectangle([120, 120, 680, 880], fill=(242, 242, 240))
    d1.text((160, 200), "DARK DESK SCAN", fill=(10, 10, 10))
    scenarios.append(("dark_desk", im1))

    # 2. Tilted / uneven brightness document
    im2 = Image.new("RGB", (800, 1000), (45, 40, 35))
    d2 = ImageDraw.Draw(im2)
    d2.polygon([(140, 130), (660, 160), (690, 860), (110, 840)], fill=(230, 228, 220))
    d2.rectangle([200, 300, 600, 340], fill=(15, 15, 15))
    scenarios.append(("tilted_sheet", im2))

    # 3. Small receipt on patterned/medium background
    im3 = Image.new("RGB", (800, 1000), (70, 65, 60))
    d3 = ImageDraw.Draw(im3)
    d3.rectangle([220, 180, 580, 820], fill=(248, 248, 248))
    d3.text((260, 260), "RECEIPT 12.99", fill=(0, 0, 0))
    scenarios.append(("small_receipt", im3))

    for name, img in scenarios:
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=90)
        pdf_bytes, prev_b64, pages = process_scan_pages([{"bytes": buf.getvalue(), "filename": f"{name}.jpg"}], bw=True, enhance=True, autocrop=True)
        assert pages == 1
        assert pdf_bytes.startswith(b"%PDF")
        assert len(prev_b64) > 100


def test_paperless_documents_view_print_and_no_scanner_ui(client):
    # UI has no scanner view/nav, and has Paperless documents section
    html = client.get("/").data.decode("utf-8")
    assert 'id="view-scan"' not in html
    assert 'data-view="scan"' not in html
    assert 'id="panelPaperless"' in html
    assert "Dokumente aus Paperless-ngx" in html
    m = re.search(r'<meta name="csrf-token" content="([^"]+)"', html)
    hdrs = {"X-CSRF-Token": m.group(1)} if m else {}

    # Unconfigured Paperless returns configured=False cleanly
    unconf = client.get("/api/paperless/documents").get_json()
    assert unconf["ok"] is True
    assert unconf["configured"] is False

    # Configure Paperless & add a printer
    p_res = client.post("/printers", json={"name": "PL Printer", "uri": "192.168.1.98", "type": "standard"}, headers=hdrs).get_json()
    assert p_res["ok"] is True, p_res
    with patch("printhub.routes.test_paperless_connection", return_value=(True, "Verbunden (1 Dokument)")):
        client.post("/api/paperless/test", json={"paperless_url": "http://192.168.0.131:8000", "paperless_token": "tok-123"}, headers=hdrs)

    # List Paperless documents
    sample_list = {"count": 1, "has_next": False, "has_prev": False, "documents": [{"id": 7, "title": "Stromrechnung 2026", "original_file_name": "strom.pdf", "created": "2026-12-20 10:00:00", "page_count": 2}]}
    with patch("printhub.routes.list_paperless_documents", return_value=(True, sample_list)):
        res = client.get("/api/paperless/documents?q=Strom").get_json()
        assert res["ok"] is True
        assert res["configured"] is True
        assert res["documents"][0]["title"] == "Stromrechnung 2026"

    # Build a sample PDF for download / print / import
    doc = fitz.open()
    doc.new_page().insert_text((30, 50), "Paperless Doc")
    sample_pdf = doc.tobytes()
    doc.close()

    with patch("printhub.routes.fetch_paperless_document_pdf", return_value=(True, sample_pdf, "strom.pdf")):
        dl = client.get("/api/paperless/documents/7/download?inline=1")
        assert dl.status_code == 200
        assert dl.data.startswith(b"%PDF")

        with patch("printhub.routes.send_to_lp", return_value=(True, "queued")):
            pr = client.post("/api/paperless/documents/7/print", json={}, headers=hdrs)
            assert pr.status_code == 200
            assert pr.get_json()["ok"] is True

        imp = client.post("/api/paperless/documents/7/import", headers=hdrs)
        assert imp.status_code == 200
        assert imp.get_json()["ok"] is True
