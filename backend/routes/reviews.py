"""
Reviews route - fetches review excerpts for a Yelp business.

Note: Yelp's reviews endpoint occasionally returns 404 for legacy aliases
(e.g. when Yelp retires or merges a business listing). We handle this
gracefully by returning a clean JSON error to the frontend instead of a
raw stack trace.
"""

import requests
from flask import Blueprint, request, jsonify
from config import YELP_BASE_URL, REQUEST_TIMEOUT, get_yelp_headers

reviews_bp = Blueprint("reviews", __name__)


@reviews_bp.route("/reviews", methods=["GET"])
def get_reviews():
    """
    GET /api/reviews?id=<business_id>

    Returns up to 3 review excerpts for the given Yelp business ID.
    """
    business_id = request.args.get("id", "").strip()

    if not business_id:
        return jsonify({
            "status": "error",
            "message": "Missing required 'id' parameter"
        }), 400

    url = f"{YELP_BASE_URL}/businesses/{business_id}/reviews"

    try:
        response = requests.get(
            url, headers=get_yelp_headers(), timeout=REQUEST_TIMEOUT
        )
        response.raise_for_status()
        data = response.json()

        # Clean up the review payload for the frontend
        reviews = []
        for review in data.get("reviews", []):
            user = review.get("user", {})
            reviews.append({
                "rating": review.get("rating"),
                "text": review.get("text", ""),
                "time_created": review.get("time_created", ""),
                "url": review.get("url", ""),
                "user_name": user.get("name", "Anonymous"),
                "user_image": user.get("image_url", ""),
            })

        return jsonify({
            "status": "success",
            "business_id": business_id,
            "total": data.get("total", len(reviews)),
            "reviews": reviews,
        })

    except requests.exceptions.HTTPError as e:
        # Special-case the 404 with a helpful message - this was the bug
        # in the original midterm demo (legacy aliases like joes-pizza-new-york-5)
        if e.response.status_code == 404:
            return jsonify({
                "status": "error",
                "code": 404,
                "message": (
                    f"Business '{business_id}' was not found on Yelp. "
                    "This usually happens when a Yelp ID has been retired or "
                    "updated. Try searching for the restaurant first to get "
                    "the current ID."
                ),
            }), 404
        return jsonify({
            "status": "error",
            "code": e.response.status_code,
            "message": f"Yelp API error: {e}"
        }), 500

    except requests.exceptions.Timeout:
        return jsonify({"status": "error", "message": "Request timed out"}), 504
    except requests.exceptions.RequestException as e:
        return jsonify({"status": "error", "message": str(e)}), 500
