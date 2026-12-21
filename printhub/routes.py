import io
import json
import os
import uuid
from flask import Blueprint, Response, jsonify, redirect, render_template_string, request, send_file, session, url_for

from printhub.config import JOB_ID_RE, LAYOUTS, PRINTER_ID_RE
from printhub.pdf_engine import (
    build_doc_pdf,
    compose_batch,
    get_pdf_page_count,
    make_icon,
    render_doc_preview,
)
from printhub.printers import (
    discover_printers,
    normalize_and_validate_uri,
    query_printer_status,
    register_cups_printer,
    unregister_cups_printer,
)
from printhub.printing import send_to_lp
from printhub.security import (
    clean_text,
    clear_login_attempts,
    get_client_ip,
    get_csrf_token,
    is_auth_enabled,
    is_rate_limited,
    record_failed_login,
    verify_credentials,
)
from printhub.storage import (
    get_active_printer,
    get_history_pdf_path,
    load_history,
    load_printers,
    load_state,
    save_history_entry,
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


@bp.route("/printers", methods=["GET"])
def api_printers():
    return jsonify(load_printers())


@bp.route("/printers", methods=["POST"])
def api_add_printer():
    body = request.get_json(silent=True) or {}
    uri = normalize_and_validate_uri(body.get("uri", ""))
    name = clean_text(body.get("name") or uri, 40)
    if not uri:
        return jsonify(ok=False, error="Invalid IP or IPP/IPPS URI"), 400
    pid = uuid.uuid4().hex[:8]
    data = load_printers()
    entry = {"id": pid, "name": name, "uri": uri}
    data["printers"].append(entry)
    if not data.get("active_id"):
        data["active_id"] = pid
    save_printers(data)
    register_cups_printer(pid, uri)
    return jsonify(ok=True, printer=entry)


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


@bp.route("/printers/discover", methods=["GET"])
def api_discover_printers():
    return jsonify(ok=True, printers=discover_printers())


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
    if layout not in LAYOUTS:
        layout = "2x2"
    max_s = LAYOUTS[layout]["cols"] * LAYOUTS[layout]["rows"]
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
    if layout not in LAYOUTS:
        layout = "2x2"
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
    if not ok:
        return jsonify(ok=False, error=msg), 500
    st = load_state()
    key = sheet_key(p["id"], layout_key)
    cur = st.setdefault("sheets", {}).get(key, [])
    st["sheets"][key] = sorted(set(cur + slots_used))
    save_state(st)
    title = ", ".join(names)[:55]
    save_history_entry(title, f"{layout_key}", f"#{', '.join(map(str, slots_used))}" + (" · B&W" if bw else " · Color"), pdf_bytes, bw=bw, printer_id=p["id"], media=media)
    return jsonify(ok=True, message=msg, used_slots=st["sheets"][key])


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
        pdf_bytes = build_doc_pdf(raw, fname, bw=bw)
    except ValueError as e:
        return jsonify(ok=False, error=str(e)), 400
    except Exception:
        return jsonify(ok=False, error="Document processing failed"), 400

    ok, msg = send_to_lp(pdf_bytes, p, bw=bw, duplex=duplex, copies=copies, page_ranges=pages, media="A4")
    if not ok:
        return jsonify(ok=False, error=msg), 500
    det = ("Duplex" if duplex else "1-sided") + (f" · {copies}×" if copies > 1 else "") + (" · B&W" if bw else " · Color")
    save_history_entry(fname, "A4 Doc", det, pdf_bytes, bw=bw, duplex=duplex, printer_id=p["id"], media="A4")
    return jsonify(ok=True, message=msg)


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
