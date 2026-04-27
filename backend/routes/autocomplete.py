"""
Autocomplete route - powers the predictive type-ahead search.

Hits Yelp's /autocomplete endpoint with a partial query string and returns
matching businesses, categories, and search terms. Designed to be called
on every keystroke from the frontend (which debounces calls).
"""

import requests
from flask import Blueprint, request, jsonify
from config import (
    YELP_BASE_URL, REQUEST_TIMEOUT,
    DEFAULT_LATITUDE, DEFAULT_LONGITUDE,
    get_yelp_headers,
)

autocomplete_bp = Blueprint("autocomplete", __name__)


@autocomplete_bp.route("/autocomplete", methods=["GET"])
def autocomplete():
    """
    GET /api/autocomplete?text=del&lat=...&lng=...

    Query params:
        text (str): Partial search string (default: "del")
        lat  (float, optional): Latitude bias
        lng  (float, optional): Longitude bias
    """
    text = request.args.get("text", "del").strip()
    lat = request.args.get("lat", DEFAULT_LATITUDE, type=float)
    lng = request.args.get("lng", DEFAULT_LONGITUDE, type=float)

    # Guard against empty queries — they would just return junk
    if not text:
        return jsonify({
            "status": "success",
            "businesses": [],
            "categories": [],
            "terms": []
        })

    url = f"{YELP_BASE_URL}/autocomplete"
    params = {"text": text, "latitude": lat, "longitude": lng}

    try:
        response = requests.get(
            url, headers=get_yelp_headers(), params=params, timeout=REQUEST_TIMEOUT
        )
        response.raise_for_status()
        data = response.json()

        # Trim Yelp's response down to just what the frontend needs
        return jsonify({
            "status": "success",
            "query": text,
            "businesses": [
                {"id": b.get("id"), "name": b.get("name")}
                for b in data.get("businesses", [])
            ],
            "categories": [
                {"alias": c.get("alias"), "title": c.get("title")}
                for c in data.get("categories", [])
            ],
            "terms": [
                {"text": t.get("text")}
                for t in data.get("terms", [])
            ],
        })

    except requests.exceptions.Timeout:
        return jsonify({
            "status": "error",
            "message": "Yelp API request timed out"
        }), 504
    except requests.exceptions.RequestException as e:
        return jsonify({"status": "error", "message": str(e)}), 500
