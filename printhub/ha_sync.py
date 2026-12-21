import json
import urllib.error
import urllib.request
from urllib.parse import urlparse


def validate_ha_url(raw: str) -> str:
    url = (raw or "").strip().rstrip("/")
    if not url or any(ch.isspace() for ch in url):
        return ""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return ""
    return url


def _ha_post(ha_url: str, ha_token: str, path: str, payload: dict) -> tuple[bool, str]:
    url = validate_ha_url(ha_url)
    if not url:
        return False, "Invalid Home Assistant URL"
    if not ha_token:
        return False, "Missing Home Assistant token"
    req = urllib.request.Request(
        f"{url}{path}",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {ha_token}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            return 200 <= resp.status < 300, f"HTTP {resp.status}"
    except urllib.error.HTTPError as e:
        return False, f"HTTP {e.code}"
    except Exception as e:
        return False, str(e)[:120]


def push_ha_states(ha_url: str, ha_token: str, status: dict) -> tuple[bool, list[str], str]:
    active = status.get("active_printer") or {}
    stats = status.get("stats") or {}
    last_job = status.get("last_job") or {}
    online = bool(active.get("online")) if active else (status.get("online_printers", 0) > 0)

    entities = [
        (
            "sensor.printhub_active_printer",
            {
                "state": active.get("state", "none") if active else "none",
                "attributes": {
                    "friendly_name": "PrintHub Active Printer",
                    "icon": "mdi:printer",
                    "printer_name": active.get("name", ""),
                    "online": online,
                    "paper": active.get("paper", "unknown"),
                    "inks": active.get("inks", []),
                },
            },
        ),
        (
            "binary_sensor.printhub_printer_online",
            {
                "state": "on" if online else "off",
                "attributes": {
                    "friendly_name": "PrintHub Printer Online",
                    "device_class": "connectivity",
                    "online_printers": status.get("online_printers", 0),
                    "total_printers": status.get("total_printers", 0),
                },
            },
        ),
        (
            "sensor.printhub_queue_length",
            {
                "state": str(status.get("queue_length", 0)),
                "attributes": {
                    "friendly_name": "PrintHub Queue Length",
                    "icon": "mdi:printer-pos",
                    "unit_of_measurement": "Jobs",
                },
            },
        ),
        (
            "sensor.printhub_labels_saved",
            {
                "state": str(stats.get("labels_saved", 0)),
                "attributes": {
                    "friendly_name": "PrintHub Labels Saved",
                    "icon": "mdi:leaf",
                    "unit_of_measurement": "Blätter",
                    "labels_printed": stats.get("labels_printed", 0),
                    "a4_sheets_used": stats.get("a4_sheets_used", 0),
                },
            },
        ),
        (
            "sensor.printhub_last_job",
            {
                "state": last_job.get("title", "none") if last_job else "none",
                "attributes": {
                    "friendly_name": "PrintHub Last Job",
                    "icon": "mdi:file-document-check",
                    "status": last_job.get("status", "none"),
                    "time": last_job.get("time", ""),
                    "printer_name": last_job.get("printer_name", ""),
                },
            },
        ),
    ]

    pushed = []
    for eid, body in entities:
        ok, err = _ha_post(ha_url, ha_token, f"/api/states/{eid}", body)
        if not ok:
            return False, pushed, f"{eid}: {err}"
        pushed.append(eid)
    return True, pushed, "OK"


def send_ha_notification(ha_url: str, ha_token: str, title: str, message: str) -> tuple[bool, str]:
    return _ha_post(
        ha_url,
        ha_token,
        "/api/services/persistent_notification/create",
        {"title": title, "message": message, "notification_id": "printhub_alert"},
    )
