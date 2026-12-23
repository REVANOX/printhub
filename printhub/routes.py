import io
import json
import os
import uuid
from flask import Blueprint, Response, jsonify, redirect, render_template_string, request, send_file, session, url_for

from printhub.config import JOB_ID_RE, LAYOUTS, PRINTER_ID_RE, PROFILE_ID_RE, resolve_layout
from printhub.documents import (
    DOC_ID_RE,
    delete_document,
    get_doc_pdf_path,
    get_doc_thumb_path,
    get_document,
    get_pdf_metadata,
    list_documents,
    merge_documents,
    rename_document,
    reorder_or_delete_pages,
    rotate_document,
    run_ocr_on_document,
    save_document,
    split_document,
    tesseract_available,
    update_ocr_text,
)
from printhub.ha_sync import push_ha_states, send_ha_notification, validate_ha_url
from printhub.jobs import cancel_cups_job, get_cups_active_queue, update_job_status
from printhub.label_analyzer import analyze_document
from printhub.paperless import (
    fetch_paperless_document_pdf,
    fetch_paperless_thumbnail,
    list_paperless_documents,
    send_to_paperless,
    test_paperless_connection,
    validate_paperless_url,
)
from printhub.pdf_engine import (
    build_doc_pdf,
    compose_batch,
    get_pdf_page_count,
    make_icon,
    render_doc_preview,
)
from printhub.printers import (
    discover_printers,
    get_cached_printer_icon_path,
    normalize_and_validate_uri,
    query_printer_status,
    register_cups_printer,
    resolve_printer_image,
    unregister_cups_printer,
)
from printhub.printing import extract_cups_job_id, send_to_lp
from printhub.scanner import process_scan_pages
from printhub.security import (
    clean_text,
    clear_login_attempts,
    get_client_ip,
    get_csrf_token,
    get_session_lifetime,
    is_auth_enabled,
    is_rate_limited,
    record_failed_login,
    verify_credentials,
)
from printhub.settings_store import (
    generate_api_token,
    load_settings,
    public_settings,
    revoke_api_token,
    save_settings,
    set_ui_password,
)
from printhub.stats import estimate_costs, load_stats, record_print_stats
from printhub.storage import (
    delete_custom_profile,
    get_active_printer,
    get_history_pdf_path,
    get_printer_by_id,
    load_history,
    load_printers,
    load_profiles,
    load_state,
    save_custom_profile,
    save_history_entry,
    save_history_list,
    save_printers,
    save_state,
    sheet_key,
)
from printhub.ui import HTML, LOGIN_HTML

bp = Blueprint("printhub", __name__)


@bp.route("/auth/login", methods=["GET", "POST"])
def login():
    if not is_auth_enabled():
        return redirect(url_for("printhub.index"))
    error = None
    if request.method == "POST":
        ip_str = get_client_ip()
        if is_rate_limited(ip_str):
            return render_template_string(LOGIN_HTML, csrf_token=get_csrf_token(), error="Zu viele Fehlversuche. Bitte später erneut versuchen."), 429
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        if verify_credentials(username, password):
            clear_login_attempts(ip_str)
            session.permanent = True
            session["authenticated"] = True
            session["username"] = clean_text(username, 40)
            return redirect(url_for("printhub.index"))
        record_failed_login(ip_str)
        error = "Benutzername oder Passwort ungültig."
        return render_template_string(LOGIN_HTML, csrf_token=get_csrf_token(), error=error), 401
    return render_template_string(LOGIN_HTML, csrf_token=get_csrf_token(), error=error)


@bp.route("/auth/logout", methods=["POST"])
def logout():
    session.clear()
    if request.is_json:
        return jsonify(ok=True)
    return redirect(url_for("printhub.login"))


@bp.route("/auth/status", methods=["GET"])
def auth_status():
    return jsonify(ok=True, auth_enabled=is_auth_enabled(), authenticated=bool(session.get("authenticated")))


