"""Superadmin blueprint handling global dashboard metrics, tenant overview, and session authentication."""

import hmac
import logging
import sqlite3

from flask import (
    Blueprint,
    current_app,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from config import Config

from .. import database, gates, limits
from ..auth import require_superadmin
from ..limits import limiter
from ..logic import generate_slot_labels, get_superadmin_metrics

superadmin_bp = Blueprint("superadmin", __name__)
audit_logger = logging.getLogger("audit")


def _dashboard():
    range_param = request.args.get("range", "all")
    return redirect(url_for("superadmin.superadmin", range=range_param))


@superadmin_bp.route("/superadmin")
@limiter.limit(limits.SUPERADMIN)
def superadmin():
    secret = request.args.get("secret")
    if secret is not None:
        expected_secret = current_app.config.get("SUPERADMIN_SECRET", "")
        if hmac.compare_digest(secret.encode(), expected_secret.encode()):
            session["is_superadmin"] = True
            range_param = request.args.get("range", "all")
            return redirect(url_for("superadmin.superadmin", range=range_param))
        return "Forbidden", 403

    if session.get("is_superadmin") is True:
        range_param = request.args.get("range", "all")
        valid_range = range_param if range_param in ("1w", "2w", "4w") else "all"
        db = database.get_db()
        db.row_factory = sqlite3.Row
        metrics = get_superadmin_metrics(db, time_range=valid_range)
        slot_labels = generate_slot_labels(49)
        reports_rows = db.execute(
            """
            SELECT r.id, r.public_token, COALESCE(r.report_type, 'translation') AS report_type,
                   r.lang, r.page_url, r.original_text, r.suggested_text, r.context_notes,
                   r.status, r.created_at,
                   COUNT(c.id) AS comment_count,
                   (
                       SELECT rc.author_role
                       FROM report_comments rc
                       WHERE rc.report_id = r.id
                       ORDER BY rc.created_at DESC, rc.id DESC
                       LIMIT 1
                   ) AS last_comment_role
            FROM translation_reports r
            LEFT JOIN report_comments c ON c.report_id = r.id
            GROUP BY r.id
            ORDER BY CASE WHEN r.status = 'Open' THEN 0 ELSE 1 END, r.created_at DESC
            """
        ).fetchall()
        translation_reports = [dict(r) for r in reports_rows]
        open_reports_count = sum(
            1 for r in translation_reports if r["status"] == "Open"
        )
        return render_template(
            "superadmin.html",
            metrics=metrics,
            current_range=valid_range,
            slot_labels=slot_labels,
            translation_reports=translation_reports,
            open_reports_count=open_reports_count,
            event_creation=gates.event_creation(db),
            all_signups=gates.all_signups(db),
            has_passphrase=bool(Config.CREATE_EVENT_KEY.strip()),
        )

    return "Forbidden", 403


@superadmin_bp.route(
    "/superadmin/translation_reports/<int:report_id>/resolve", methods=["POST"]
)
@require_superadmin
def resolve_translation_report(report_id: int):
    db = database.get_db()
    row = db.execute(
        "SELECT status, public_token FROM translation_reports WHERE id = ?",
        (report_id,),
    ).fetchone()
    if row is None:
        return "Report not found", 404
    current_status, public_token = row[0], row[1]
    new_status = "Resolved" if current_status == "Open" else "Open"
    db.execute(
        "UPDATE translation_reports SET status = ? WHERE id = ?",
        (new_status, report_id),
    )
    db.commit()
    if request.form.get("next") == "thread" and public_token:
        return redirect(url_for("public.report_thread", token=public_token))
    range_param = request.args.get("range", "all")
    return redirect(url_for("superadmin.superadmin", range=range_param))


@superadmin_bp.route(
    "/superadmin/translation_reports/<int:report_id>/delete", methods=["POST"]
)
@require_superadmin
def delete_translation_report(report_id: int):
    db = database.get_db()
    db.execute("DELETE FROM translation_reports WHERE id = ?", (report_id,))
    db.commit()
    range_param = request.args.get("range", "all")
    return redirect(url_for("superadmin.superadmin", range=range_param))


@superadmin_bp.route("/superadmin/gates/<name>", methods=["POST"])
@require_superadmin
def set_gate(name: str):
    value = request.form.get("value")
    if value not in gates.CHOICES.get(name, ()):
        return "Invalid choice", 400
    if value == "passphrase" and not Config.CREATE_EVENT_KEY.strip():
        return "Set CREATE_EVENT_KEY on the server first", 400
    gates.set_gate(database.get_db(), name, value)
    audit_logger.info(f"SUPERADMIN: {name} set to {value}")
    return _dashboard()


@superadmin_bp.route("/superadmin/events/<event_uid>/signups", methods=["POST"])
@require_superadmin
def set_event_signups(event_uid: str):
    value = request.form.get("value")
    if value not in ("open", "closed"):
        return "Invalid choice", 400
    db = database.get_db()
    changed = db.execute(
        "UPDATE events SET signups_open = ? WHERE uid = ?",
        (value == "open", event_uid),
    )
    if not changed.rowcount:
        return "Event not found", 404
    db.commit()
    audit_logger.info(f"SUPERADMIN: Signups set to {value} for event {event_uid}")
    return _dashboard()


@superadmin_bp.route("/superadmin/logout")
@require_superadmin
def superadmin_logout():
    session.pop("is_superadmin", None)
    return redirect(url_for("public.index"))
