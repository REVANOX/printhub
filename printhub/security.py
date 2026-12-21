import hmac
import ipaddress
import os
import re
import secrets
import time
from collections import defaultdict
from functools import wraps
from flask import jsonify, redirect, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from printhub.config import get_data_dir

_LOGIN_ATTEMPTS: dict[str, list[float]] = defaultdict(list)
_RATE_WINDOW_SEC = 300
_RATE_MAX_ATTEMPTS = 10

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
    return bool(
        os.environ.get("PRINTHUB_PASSWORD", "").strip()
        or os.environ.get("PRINTHUB_PASSWORD_HASH", "").strip()
    )


def verify_credentials(username: str, password: str) -> bool:
    expected_user = os.environ.get("PRINTHUB_USERNAME", "admin").strip() or "admin"
    if not hmac.compare_digest(username.strip(), expected_user):
        return False
    pw_hash = os.environ.get("PRINTHUB_PASSWORD_HASH", "").strip()
    if pw_hash:
        return check_password_hash(pw_hash, password)
    pw_plain = os.environ.get("PRINTHUB_PASSWORD", "")
    if pw_plain:
        return hmac.compare_digest(password, pw_plain)
    return False


def generate_password_hash_value(password: str) -> str:
    return generate_password_hash(password)


def get_api_token() -> str:
    return os.environ.get("PRINTHUB_API_TOKEN", "").strip()


def has_valid_api_token() -> bool:
    expected = get_api_token()
    if not expected:
        return False
    auth = request.headers.get("Authorization", "")
    if auth.lower().startswith("bearer "):
        candidate = auth[7:].strip()
        if hmac.compare_digest(candidate, expected):
            return True
    header_key = request.headers.get("X-API-Key", "").strip()
    return bool(header_key and hmac.compare_digest(header_key, expected))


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
    if os.environ.get("PRINTHUB_TRUST_PROXY", "").strip().lower() in ("1", "true", "yes"):
        xff = request.headers.get("X-Forwarded-For", "")
        if xff:
            return xff.split(",")[0].strip()
        xri = request.headers.get("X-Real-IP", "").strip()
        if xri:
            return xri
    return request.remote_addr or "127.0.0.1"


def is_ip_allowed(ip_str: str) -> bool:
    raw = os.environ.get("PRINTHUB_ALLOWED_SUBNETS", "").strip()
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
    recent = [t for t in _LOGIN_ATTEMPTS[ip_str] if now - t < _RATE_WINDOW_SEC]
    _LOGIN_ATTEMPTS[ip_str] = recent
    return len(recent) >= _RATE_MAX_ATTEMPTS


def record_failed_login(ip_str: str) -> None:
    _LOGIN_ATTEMPTS[ip_str].append(time.monotonic())


def clear_login_attempts(ip_str: str) -> None:
    _LOGIN_ATTEMPTS.pop(ip_str, None)


def enforce_security():
    ip_str = get_client_ip()
    if not is_ip_allowed(ip_str):
        return jsonify(ok=False, error="Access restricted to allowed network"), 403

    path = request.path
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
