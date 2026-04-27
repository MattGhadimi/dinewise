"""
Compare route - side-by-side restaurant comparison.

Implements the popularity heuristic shown in the midterm presentation:
    score = rating * review_count
This favors restaurants that are both highly-rated AND well-reviewed,
which is a more honest signal than rating alone (a 5.0 with 3 reviews
shouldn't beat a 4.7 with 10,000 reviews).
"""

import requests
from flask import Blueprint, request, jsonify
from config import YELP_BASE_URL, REQUEST_TIMEOUT, get_yelp_headers

compare_bp = Blueprint("compare", __name__)


def _parse_business(data):
    """Extracts the comparison-relevant fields from a Yelp business payload."""
    return {
        "id": data.get("id"),
        "name": data.get("name"),
        "rating": data.get("rating", 0),
        "review_count": data.get("review_count", 0),
        "price": data.get("price", "N/A"),
        "is_currently_open": not data.get("is_closed", True),
        "phone": data.get("display_phone", "N/A"),
        "address": data.get("location", {}).get("display_address", []),
        "categories": [c.get("title") for c in data.get("categories", [])],
        "image_url": data.get("image_url", ""),
        "url": data.get("url", ""),
    }


def _popularity_score(business):
    """
    Popularity heuristic: rating × review_count.

    Returns a single float that combines quality (rating) with sample size
    (review count). Higher = more popular.
    """
    return business.get("rating", 0) * business.get("review_count", 0)


@compare_bp.route("/compare", methods=["GET"])
def compare_restaurants():
    """
    GET /api/compare?id1=<biz1>&id2=<biz2>

    Fires two simultaneous requests to Yelp's business details endpoint
    and runs the popularity heuristic to declare a winner.
    """
    id1 = request.args.get("id1", "").strip()
    id2 = request.args.get("id2", "").strip()

    if not id1 or not id2:
        return jsonify({
            "status": "error",
            "message": "Both 'id1' and 'id2' query parameters are required"
        }), 400

    if id1 == id2:
        return jsonify({
            "status": "error",
            "message": "Please provide two different business IDs to compare"
        }), 400

    headers = get_yelp_headers()

    try:
        # Fire both requests sequentially. (For a true parallel call you'd use
        # asyncio + aiohttp, but for two requests the wall-clock difference is
        # ~50ms which isn't worth the added complexity for a demo.)
        res1 = requests.get(
            f"{YELP_BASE_URL}/businesses/{id1}",
            headers=headers, timeout=REQUEST_TIMEOUT
        )
        res2 = requests.get(
            f"{YELP_BASE_URL}/businesses/{id2}",
            headers=headers, timeout=REQUEST_TIMEOUT
        )
        res1.raise_for_status()
        res2.raise_for_status()

        biz1 = _parse_business(res1.json())
        biz2 = _parse_business(res2.json())

        score1 = _popularity_score(biz1)
        score2 = _popularity_score(biz2)

        if score1 > score2:
            winner_name = biz1["name"]
            winner_id = biz1["id"]
        elif score2 > score1:
            winner_name = biz2["name"]
            winner_id = biz2["id"]
        else:
            winner_name = "It's a tie!"
            winner_id = None

        return jsonify({
            "status": "success",
            "comparison": {
                "restaurant_1": {**biz1, "popularity_score": round(score1, 2)},
                "restaurant_2": {**biz2, "popularity_score": round(score2, 2)},
                "winner": {
                    "name": winner_name,
                    "id": winner_id,
                    "score": round(max(score1, score2), 2),
                },
                "verdict": (
                    f"{winner_name} wins based on the popularity heuristic "
                    f"(Rating × Review Count)."
                ),
            },
        })

    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 404:
            return jsonify({
                "status": "error",
                "message": (
                    "One or both Yelp IDs were not found. Make sure both are "
                    "current — try searching first to get fresh IDs."
                ),
            }), 404
        return jsonify({"status": "error", "message": str(e)}), 500
    except requests.exceptions.RequestException as e:
        return jsonify({"status": "error", "message": str(e)}), 500
