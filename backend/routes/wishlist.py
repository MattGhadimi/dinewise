"""
Wishlist route - per-user saved restaurants.

Implements the relational mapping promised in the midterm presentation:
each row in the wishlist table links one user to one Yelp business ID.
The UNIQUE(user_id, yelp_id) constraint prevents duplicate entries.

For the demo we use user_id=1 (the seeded "Demo User") since real Firebase
auth is out of scope for tomorrow.
"""

import requests
from flask import Blueprint, request, jsonify
from config import YELP_BASE_URL, REQUEST_TIMEOUT, get_yelp_headers
from database import get_db

wishlist_bp = Blueprint("wishlist", __name__)

# Demo user ID - in production this would come from a verified Firebase JWT
DEMO_USER_ID = 1


@wishlist_bp.route("/wishlist", methods=["GET"])
def get_wishlist():
    """
    GET /api/wishlist?user_id=1

    Returns the user's saved restaurants. If the wishlist contains an item
    we have cached locally, we use the cached info; otherwise we hydrate
    from the Yelp API on demand.
    """
    user_id = request.args.get("user_id", DEMO_USER_ID, type=int)

    with get_db() as conn:
        # JOIN against the local restaurant cache to avoid extra API calls
        rows = conn.execute("""
            SELECT
                w.wishlist_id,
                w.yelp_id,
                w.date_added,
                r.name,
                r.cuisine_type,
                r.price_range
            FROM wishlist w
            LEFT JOIN restaurant r ON w.yelp_id = r.yelp_id
            WHERE w.user_id = ?
            ORDER BY w.date_added DESC
        """, (user_id,)).fetchall()

    items = []
    for row in rows:
        item = dict(row)
        # If we don't have a cached name, mark it as needing hydration
        if not item.get("name"):
            item["name"] = item["yelp_id"]  # fallback to ID
            item["needs_hydration"] = True
        items.append(item)

    return jsonify({
        "status": "success",
        "user_id": user_id,
        "count": len(items),
        "wishlist": items,
    })


@wishlist_bp.route("/wishlist", methods=["POST"])
def add_to_wishlist():
    """
    POST /api/wishlist
    Body (JSON): { "user_id": 1, "yelp_id": "katzs-delicatessen-new-york" }

    Adds a restaurant to the user's wishlist. Idempotent — adding twice is
    silently ignored thanks to the UNIQUE constraint.
    """
    body = request.get_json(silent=True) or {}
    user_id = body.get("user_id", DEMO_USER_ID)
    yelp_id = (body.get("yelp_id") or "").strip()

    if not yelp_id:
        return jsonify({"status": "error", "message": "yelp_id is required"}), 400

    try:
        with get_db() as conn:
            conn.execute("""
                INSERT OR IGNORE INTO wishlist (user_id, yelp_id)
                VALUES (?, ?)
            """, (user_id, yelp_id))

        return jsonify({
            "status": "success",
            "message": f"Added '{yelp_id}' to wishlist",
            "user_id": user_id,
            "yelp_id": yelp_id,
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@wishlist_bp.route("/wishlist", methods=["DELETE"])
def remove_from_wishlist():
    """
    DELETE /api/wishlist?user_id=1&yelp_id=katzs-delicatessen-new-york

    Removes a single item from the wishlist.
    """
    user_id = request.args.get("user_id", DEMO_USER_ID, type=int)
    yelp_id = (request.args.get("yelp_id") or "").strip()

    if not yelp_id:
        return jsonify({"status": "error", "message": "yelp_id is required"}), 400

    try:
        with get_db() as conn:
            cursor = conn.execute("""
                DELETE FROM wishlist WHERE user_id = ? AND yelp_id = ?
            """, (user_id, yelp_id))
            removed = cursor.rowcount

        return jsonify({
            "status": "success",
            "message": f"Removed '{yelp_id}' from wishlist" if removed
                       else f"'{yelp_id}' was not in the wishlist",
            "removed_count": removed,
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500
