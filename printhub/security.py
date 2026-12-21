import hmac
import ipaddress
import os
import re
import secrets
import time
from collections import defaultdict
from datetime import timedelta
from flask import jsonify, redirect, request, session, url_for
from werkzeug.security import check_password_hash

from printhub.config import get_data_dir
from printhub.settings_store import hash_api_token, load_settings

_LOGIN_ATTEMPTS: dict[str, list[float]] = defaultdict(list)
_REQ_TIMESTAMPS: dict[str, list[float]] = defaultdict(list)
_RATE_WINDOW_SEC = 300

_PUBLIC_PATHS = {
    "/health",
    "/manifest.webmanifest",
    "/icon-192.png",
    "/icon-512.png",
    "/auth/login",
    "/auth/status",
}


def clean_text(val: str, max_len: int = 50) -> str:
    return re.sub(r"[\x00-\x1f\x7f]", "", str(val or "")).strip()[:max_len]


def get_or_create_secret_key() -> str:
    env_key = os.environ.get("PRINTHUB_SECRET_KEY", "").strip()
    if env_key:
        return env_key
    data_dir = get_data_dir()
    os.makedirs(data_dir, exist_ok=True)
    key_path = os.path.join(data_dir, ".secret_key")
    if os.path.exists(key_path):
        try:
            with open(key_path, "r", encoding="utf-8") as f:
                stored = f.read().strip()
                if len(stored) >= 32:
                    return stored
        except OSError:
            pass
    generated = secrets.token_hex(32)
    try:
        fd = os.open(key_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(generated)
    except OSError:
        pass
    return generated


def is_auth_enabled() -> bool:
    flag = os.environ.get("PRINTHUB_AUTH_ENABLED", "").strip().lower()
    if flag in ("1", "true", "yes", "on"):
        return True
    if flag in ("0", "false", "no", "off"):
        return False
    if os.environ.get("PRINTHUB_PASSWORD", "").strip() or os.environ.get("PRINTHUB_PASSWORD_HASH", "").strip():
        return True
    s = load_settings()
    return bool(s.get("auth_enabled")) and bool(s.get("password_hash"))


def verify_credentials(username: str, password: str) -> bool:
    s = load_settings()
    expected_user = os.environ.get("PRINTHUB_USERNAME", "").strip() or s.get("username", "admin") or "admin"
    if not hmac.compare_digest(username.strip(), expected_user):
        return False
    pw_hash = os.environ.get("PRINTHUB_PASSWORD_HASH", "").strip()
    if pw_hash:
        return check_password_hash(pw_hash, password)
    pw_plain = os.environ.get("PRINTHUB_PASSWORD", "")
    if pw_plain:
        return hmac.compare_digest(password, pw_plain)
    ui_hash = s.get("password_hash", "")
    if ui_hash:
        return check_password_hash(ui_hash, password)
    return False


def has_valid_api_token() -> bool:
    auth = request.headers.get("Authorization", "")
    candidate = auth[7:].strip() if auth.lower().startswith("bearer ") else request.headers.get("X-API-Key", "").strip()
    if not candidate:
        return False

    env_tok = os.environ.get("PRINTHUB_API_TOKEN", "").strip()
    if env_tok and hmac.compare_digest(candidate, env_tok):
        return True

    ui_hash = load_settings().get("api_token_hash", "")
    if ui_hash and hmac.compare_digest(hash_api_token(candidate), ui_hash):
        return True
    return False


def get_csrf_token() -> str:
    tok = session.get("csrf_token")
    if not tok:
        tok = secrets.token_urlsafe(32)
        session["csrf_token"] = tok
    return tok


def verify_csrf_token() -> bool:
    expected = session.get("csrf_token")
    if not expected:
        return False
    provided = request.headers.get("X-CSRF-Token", "").strip() or request.form.get("_csrf", "").strip()
    return bool(provided and hmac.compare_digest(provided, expected))


def get_client_ip() -> str:
    trust_env = os.environ.get("PRINTHUB_TRUST_PROXY", "").strip().lower() in ("1", "true", "yes")
    if trust_env or load_settings().get("trust_proxy"):
        xff = request.headers.get("X-Forwarded-For", "")
        if xff:
            return xff.split(",")[0].strip()
        xri = request.headers.get("X-Real-IP", "").strip()
        if xri:
            return xri
    return request.remote_addr or "127.0.0.1"


def is_ip_allowed(ip_str: str) -> bool:
    raw = os.environ.get("PRINTHUB_ALLOWED_SUBNETS", "").strip() or str(load_settings().get("allowed_subnets", "")).strip()
    if not raw:
        return True
    try:
        addr = ipaddress.ip_address(ip_str)
    except ValueError:
        return False
    for item in raw.split(","):
        net_str = item.strip()
        if not net_str:
            continue
        try:
            if addr in ipaddress.ip_network(net_str, strict=False):
                return True
        except ValueError:
            continue
    return False


def is_rate_limited(ip_str: str) -> bool:
    now = time.monotonic()
    max_att = max(3, min(50, int(load_settings().get("login_max_attempts", 10))))
    recent = [t for t in _LOGIN_ATTEMPTS[ip_str] if now - t < _RATE_WINDOW_SEC]
    _LOGIN_ATTEMPTS[ip_str] = recent
    return len(recent) >= max_att


def record_failed_login(ip_str: str) -> None:
    _LOGIN_ATTEMPTS[ip_str].append(time.monotonic())


def clear_login_attempts(ip_str: str) -> None:
    _LOGIN_ATTEMPTS.pop(ip_str, None)


def is_request_rate_limited(ip_str: str) -> bool:
    rpm = int(load_settings().get("rate_limit_rpm", 120) or 0)
    if rpm <= 0:
        return False
    now = time.monotonic()
    recent = [t for t in _REQ_TIMESTAMPS[ip_str] if now - t < 60.0]
    recent.append(now)
    _REQ_TIMESTAMPS[ip_str] = recent
    return len(recent) > rpm


def get_session_lifetime() -> timedelta:
    hours = max(1, min(720, int(load_settings().get("session_hours", 24) or 24)))
    return timedelta(hours=hours)


def enforce_security():
    ip_str = get_client_ip()
    if not is_ip_allowed(ip_str):
        return jsonify(ok=False, error="Access restricted to allowed network"), 403

    path = request.path
    if path != "/health" and is_request_rate_limited(ip_str):
        return jsonify(ok=False, error="Rate limit exceeded. Please slow down."), 429

    if path in _PUBLIC_PATHS:
        if path == "/auth/login" and request.method == "POST" and not verify_csrf_token():
            return jsonify(ok=False, error="Invalid CSRF token"), 403
        return None

    api_ok = has_valid_api_token()
    if is_auth_enabled() and not api_ok and not session.get("authenticated"):
        if request.method == "GET" and path == "/":
            return redirect(url_for("printhub.login"))
        return jsonify(ok=False, error="Authentication required"), 401

    if request.method in ("POST", "PUT", "PATCH", "DELETE") and not api_ok:
        if is_auth_enabled() or session.get("csrf_token"):
            if not verify_csrf_token():
                return jsonify(ok=False, error="Invalid CSRF token"), 403
    return None


def add_security_headers(resp):
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "SAMEORIGIN"
    resp.headers["Referrer-Policy"] = "no-referrer"
    resp.headers["Permissions-Policy"] = "camera=(self), microphone=(), geolocation=()"
    return resp
