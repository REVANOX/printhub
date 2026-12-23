import json
import os
from datetime import datetime

from printhub.storage import _atomic_write_json, get_data_dir


def _stats_path() -> str:
    return os.path.join(get_data_dir(), "stats.json")


def _default_stats() -> dict:
    return {
        "labels_printed": 0,
        "docs_printed": 0,
        "a4_sheets_used": 0,
        "labels_saved": 0,
        "jobs_completed": 0,
        "jobs_failed": 0,
        "by_printer": {},
        "by_day": {},
        "by_month": {},
        "by_year": {},
    }


def load_stats() -> dict:
    p = _stats_path()
    if os.path.exists(p):
        try:
            with open(p, "r", encoding="utf-8") as f:
                data = json.load(f)
                base = _default_stats()
                base.update(data)
                return base
        except Exception:
            pass
    return _default_stats()


def record_print_stats(
    success: bool,
    printer_name: str,
    labels_count: int = 0,
    docs_count: int = 0,
    sheets_used: int = 0,
    saved_count: int = 0,
) -> dict:
    stats = load_stats()
    now = datetime.now()
    ymd = now.strftime("%Y-%m-%d")
    ym = now.strftime("%Y-%m")
    yr = now.strftime("%Y")

    if success:
        stats["jobs_completed"] += 1
        stats["labels_printed"] += max(0, labels_count)
        stats["docs_printed"] += max(0, docs_count)
        stats["a4_sheets_used"] += max(0, sheets_used)
        stats["labels_saved"] += max(0, saved_count)
        pname = printer_name or "Printer"
        stats["by_printer"][pname] = stats["by_printer"].get(pname, 0) + 1

        d_entry = stats["by_day"].setdefault(ymd, {"docs": 0, "labels": 0, "sheets": 0, "jobs": 0, "saved": 0})
        d_entry["docs"] += max(0, docs_count)
        d_entry["labels"] += max(0, labels_count)
        d_entry["sheets"] += max(0, sheets_used)
        d_entry["saved"] += max(0, saved_count)
        d_entry["jobs"] += 1

        m_entry = stats["by_month"].setdefault(ym, {"docs": 0, "labels": 0, "sheets": 0, "jobs": 0, "saved": 0})
        m_entry["docs"] += max(0, docs_count)
        m_entry["labels"] += max(0, labels_count)
        m_entry["sheets"] += max(0, sheets_used)
        m_entry["saved"] += max(0, saved_count)
        m_entry["jobs"] += 1

        y_entry = stats["by_year"].setdefault(yr, {"docs": 0, "labels": 0, "sheets": 0, "jobs": 0, "saved": 0})
        y_entry["docs"] += max(0, docs_count)
        y_entry["labels"] += max(0, labels_count)
        y_entry["sheets"] += max(0, sheets_used)
        y_entry["saved"] += max(0, saved_count)
        y_entry["jobs"] += 1
    else:
        stats["jobs_failed"] += 1

    _atomic_write_json(_stats_path(), stats)
    return stats


def estimate_costs(stats: dict, settings: dict) -> dict:
    """Compute clearly-labeled estimated print costs from configured rates and real print counters."""
    rate_bw = max(0.0, float(settings.get("cost_per_page_bw", 0.03)))
    rate_color = max(0.0, float(settings.get("cost_per_page_color", 0.12)))
    rate_lbl = max(0.0, float(settings.get("cost_per_label", 0.02)))
    currency = str(settings.get("currency", "EUR") or "EUR")[:6]

    docs = int(stats.get("docs_printed", 0))
    sheets = int(stats.get("a4_sheets_used", 0))
    labels = int(stats.get("labels_printed", 0))
    saved = int(stats.get("labels_saved", 0))

    est_docs = round(docs * rate_bw, 2)
    est_sheets = round(sheets * rate_bw, 2)
    est_labels = round(labels * rate_lbl, 2)
    est_total = round(est_docs + est_sheets + est_labels, 2)
    est_saved = round(saved * rate_lbl, 2)

    return {
        "is_estimate": True,
        "currency": currency,
        "rates": {"bw_page": rate_bw, "color_page": rate_color, "label": rate_lbl},
        "estimated_total": est_total,
        "estimated_docs": est_docs,
        "estimated_sheets": est_sheets,
        "estimated_labels": est_labels,
        "estimated_saved": est_saved,
    }
