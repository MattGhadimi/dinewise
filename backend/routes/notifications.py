"""
Notifications route - delivers event/promotion alerts to users.

Reads from the Notification + Event tables. The presentation listed this
as a planned feature - this module makes it real.
"""

from flask import Blueprint, request, jsonify
from database import get_db

notifications_bp = Blueprint("notifications", __name__)

DEMO_USER_ID = 1


@notifications_bp.route("/notifications", methods=["GET"])
def get_notifications():
    """
    GET /api/notifications?user_id=1&unread_only=false

    Returns notifications joined with their event details so the frontend
    can show the full context (title, description, expiry).
    """
    user_id = request.args.get("user_id", DEMO_USER_ID, type=int)
    unread_only = request.args.get("unread_only", "false").lower() == "true"

    query = """
        SELECT
            n.notif_id,
            n.message,
            n.is_read,
            n.timestamp,
            e.event_id,
            e.title         AS event_title,
            e.description   AS event_description,
            e.yelp_id       AS event_yelp_id,
            e.expiry_date
        FROM notification n
        LEFT JOIN event e ON n.event_id = e.event_id
        WHERE n.user_id = ?
    """
    params = [user_id]
    if unread_only:
        query += " AND n.is_read = 0"
    query += " ORDER BY n.timestamp DESC"

    with get_db() as conn:
        rows = conn.execute(query, params).fetchall()

    notifications = [dict(row) for row in rows]

    # Compute unread count for the badge in the UI
    unread_count = sum(1 for n in notifications if not n["is_read"])

    return jsonify({
        "status": "success",
        "user_id": user_id,
        "unread_count": unread_count,
        "total": len(notifications),
        "notifications": notifications,
    })


@notifications_bp.route("/notifications/<int:notif_id>/read", methods=["POST"])
def mark_as_read(notif_id):
    """POST /api/notifications/<id>/read - mark a single notification as read."""
    try:
        with get_db() as conn:
            cursor = conn.execute(
                "UPDATE notification SET is_read = 1 WHERE notif_id = ?",
                (notif_id,)
            )
            updated = cursor.rowcount

        if updated == 0:
            return jsonify({
                "status": "error",
                "message": f"Notification {notif_id} not found"
            }), 404

        return jsonify({
            "status": "success",
            "message": f"Notification {notif_id} marked as read"
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@notifications_bp.route("/notifications/read-all", methods=["POST"])
def mark_all_as_read():
    """POST /api/notifications/read-all - mark every notification as read."""
    body = request.get_json(silent=True) or {}
    user_id = body.get("user_id", DEMO_USER_ID)

    try:
        with get_db() as conn:
            cursor = conn.execute(
                "UPDATE notification SET is_read = 1 WHERE user_id = ?",
                (user_id,)
            )
            updated = cursor.rowcount

        return jsonify({
            "status": "success",
            "message": f"Marked {updated} notification(s) as read",
            "updated_count": updated,
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500