@bp.route("/manifest.webmanifest")
def manifest():
    m = {
        "name": "PrintHub",
        "short_name": "PrintHub",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#0b0f17",
        "theme_color": "#0b0f17",
        "icons": [
            {"src": "/icon-192.png", "sizes": "192x192", "type": "image/png"},
            {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png"},
        ],
    }
    return Response(json.dumps(m), mimetype="application/manifest+json")


@bp.route("/icon-192.png")
def icon192():
    res = send_file(io.BytesIO(make_icon(192)), mimetype="image/png")
    res.headers["Cache-Control"] = "public, max-age=86400"
    return res


@bp.route("/icon-512.png")
def icon512():
    res = send_file(io.BytesIO(make_icon(512)), mimetype="image/png")
    res.headers["Cache-Control"] = "public, max-age=86400"
    return res


@bp.route("/health")
def health():
    return jsonify(ok=True)


@bp.route("/api/info")
def api_info():
    import socket
    return jsonify(
        ok=True,
        version="v1.2.0",
        hostname=socket.gethostname(),
        auth_enabled=is_auth_enabled(),
    )


@bp.route("/formats", methods=["GET"])
def api_formats():
    return jsonify(ok=True, formats=LAYOUTS)


@bp.route("/profiles", methods=["GET"])
def api_profiles():
    return jsonify(ok=True, profiles=load_profiles())


@bp.route("/profiles", methods=["POST"])
def api_save_profile():
    body = request.get_json(silent=True) or {}
    name = clean_text(body.get("name", ""), 40)
    if not name:
        return jsonify(ok=False, error="Profile name required"), 400
    raw_id = clean_text(body.get("id", ""), 32)
    prof_id = raw_id if (raw_id and PROFILE_ID_RE.fullmatch(raw_id)) else f"prof_{uuid.uuid4().hex[:8]}"
    ptype = body.get("printer_type", "standard")
    if ptype not in ("standard", "thermal"):
        ptype = "standard"
    profile = {
        "id": prof_id,
        "name": name,
        "builtin": False,
        "printer_id": clean_text(body.get("printer_id", ""), 24),
        "printer_type": ptype,
        "layout": clean_text(body.get("layout", "2x2"), 24),
        "custom_w_mm": float(body.get("custom_w_mm", 0) or 0),
        "custom_h_mm": float(body.get("custom_h_mm", 0) or 0),
        "margin_mm": max(0.0, min(25.0, float(body.get("margin_mm", 4.0) or 4.0))),
        "scale": max(50, min(100, int(body.get("scale", 98) or 98))),
        "orientation": body.get("orientation", "portrait") if body.get("orientation") in ("portrait", "landscape") else "portrait",
        "bw": bool(body.get("bw", True)),
        "contrast": bool(body.get("contrast", True)),
        "autocrop": bool(body.get("autocrop", True)),
        "duplex": bool(body.get("duplex", False)),
    }
    profiles = save_custom_profile(profile)
    return jsonify(ok=True, profile=profile, profiles=profiles)


@bp.route("/profiles/<prof_id>", methods=["DELETE"])
def api_delete_profile(prof_id):
    if not PROFILE_ID_RE.fullmatch(prof_id):
        return jsonify(ok=False, error="Invalid profile ID"), 400
    profiles = delete_custom_profile(prof_id)
    return jsonify(ok=True, profiles=profiles)


@bp.route("/printers", methods=["GET"])
def api_printers():
    return jsonify(load_printers())


@bp.route("/printers", methods=["POST"])
def api_add_printer():
    body = request.get_json(silent=True) or {}
    uri = normalize_and_validate_uri(body.get("uri", ""))
    name = clean_text(body.get("name") or uri, 40)
    ptype = body.get("type", "standard")
    if ptype not in ("standard", "thermal"):
        ptype = "standard"
    if not uri:
        return jsonify(ok=False, error="Invalid IP or IPP/IPPS URI"), 400
    pid = uuid.uuid4().hex[:8]
    data = load_printers()
    entry = {"id": pid, "name": name, "uri": uri, "type": ptype}
    data["printers"].append(entry)
    if not data.get("active_id") or body.get("is_default"):
        data["active_id"] = pid
    save_printers(data)
    register_cups_printer(pid, uri)
    return jsonify(ok=True, printer=entry)


@bp.route("/printers/<pid>", methods=["PATCH"])
def api_update_printer(pid):
    if not PRINTER_ID_RE.fullmatch(pid):
        return jsonify(ok=False, error="Invalid printer ID"), 400
    body = request.get_json(silent=True) or {}
    data = load_printers()
    target = next((p for p in data.get("printers", []) if p["id"] == pid), None)
    if not target:
        return jsonify(ok=False, error="Printer not found"), 404
    if "name" in body and clean_text(body["name"], 40):
        target["name"] = clean_text(body["name"], 40)
    if body.get("type") in ("standard", "thermal"):
        target["type"] = body["type"]
    if body.get("is_default"):
        data["active_id"] = pid
    save_printers(data)
    return jsonify(ok=True, printer=target, active_id=data.get("active_id"))


@bp.route("/printers/active", methods=["POST"])
def api_set_active():
    pid = str((request.get_json(silent=True) or {}).get("id", ""))
    data = load_printers()
    if any(p["id"] == pid for p in data.get("printers", [])):
        data["active_id"] = pid
        save_printers(data)
        return jsonify(ok=True)
    return jsonify(ok=False), 404


@bp.route("/printers/<pid>", methods=["DELETE"])
def api_delete_printer(pid):
    if not PRINTER_ID_RE.fullmatch(pid):
        return jsonify(ok=False), 400
    data = load_printers()
    data["printers"] = [p for p in data.get("printers", []) if p["id"] != pid]
    if data.get("active_id") == pid:
        data["active_id"] = data["printers"][0]["id"] if data["printers"] else None
    save_printers(data)
    unregister_cups_printer(pid)
    return jsonify(ok=True)


@bp.route("/printers/<pid>/icon", methods=["GET"])
def api_printer_icon(pid):
    if not PRINTER_ID_RE.fullmatch(pid):
        return jsonify(ok=False), 400
    cache_path = get_cached_printer_icon_path(pid)
    if cache_path and os.path.isfile(cache_path):
        return send_file(cache_path, mimetype="image/png", max_age=3600)
    data = load_printers()
    target = next((p for p in data.get("printers", []) if p.get("id") == pid), None)
    fallback = resolve_printer_image(target.get("name", "") if target else "", "", target.get("type", "standard") if target else "standard")
    return redirect(fallback)


@bp.route("/printers/<pid>/testpage", methods=["POST"])
def api_printer_testpage(pid):
    if not PRINTER_ID_RE.fullmatch(pid):
        return jsonify(ok=False, error="Invalid printer ID"), 400
    printer = get_printer_by_id(pid)
    if not printer:
        return jsonify(ok=False, error="Printer not found"), 404
    import fitz
    with fitz.open() as doc:
        pg = doc.new_page(width=420, height=595)
        pg.insert_text((36, 60), "PrintHub Testseite", fontsize=22)
        pg.insert_text((36, 95), f"Drucker: {printer.get('name', pid)}", fontsize=12)
        pg.insert_text((36, 118), f"URI: {printer.get('uri', '')}", fontsize=10)
        pg.insert_text((36, 140), f"Typ: {printer.get('type', 'standard')}", fontsize=10)
        pg.draw_rect(fitz.Rect(30, 30, 390, 200), width=1.5)
        pdf_bytes = doc.tobytes()
    ok, msg = send_to_lp(pdf_bytes, printer, bw=True, media="A5" if printer.get("type") == "thermal" else "A4")
    return jsonify(ok=ok, message=msg), (200 if ok else 500)


@bp.route("/printers/discover", methods=["GET"])
def api_discover_printers():
    return jsonify(ok=True, printers=discover_printers())


@bp.route("/printers/status", methods=["GET"])
def api_all_printers_status():
    data = load_printers()
    statuses = [query_printer_status(p) for p in data.get("printers", [])]
    return jsonify(ok=True, active_id=data.get("active_id"), printers=statuses)


@bp.route("/printer_status", methods=["GET"])
def printer_status():
    return jsonify(query_printer_status(get_active_printer()))


@bp.route("/")
def index():
    return render_template_string(HTML, csrf_token=get_csrf_token(), auth_enabled=is_auth_enabled())


@bp.route("/state", methods=["GET"])
def get_state():
    layout = request.args.get("layout", "2x2")
    if layout not in LAYOUTS:
        layout = "2x2"
    p = get_active_printer()
    key = sheet_key(p["id"] if p else "default", layout)
    st = load_state()
    return jsonify(used_slots=st.get("sheets", {}).get(key, []))


@bp.route("/state/toggle", methods=["POST"])
def toggle_state():
    body = request.get_json(silent=True) or {}
    try:
        slot = int(body.get("slot", 0))
    except (TypeError, ValueError):
        slot = 0
    layout = body.get("layout", "2x2")
    lay = resolve_layout(layout)
    max_s = lay["cols"] * lay["rows"]
    p = get_active_printer()
    key = sheet_key(p["id"] if p else "default", layout)
    st = load_state()
    cur = st.setdefault("sheets", {}).get(key, [])
    if 1 <= slot <= max_s:
        if slot in cur:
            cur.remove(slot)
        else:
            cur.append(slot)
        st["sheets"][key] = sorted(set(cur))
        save_state(st)
    return jsonify(used_slots=st["sheets"].get(key, []))


@bp.route("/state/reset", methods=["POST"])
def reset_state():
    body = request.get_json(silent=True) or {}
    layout = body.get("layout", "2x2")
    p = get_active_printer()
    key = sheet_key(p["id"] if p else "default", layout)
    st = load_state()
    st.setdefault("sheets", {})[key] = []
    save_state(st)
    return jsonify(used_slots=[])


@bp.route("/pdf_info", methods=["POST"])
def pdf_info():
    f = request.files.get("file")
    if not f:
        return jsonify(ok=False, pages=1), 400
    try:
        pages = get_pdf_page_count(f.read())
        return jsonify(ok=True, pages=pages)
    except ValueError as e:
        return jsonify(ok=False, pages=1, error=str(e)), 400
    except Exception:
        return jsonify(ok=False, pages=1, error="Invalid PDF"), 400


@bp.route("/preview", methods=["POST"])
def preview():
    try:
        _, prev_b64, _, _, _, _, _ = compose_batch(request.form, request.files, preview_only=True)
        return jsonify(ok=True, preview=prev_b64)
    except ValueError as e:
        return jsonify(ok=False, error=str(e)), 400
    except Exception:
        return jsonify(ok=False, error="Preview generation failed"), 400


@bp.route("/download", methods=["POST"])
def download():
    try:
        pdf_bytes, _, _, _, _, _, _ = compose_batch(request.form, request.files, preview_only=False)
        return send_file(io.BytesIO(pdf_bytes), mimetype="application/pdf", as_attachment=True, download_name="printhub_labels.pdf")
    except ValueError as e:
        return jsonify(ok=False, error=str(e)), 400
    except Exception:
        return jsonify(ok=False, error="PDF generation failed"), 400


@bp.route("/print", methods=["POST"])
def print_label():
    p = get_active_printer()
    if not p:
        return jsonify(ok=False, error="No printer configured"), 400
    try:
        pdf_bytes, _, slots_used, bw, names, layout_key, media = compose_batch(request.form, request.files, preview_only=False)
    except ValueError as e:
        return jsonify(ok=False, error=str(e)), 400
    except Exception:
        return jsonify(ok=False, error="Label processing failed"), 400
    if not slots_used:
        return jsonify(ok=False, error="No labels selected"), 400

    ok, msg = send_to_lp(pdf_bytes, p, bw=bw, media=media)
    cups_id = extract_cups_job_id(msg)
    title = ", ".join(names)[:55]
    det = f"#{', '.join(map(str, slots_used))}" + (" · B&W" if bw else " · Color")

    if not ok:
        record_print_stats(False, p["name"])
        save_history_entry(
            title, f"{layout_key}", det, pdf_bytes, bw=bw, printer_id=p["id"],
            printer_name=p["name"], media=media, status="failed", error=msg
        )
        _after_print_ha_hook(False, title, msg)
        return jsonify(ok=False, error=msg), 500

    st = load_state()
    key = sheet_key(p["id"], layout_key)
    cur = st.setdefault("sheets", {}).get(key, [])
    st["sheets"][key] = sorted(set(cur + slots_used))
    save_state(st)
    is_a4 = media == "A4"
    record_print_stats(
        True,
        p["name"],
        labels_count=len(slots_used),
        sheets_used=1 if is_a4 else 0,
        saved_count=max(0, len(slots_used) - 1) if is_a4 else 0,
    )
    job = save_history_entry(
        title, f"{layout_key}", det, pdf_bytes, bw=bw, printer_id=p["id"],
        printer_name=p["name"], media=media, status="completed", cups_job_id=cups_id
    )
    _after_print_ha_hook(True, title)
    return jsonify(ok=True, message=msg, job_id=job["id"], used_slots=st["sheets"][key])


@bp.route("/doc_preview", methods=["POST"])
def doc_preview():
    f = request.files.get("file")
    if not f:
        return jsonify(ok=False, error="No file"), 400
    try:
        pages, prev = render_doc_preview(f.read(), f.filename or "document.pdf")
        return jsonify(ok=True, pages=pages, preview=prev)
    except ValueError as e:
        return jsonify(ok=False, error=str(e)), 400
    except Exception:
        return jsonify(ok=False, error="Preview failed"), 400


@bp.route("/doc_print", methods=["POST"])
def doc_print():
    p = get_active_printer()
    if not p:
        return jsonify(ok=False, error="No printer configured"), 400
    f = request.files.get("file")
    if not f:
        return jsonify(ok=False, error="No file"), 400
    try:
        raw = f.read()
        fname = clean_text(f.filename or "Document.pdf", 60)
        duplex = request.form.get("duplex", "0") == "1"
        copies = max(1, min(20, int(request.form.get("copies", 1))))
        pages = request.form.get("pages", "").strip()
        bw = request.form.get("bw", "0") == "1"
        media = clean_text(request.form.get("media", "A4") or "A4", 32)
        pdf_bytes = build_doc_pdf(raw, fname, bw=bw)
    except ValueError as e:
        return jsonify(ok=False, error=str(e)), 400
    except Exception:
        return jsonify(ok=False, error="Document processing failed"), 400

    ok, msg = send_to_lp(pdf_bytes, p, bw=bw, duplex=duplex, copies=copies, page_ranges=pages, media=media)
    cups_id = extract_cups_job_id(msg)
    det = ("Duplex" if duplex else "1-sided") + (f" · {copies}×" if copies > 1 else "") + (" · B&W" if bw else " · Color")
    if not ok:
        record_print_stats(False, p["name"])
        save_history_entry(
            fname, f"{media} Doc", det, pdf_bytes, bw=bw, duplex=duplex,
            printer_id=p["id"], printer_name=p["name"], media=media, status="failed", error=msg
        )
        _after_print_ha_hook(False, fname, msg)
        return jsonify(ok=False, error=msg), 500
    record_print_stats(True, p["name"], docs_count=copies, sheets_used=copies if media == "A4" else 0)
    job = save_history_entry(
        fname, f"{media} Doc", det, pdf_bytes, bw=bw, duplex=duplex,
        printer_id=p["id"], printer_name=p["name"], media=media, status="completed", cups_job_id=cups_id
    )
    _after_print_ha_hook(True, fname)
    return jsonify(ok=True, message=msg, job_id=job["id"])


@bp.route("/analyze", methods=["POST"])
def api_analyze():
    f = request.files.get("file")
    if not f:
        return jsonify(ok=False, error="No file"), 400
    try:
        return jsonify(analyze_document(f.read(), f.filename or "label.pdf"))
    except ValueError as e:
        return jsonify(ok=False, error=str(e)), 400
    except Exception:
        return jsonify(ok=False, error="Analysis failed"), 400


@bp.route("/scan/process", methods=["POST"])
def api_scan_process():
    pages_data = []
    idx = 0
    while f"file_{idx}" in request.files or idx < 30:
        f = request.files.get(f"file_{idx}")
        if f:
            pages_data.append({
                "bytes": f.read(),
                "filename": f.filename or f"scan_{idx}.jpg",
                "rot": request.form.get(f"rot_{idx}", "0"),
            })
        elif idx >= len(request.files):
            break
        idx += 1
    if not pages_data and request.files.get("file"):
        f = request.files["file"]
        pages_data.append({"bytes": f.read(), "filename": f.filename or "scan.jpg", "rot": request.form.get("rot", "0")})

    bw = request.form.get("bw", "1") == "1"
    enhance = request.form.get("enhance", "1") == "1"
    autocrop = request.form.get("autocrop", "1") == "1"
    action = request.form.get("action", "preview")

    try:
        pdf_bytes, preview_b64, page_count = process_scan_pages(pages_data, bw=bw, enhance=enhance, autocrop=autocrop)
    except ValueError as e:
        return jsonify(ok=False, error=str(e)), 400
    except Exception:
        return jsonify(ok=False, error="Scan processing failed"), 400

    if action == "download":
        return send_file(io.BytesIO(pdf_bytes), mimetype="application/pdf", as_attachment=True, download_name="printhub_scan.pdf")

    if action == "archive":
        title = clean_text(request.form.get("title") or "Scan", 80)
        doc_rec = save_document(pdf_bytes, f"{title}.pdf", title=title, source="scan")
        return jsonify(ok=True, document=doc_rec, pages=page_count)

    if action == "print":
        p = get_active_printer()
        if not p:
            return jsonify(ok=False, error="No printer configured"), 400
        ok, msg = send_to_lp(pdf_bytes, p, bw=bw, media="A4")
        cups_id = extract_cups_job_id(msg)
        if not ok:
            record_print_stats(False, p["name"])
            save_history_entry("Smartphone Scan", "Scan A4", f"{page_count}p", pdf_bytes, bw=bw, printer_id=p["id"], printer_name=p["name"], media="A4", status="failed", error=msg)
            return jsonify(ok=False, error=msg), 500
        record_print_stats(True, p["name"], docs_count=page_count, sheets_used=page_count)
        job = save_history_entry("Smartphone Scan", "Scan A4", f"{page_count}p", pdf_bytes, bw=bw, printer_id=p["id"], printer_name=p["name"], media="A4", status="completed", cups_job_id=cups_id)
        return jsonify(ok=True, message=msg, job_id=job["id"], pages=page_count)

    return jsonify(ok=True, pages=page_count, preview=preview_b64)


@bp.route("/api/stats", methods=["GET"])
def api_stats():
    st = load_stats()
    return jsonify(ok=True, stats=st, costs=estimate_costs(st, load_settings()))


def _after_print_ha_hook(ok: bool, title: str, err: str = "") -> None:
    try:
        s = load_settings()
        ha_url = s.get("ha_url", "")
        ha_tok = s.get("ha_token", "")
        if not ha_url or not ha_tok:
            return
        if s.get("ha_auto_sync"):
            push_ha_states(ha_url, ha_tok, _build_ha_status())
        if not ok and s.get("ha_notify_errors"):
            send_ha_notification(ha_url, ha_tok, "PrintHub Druckfehler", f"{title}: {err}")
    except Exception:
        pass


@bp.route("/api/ha/status", methods=["GET"])
def api_ha_status():
    return jsonify(_build_ha_status())


def _build_ha_status() -> dict:
    printers = load_printers().get("printers", [])
    statuses = [query_printer_status(p) for p in printers]
    active = get_active_printer()
    active_status = next((s for s in statuses if active and s.get("id") == active.get("id")), None)
    queue = get_cups_active_queue()
    hist = load_history()
    last_job = hist[0] if hist else None
    online_count = sum(1 for s in statuses if s.get("online"))
    return {
        "ok": True,
        "total_printers": len(statuses),
        "online_printers": online_count,
        "offline_printers": len(statuses) - online_count,
        "active_printer": active_status,
        "queue_length": len(queue),
        "last_job": last_job,
        "stats": load_stats(),
        "printers": statuses,
    }


@bp.route("/api/ha/connect", methods=["POST"])
def api_ha_connect():
    body = request.get_json(silent=True) or {}
    s = load_settings()
    ha_url = validate_ha_url(body.get("ha_url", s.get("ha_url", "")))
    if not ha_url:
        return jsonify(ok=False, error="Ungültige Home-Assistant-URL (http:// oder https:// erforderlich)"), 400
    ha_token = str(body.get("ha_token", "")).strip() or s.get("ha_token", "")
    if not ha_token:
        return jsonify(ok=False, error="Home-Assistant Long-Lived Access Token erforderlich"), 400

    s["ha_url"] = ha_url
    s["ha_token"] = ha_token
    if "ha_auto_sync" in body:
        s["ha_auto_sync"] = bool(body["ha_auto_sync"])
    if "ha_notify_errors" in body:
        s["ha_notify_errors"] = bool(body["ha_notify_errors"])
    if "paperless_url" in body:
        s["paperless_url"] = validate_paperless_url(body["paperless_url"])
    if "paperless_token" in body and str(body["paperless_token"]).strip():
        s["paperless_token"] = str(body["paperless_token"]).strip()[:200]
    if "paperless_enabled" in body:
        s["paperless_enabled"] = bool(body["paperless_enabled"])
    for ck in ("cost_per_page_bw", "cost_per_page_color", "cost_per_label"):
        if ck in body:
            try:
                s[ck] = max(0.0, min(10.0, round(float(body[ck]), 4)))
            except (TypeError, ValueError):
                pass
    if "currency" in body and clean_text(body["currency"], 6):
        s["currency"] = clean_text(body["currency"], 6)
    save_settings(s)

    ok, pushed, msg = push_ha_states(ha_url, ha_token, _build_ha_status())
    if not ok:
        return jsonify(ok=False, error=f"Verbindung fehlgeschlagen: {msg}", pushed=pushed), 502
    return jsonify(ok=True, message="Verbunden & Sensoren aktualisiert", pushed=pushed, settings=public_settings(s))


@bp.route("/api/settings", methods=["GET"])
def api_get_settings():
    return jsonify(ok=True, settings=public_settings())


@bp.route("/api/settings", methods=["POST"])
def api_update_settings():
    body = request.get_json(silent=True) or {}
    s = load_settings()

    if "new_password" in body and body["new_password"]:
        new_pw = str(body["new_password"])
        if len(new_pw) < 6:
            return jsonify(ok=False, error="Passwort muss mindestens 6 Zeichen lang sein"), 400
        if is_auth_enabled():
            cur_pw = str(body.get("current_password", ""))
            if not verify_credentials(s.get("username", "admin"), cur_pw):
                return jsonify(ok=False, error="Aktuelles Passwort ist falsch"), 403
        uname = clean_text(body.get("username", s.get("username", "admin")), 40) or "admin"
        set_ui_password(uname, new_pw)
        s = load_settings()
    elif "username" in body and clean_text(body["username"], 40):
        s["username"] = clean_text(body["username"], 40)

    if "auth_enabled" in body:
        want_auth = bool(body["auth_enabled"])
        if want_auth and not s.get("password_hash") and not os.environ.get("PRINTHUB_PASSWORD") and not os.environ.get("PRINTHUB_PASSWORD_HASH"):
            return jsonify(ok=False, error="Bitte zuerst ein Passwort setzen, bevor Login aktiviert wird"), 400
        s["auth_enabled"] = want_auth

    int_bounds = {
        "session_hours": (1, 720),
        "rate_limit_rpm": (0, 2000),
        "login_max_attempts": (3, 50),
        "max_upload_mb": (1, 250),
        "max_pdf_pages": (1, 1000),
        "max_copies": (1, 100),
        "max_history": (10, 1000),
    }
    for k, (lo, hi) in int_bounds.items():
        if k in body:
            try:
                s[k] = max(lo, min(hi, int(body[k])))
            except (TypeError, ValueError):
                pass

    if "allowed_subnets" in body:
        s["allowed_subnets"] = clean_text(body["allowed_subnets"], 300)
    if "trust_proxy" in body:
        s["trust_proxy"] = bool(body["trust_proxy"])
    if "default_layout" in body and body["default_layout"] in LAYOUTS:
        s["default_layout"] = body["default_layout"]
    if "default_margin_mm" in body:
        try:
            s["default_margin_mm"] = max(0.0, min(25.0, float(body["default_margin_mm"])))
        except (TypeError, ValueError):
            pass
    if "default_bw" in body:
        s["default_bw"] = bool(body["default_bw"])
    if "ha_auto_sync" in body:
        s["ha_auto_sync"] = bool(body["ha_auto_sync"])
    if "ha_notify_errors" in body:
        s["ha_notify_errors"] = bool(body["ha_notify_errors"])
    if "paperless_url" in body:
        s["paperless_url"] = validate_paperless_url(body["paperless_url"])
    if "paperless_token" in body and str(body["paperless_token"]).strip():
        s["paperless_token"] = str(body["paperless_token"]).strip()[:200]
    if "paperless_enabled" in body:
        s["paperless_enabled"] = bool(body["paperless_enabled"])
    for ck in ("cost_per_page_bw", "cost_per_page_color", "cost_per_label"):
        if ck in body:
            try:
                s[ck] = max(0.0, min(10.0, round(float(body[ck]), 4)))
            except (TypeError, ValueError):
                pass
    if "currency" in body and clean_text(body["currency"], 6):
        s["currency"] = clean_text(body["currency"], 6)

    saved = save_settings(s)
    return jsonify(ok=True, settings=public_settings(saved))


@bp.route("/api/settings/token", methods=["POST"])
def api_generate_token():
    raw_token = generate_api_token()
    return jsonify(ok=True, token=raw_token, settings=public_settings())


@bp.route("/api/settings/token", methods=["DELETE"])
def api_revoke_token():
    revoke_api_token()
    return jsonify(ok=True, settings=public_settings())


@bp.route("/api/backup/export", methods=["GET"])
def api_backup_export():
    backup = {
        "version": "1.2.0",
        "printers": load_printers(),
        "profiles": [p for p in load_profiles() if not p.get("builtin")],
        "state": load_state(),
        "settings": public_settings(),
    }
    return Response(
        json.dumps(backup, ensure_ascii=False, indent=2),
        mimetype="application/json",
        headers={"Content-Disposition": "attachment; filename=printhub-backup.json"},
    )


@bp.route("/api/backup/import", methods=["POST"])
def api_backup_import():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify(ok=False, error="Invalid JSON backup"), 400
    if isinstance(body.get("printers"), dict) and isinstance(body["printers"].get("printers"), list):
        save_printers(body["printers"])
    if isinstance(body.get("profiles"), list):
        for p in body["profiles"]:
            if isinstance(p, dict) and p.get("id") and p.get("name"):
                p["builtin"] = False
                save_custom_profile(p)
    if isinstance(body.get("state"), dict) and isinstance(body["state"].get("sheets"), dict):
        save_state(body["state"])
    return jsonify(ok=True, message="Backup wiederhergestellt")


@bp.route("/api/history/cleanup", methods=["POST"])
def api_history_cleanup():
    keep = max(0, min(500, int((request.get_json(silent=True) or {}).get("keep", 20))))
    hist = load_history()
    removed = 0
    for old in hist[keep:]:
        oid = str(old.get("id", ""))
        if JOB_ID_RE.fullmatch(oid):
            p = get_history_pdf_path(oid)
            if os.path.exists(p):
                try:
                    os.remove(p)
                    removed += 1
                except OSError:
                    pass
    save_history_list(hist[:keep])
    return jsonify(ok=True, removed_files=removed, remaining=min(len(hist), keep))


@bp.route("/jobs", methods=["GET"])
def api_jobs():
    return jsonify(ok=True, queue=get_cups_active_queue(), jobs=load_history())


@bp.route("/jobs/<job_id>/cancel", methods=["POST"])
def api_cancel_job(job_id):
    if not JOB_ID_RE.fullmatch(job_id):
        return jsonify(ok=False, error="Invalid ID"), 400
    hist = load_history()
    entry = next((x for x in hist if x["id"] == job_id), None)
    if not entry:
        return jsonify(ok=False, error="Job not found"), 404
    cups_id = entry.get("cups_job_id", "")
    if cups_id:
        cancel_cups_job(cups_id)
    updated = update_job_status(job_id, "cancelled")
    return jsonify(ok=True, job=updated)


@bp.route("/jobs/<job_id>/retry", methods=["POST"])
def api_retry_job(job_id):
    if not JOB_ID_RE.fullmatch(job_id):
        return jsonify(ok=False, error="Invalid ID"), 400
    p_path = get_history_pdf_path(job_id)
    if not os.path.exists(p_path):
        return jsonify(ok=False, error="File no longer in history"), 404
    hist = load_history()
    entry = next((x for x in hist if x["id"] == job_id), {})
    printer = get_printer_by_id(entry.get("printer_id", "")) or get_active_printer()
    if not printer:
        return jsonify(ok=False, error="No printer configured"), 400
    with open(p_path, "rb") as f:
        pdf_bytes = f.read()
    ok, msg = send_to_lp(
        pdf_bytes, printer, bw=bool(entry.get("bw", False)),
        duplex=bool(entry.get("duplex", False)), media=entry.get("media", "A4")
    )
    if not ok:
        updated = update_job_status(job_id, "failed", error=msg)
        return jsonify(ok=False, error=msg, job=updated), 500
    updated = update_job_status(job_id, "completed", error="")
    return jsonify(ok=True, message=msg, job=updated)


@bp.route("/jobs/<job_id>", methods=["DELETE"])
def api_delete_job(job_id):
    if not JOB_ID_RE.fullmatch(job_id):
        return jsonify(ok=False, error="Invalid ID"), 400
    hist = load_history()
    new_hist = [x for x in hist if x.get("id") != job_id]
    if len(new_hist) == len(hist):
        return jsonify(ok=False, error="Job not found"), 404
    p = get_history_pdf_path(job_id)
    if os.path.exists(p):
        try:
            os.remove(p)
        except OSError:
            pass
    save_history_list(new_hist)
    return jsonify(ok=True, remaining=len(new_hist))


@bp.route("/jobs/clear", methods=["POST"])
def api_clear_jobs():
    body = request.get_json(silent=True) or {}
    mode = body.get("mode", "all")
    hist = load_history()
    kept = []
    removed = 0
    for item in hist:
        st = str(item.get("status", "completed"))
        should_remove = (mode == "all") or (st in ("completed", "failed", "cancelled"))
        if should_remove:
            jid = str(item.get("id", ""))
            if JOB_ID_RE.fullmatch(jid):
                p = get_history_pdf_path(jid)
                if os.path.exists(p):
                    try:
                        os.remove(p)
                    except OSError:
                        pass
            removed += 1
        else:
            kept.append(item)
    save_history_list(kept)
    return jsonify(ok=True, removed=removed, remaining=len(kept))


# --- Local Document Archive, PDF Tools, OCR & Optional Paperless-ngx ---

@bp.route("/api/documents", methods=["GET"])
def api_list_documents():
    q = request.args.get("q", "")
    sort = request.args.get("sort", "newest")
    return jsonify(ok=True, documents=list_documents(q, sort), ocr_available=tesseract_available())


@bp.route("/api/documents", methods=["POST"])
def api_upload_document():
    f = request.files.get("file")
    if not f:
        return jsonify(ok=False, error="Keine Datei hochgeladen"), 400
    title = clean_text(request.form.get("title", ""), 80)
    try:
        doc_rec = save_document(f.read(), f.filename or "dokument.pdf", title=title, source="archive")
        return jsonify(ok=True, document=doc_rec)
    except ValueError as e:
        return jsonify(ok=False, error=str(e)), 400


@bp.route("/api/documents/<doc_id>", methods=["PATCH"])
def api_update_document(doc_id):
    if not DOC_ID_RE.fullmatch(doc_id):
        return jsonify(ok=False, error="Invalid ID"), 400
    body = request.get_json(silent=True) or {}
    updated = None
    if "title" in body:
        updated = rename_document(doc_id, body["title"])
    if "ocr_text" in body:
        updated = update_ocr_text(doc_id, body["ocr_text"])
    if not updated:
        return jsonify(ok=False, error="Dokument nicht gefunden oder ungültige Daten"), 404
    return jsonify(ok=True, document=updated)


@bp.route("/api/documents/<doc_id>", methods=["DELETE"])
def api_delete_document(doc_id):
    if not delete_document(doc_id):
        return jsonify(ok=False, error="Dokument nicht gefunden"), 404
    return jsonify(ok=True)


@bp.route("/api/documents/<doc_id>/download", methods=["GET"])
def api_download_document(doc_id):
    doc_rec = get_document(doc_id)
    if not doc_rec:
        return "Not found", 404
    return send_file(get_doc_pdf_path(doc_id), mimetype="application/pdf", as_attachment=True, download_name=doc_rec["filename"])


@bp.route("/api/documents/<doc_id>/thumb", methods=["GET"])
def api_document_thumb(doc_id):
    if not DOC_ID_RE.fullmatch(doc_id):
        return "Invalid ID", 400
    tp = get_doc_thumb_path(doc_id)
    if not os.path.isfile(tp):
        return "Not found", 404
    return send_file(tp, mimetype="image/png", max_age=300)


@bp.route("/api/documents/<doc_id>/meta", methods=["GET"])
def api_document_meta(doc_id):
    meta = get_pdf_metadata(doc_id)
    if not meta:
        return jsonify(ok=False, error="Dokument nicht gefunden"), 404
    return jsonify(ok=True, meta=meta)


@bp.route("/api/documents/<doc_id>/rotate", methods=["POST"])
def api_document_rotate(doc_id):
    body = request.get_json(silent=True) or {}
    angle = int(body.get("angle", 90))
    page_num = body.get("page")
    updated = rotate_document(doc_id, angle=angle, page_num=int(page_num) if page_num else None)
    if not updated:
        return jsonify(ok=False, error="Dokument nicht gefunden"), 404
    return jsonify(ok=True, document=updated)


@bp.route("/api/documents/<doc_id>/pages", methods=["POST"])
def api_document_pages(doc_id):
    body = request.get_json(silent=True) or {}
    keep = body.get("pages") or []
    try:
        updated = reorder_or_delete_pages(doc_id, [int(x) for x in keep])
        if not updated:
            return jsonify(ok=False, error="Dokument nicht gefunden"), 404
        return jsonify(ok=True, document=updated)
    except ValueError as e:
        return jsonify(ok=False, error=str(e)), 400


@bp.route("/api/documents/<doc_id>/split", methods=["POST"])
def api_document_split(doc_id):
    body = request.get_json(silent=True) or {}
    try:
        new_doc = split_document(doc_id, str(body.get("pages", "1")))
        return jsonify(ok=True, document=new_doc)
    except ValueError as e:
        return jsonify(ok=False, error=str(e)), 400


@bp.route("/api/documents/merge", methods=["POST"])
def api_documents_merge():
    body = request.get_json(silent=True) or {}
    ids = [str(x) for x in (body.get("ids") or [])]
    title = clean_text(body.get("title") or "Zusammengeführtes PDF", 80)
    try:
        merged = merge_documents(ids, title=title)
        return jsonify(ok=True, document=merged)
    except ValueError as e:
        return jsonify(ok=False, error=str(e)), 400


@bp.route("/api/documents/<doc_id>/ocr", methods=["POST"])
def api_document_ocr(doc_id):
    body = request.get_json(silent=True) or {}
    lang = str(body.get("lang", "deu+eng"))
    try:
        res = run_ocr_on_document(doc_id, lang=lang)
        return jsonify(ok=True, **res)
    except (ValueError, RuntimeError) as e:
        return jsonify(ok=False, error=str(e)), 400


@bp.route("/api/documents/<doc_id>/print", methods=["POST"])
def api_document_print(doc_id):
    doc_rec = get_document(doc_id)
    if not doc_rec:
        return jsonify(ok=False, error="Dokument nicht gefunden"), 404
    printer = get_active_printer()
    if not printer:
        return jsonify(ok=False, error="Kein Drucker konfiguriert"), 400
    body = request.get_json(silent=True) or {}
    bw = bool(body.get("bw", False))
    with open(get_doc_pdf_path(doc_id), "rb") as f:
        pdf_bytes = f.read()
    ok, msg = send_to_lp(pdf_bytes, printer, bw=bw, media="A4")
    job = record_history(
        title=doc_rec["title"],
        mode="doc",
        pdf_bytes=pdf_bytes,
        printer=printer,
        status="completed" if ok else "failed",
        error="" if ok else msg,
        bw=bw,
    )
    record_print_stats(ok, printer.get("name", ""), docs_count=doc_rec.get("pages", 1))
    return jsonify(ok=ok, message=msg, job_id=job["id"]), (200 if ok else 500)


@bp.route("/api/paperless/test", methods=["POST"])
def api_paperless_test():
    body = request.get_json(silent=True) or {}
    s = load_settings()
    url = validate_paperless_url(body.get("paperless_url") or s.get("paperless_url", ""))
    token = str(body.get("paperless_token") or s.get("paperless_token", "")).strip()
    ok, msg = test_paperless_connection(url, token)
    if ok and body.get("save", True):
        s["paperless_url"] = url
        s["paperless_token"] = token
        s["paperless_enabled"] = True
        save_settings(s)
    return jsonify(ok=ok, message=msg, settings=public_settings(s)), (200 if ok else 400)


@bp.route("/api/paperless/send", methods=["POST"])
def api_paperless_send():
    s = load_settings()
    url = s.get("paperless_url", "")
    token = s.get("paperless_token", "")
    doc_id = request.form.get("doc_id") or (request.get_json(silent=True) or {}).get("doc_id")
    if doc_id:
        doc_rec = get_document(doc_id)
        if not doc_rec:
            return jsonify(ok=False, error="Dokument nicht gefunden"), 404
        with open(get_doc_pdf_path(doc_id), "rb") as f:
            pdf_bytes = f.read()
        ok, msg = send_to_paperless(url, token, pdf_bytes, filename=doc_rec["filename"], title=doc_rec["title"])
        return jsonify(ok=ok, message=msg), (200 if ok else 400)
    f = request.files.get("file")
    if not f:
        return jsonify(ok=False, error="Keine Datei angegeben"), 400
    ok, msg = send_to_paperless(url, token, f.read(), filename=f.filename or "printhub_scan.pdf", title=request.form.get("title", ""))
    return jsonify(ok=ok, message=msg), (200 if ok else 400)


@bp.route("/api/paperless/documents", methods=["GET"])
def api_paperless_documents():
    s = load_settings()
    url = validate_paperless_url(s.get("paperless_url", ""))
    token = str(s.get("paperless_token", "")).strip()
    if not url or not token:
        return jsonify(ok=True, configured=False, documents=[], count=0, has_next=False, has_prev=False)
    q = (request.args.get("q") or "").strip()
    page = max(1, request.args.get("page", 1, type=int) or 1)
    ok, res = list_paperless_documents(url, token, query=q, page=page, page_size=24)
    if not ok:
        return jsonify(ok=False, configured=True, error=res), 502
    return jsonify(ok=True, configured=True, **res)


@bp.route("/api/paperless/documents/<int:doc_id>/thumb", methods=["GET"])
def api_paperless_doc_thumb(doc_id: int):
    s = load_settings()
    ok, data, ctype = fetch_paperless_thumbnail(s.get("paperless_url", ""), s.get("paperless_token", ""), doc_id)
    if not ok or not data:
        return "", 404
    return send_file(io.BytesIO(data), mimetype=ctype)


@bp.route("/api/paperless/documents/<int:doc_id>/download", methods=["GET"])
def api_paperless_doc_download(doc_id: int):
    s = load_settings()
    ok, data, fname = fetch_paperless_document_pdf(s.get("paperless_url", ""), s.get("paperless_token", ""), doc_id)
    if not ok:
        return jsonify(ok=False, error=data), 502
    inline = request.args.get("inline") == "1"
    return send_file(io.BytesIO(data), mimetype="application/pdf", as_attachment=not inline, download_name=fname)


@bp.route("/api/paperless/documents/<int:doc_id>/print", methods=["POST"])
def api_paperless_doc_print(doc_id: int):
    s = load_settings()
    ok, data, fname = fetch_paperless_document_pdf(s.get("paperless_url", ""), s.get("paperless_token", ""), doc_id)
    if not ok or not isinstance(data, (bytes, bytearray)):
        return jsonify(ok=False, error=str(data)), 502
    body = request.get_json(silent=True) or {}
    pid = body.get("printer_id") or request.form.get("printer_id")
    printer = get_printer_by_id(pid) if pid else get_active_printer()
    if not printer:
        return jsonify(ok=False, error="Kein Drucker konfiguriert"), 400
    bw = bool(body.get("bw", False))
    copies = max(1, min(20, int(body.get("copies") or 1)))
    media = str(body.get("media") or "A4")
    pages_cnt = get_pdf_page_count(data)
    ok_p, msg = send_to_lp(data, printer, bw=bw, media=media, copies=copies)
    cups_id = extract_cups_job_id(msg)
    job = save_history_entry(
        fname,
        "Paperless",
        media,
        data,
        printer_id=printer.get("id", ""),
        printer_name=printer.get("name", ""),
        media=media,
        cups_job_id=cups_id,
        status="completed" if ok_p else "failed",
        error="" if ok_p else msg,
        bw=bw,
    )
    record_print_stats(ok_p, printer.get("name", ""), docs_count=pages_cnt * copies, sheets_used=(pages_cnt * copies if ok_p else 0))
    return jsonify(ok=ok_p, message=msg, job_id=job["id"]), (200 if ok_p else 500)


@bp.route("/api/paperless/documents/<int:doc_id>/import", methods=["POST"])
def api_paperless_doc_import(doc_id: int):
    s = load_settings()
    ok, data, fname = fetch_paperless_document_pdf(s.get("paperless_url", ""), s.get("paperless_token", ""), doc_id)
    if not ok or not isinstance(data, (bytes, bytearray)):
        return jsonify(ok=False, error=str(data)), 502
    rec = save_document(data, fname, title=clean_text(fname.rsplit(".", 1)[0], 80), source="paperless")
    return jsonify(ok=True, document=rec)


@bp.route("/history", methods=["GET"])
def get_history():
    return jsonify(history=load_history())


@bp.route("/history/download/<job_id>", methods=["GET"])
def hist_download(job_id):
    if not JOB_ID_RE.fullmatch(job_id):
        return "Invalid ID", 400
    p = get_history_pdf_path(job_id)
    if not os.path.exists(p):
        return "Not found", 404
    return send_file(p, mimetype="application/pdf", as_attachment=True, download_name=f"printhub_{job_id}.pdf")


@bp.route("/history/reprint/<job_id>", methods=["POST"])
def hist_reprint(job_id):
    if not JOB_ID_RE.fullmatch(job_id):
        return jsonify(ok=False, error="Invalid ID"), 400
    p = get_history_pdf_path(job_id)
    if not os.path.exists(p):
        return jsonify(ok=False, error="File no longer in history"), 404
    hist = load_history()
    entry = next((x for x in hist if x["id"] == job_id), {})
    printer = get_active_printer()
    with open(p, "rb") as f:
        pdf_bytes = f.read()
    ok, msg = send_to_lp(pdf_bytes, printer, bw=bool(entry.get("bw", False)), duplex=bool(entry.get("duplex", False)), media=entry.get("media", "A4"))
    if not ok:
        return jsonify(ok=False, error=msg), 500
    return jsonify(ok=True)
