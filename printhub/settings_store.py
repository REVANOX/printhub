import hashlib
import json
import os
import secrets
import tempfile

from werkzeug.security import generate_password_hash

from printhub.config import get_data_dir

DEFAULT_SETTINGS = {
    "auth_enabled": False,
    "username": "admin",
    "password_hash": "",
    "session_hours": 24,
    "api_token_hash": "",
    "api_token_prefix": "",
    "rate_limit_rpm": 120,
    "login_max_attempts": 10,
    "allowed_subnets": "",
    "trust_proxy": False,
    "max_upload_mb": 60,
    "max_pdf_pages": 100,
    "max_copies": 20,
    "max_history": 200,
    "default_layout": "2x2",
    "default_margin_mm": 4.0,
    "default_bw": True,
    "ha_url": "",
    "ha_token": "",
    "ha_auto_sync": False,
    "ha_notify_errors": False,
    "paperless_url": "",
    "paperless_token": "",
    "paperless_enabled": False,
    "cost_per_page_bw": 0.03,
    "cost_per_page_color": 0.12,
    "cost_per_label": 0.02,
    "currency": "EUR",
}


def _settings_path() -> str:
    return os.path.join(get_data_dir(), "settings.json")


def _atomic_write_private(path: str, payload: dict) -> None:
    parent = os.path.dirname(path)
    os.makedirs(parent, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix=".tmp_set_", suffix=".json", dir=parent)
    try:
        try:
            os.chmod(tmp_path, 0o600)
        except OSError:
            pass
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, path)
    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass


def load_settings() -> dict:
    base = dict(DEFAULT_SETTINGS)
    p = _settings_path()
    if os.path.exists(p):
        try:
            with open(p, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                if isinstance(loaded, dict):
                    base.update(loaded)
        except Exception:
            pass
    return base


def save_settings(settings: dict) -> dict:
    merged = dict(DEFAULT_SETTINGS)
    for k in DEFAULT_SETTINGS:
        if k in settings:
            merged[k] = settings[k]
    _atomic_write_private(_settings_path(), merged)
    return merged


def public_settings(settings: dict | None = None) -> dict:
    s = settings if settings is not None else load_settings()
    return {
        "auth_enabled": bool(s.get("auth_enabled")),
        "username": s.get("username", "admin"),
        "password_set": bool(s.get("password_hash")),
        "session_hours": int(s.get("session_hours", 24)),
        "api_token_set": bool(s.get("api_token_hash")),
        "api_token_prefix": s.get("api_token_prefix", ""),
        "rate_limit_rpm": int(s.get("rate_limit_rpm", 120)),
        "login_max_attempts": int(s.get("login_max_attempts", 10)),
        "allowed_subnets": s.get("allowed_subnets", ""),
        "trust_proxy": bool(s.get("trust_proxy", False)),
        "max_upload_mb": int(s.get("max_upload_mb", 60)),
        "max_pdf_pages": int(s.get("max_pdf_pages", 100)),
        "max_copies": int(s.get("max_copies", 20)),
        "max_history": int(s.get("max_history", 200)),
        "default_layout": s.get("default_layout", "2x2"),
        "default_margin_mm": float(s.get("default_margin_mm", 4.0)),
        "default_bw": bool(s.get("default_bw", True)),
        "ha_url": s.get("ha_url", ""),
        "ha_token_set": bool(s.get("ha_token")),
        "ha_auto_sync": bool(s.get("ha_auto_sync", False)),
        "ha_notify_errors": bool(s.get("ha_notify_errors", False)),
        "paperless_url": s.get("paperless_url", ""),
        "paperless_token_set": bool(s.get("paperless_token")),
        "paperless_enabled": bool(s.get("paperless_enabled", False)),
        "cost_per_page_bw": float(s.get("cost_per_page_bw", 0.03)),
        "cost_per_page_color": float(s.get("cost_per_page_color", 0.12)),
        "cost_per_label": float(s.get("cost_per_label", 0.02)),
        "currency": s.get("currency", "EUR"),
    }


def hash_api_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def generate_api_token() -> str:
    raw = "ph_" + secrets.token_urlsafe(24)
    s = load_settings()
    s["api_token_hash"] = hash_api_token(raw)
    s["api_token_prefix"] = raw[:11] + "..."
    save_settings(s)
    return raw


def revoke_api_token() -> None:
    s = load_settings()
    s["api_token_hash"] = ""
    s["api_token_prefix"] = ""
    save_settings(s)


def set_ui_password(username: str, new_password: str) -> None:
    s = load_settings()
    if username:
        s["username"] = username.strip()[:40]
    s["password_hash"] = generate_password_hash(new_password)
    save_settings(s)
