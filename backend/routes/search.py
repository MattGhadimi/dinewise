"""
Search route - the main "browse restaurants" endpoint.

Wraps Yelp's /businesses/search with support for the filters required by the
syllabus: location, cuisine type (term), price range, and rating sort. Results
are normalized into a clean shape the frontend can render directly.
"""

import requests
from flask import Blueprint, request, jsonify
from config import YELP_BASE_URL, REQUEST_TIMEOUT, get_yelp_headers
from database import get_db

search_bp = Blueprint("search", __name__)


def _cache_restaurant(business):
    """
    Stores (or refreshes) a Yelp business in our local Restaurant cache table.
    This reduces Yelp API hits for repeat lookups and gives us a stable
    foreign-key target for the wishlist and reviews tables.
    """
    try:
        with get_db() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO restaurant
                    (yelp_id, name, cuisine_type, price_range, latitude, longitude)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                business.get("id"),
                business.get("name"),
                ", ".join(c.get("title", "") for c in business.get("categories", [])),
                business.get("price", "N/A"),
                business.get("coordinates", {}).get("latitude"),
                business.get("coordinates", {}).get("longitude"),
            ))
    except Exception as e:
        # Caching is best-effort — never fail the request because of a cache miss
        print(f"[cache warning] Could not cache restaurant: {e}")


@search_bp.route("/search", methods=["GET"])
def search_restaurants():
    """
    GET /api/search

    Query params:
        location (str): City / address / zip (default: "New York City")
        term (str): Cuisine or keyword (default: "pizza")
        price (str): "1", "2", "3", "4" or any combo like "1,2"
        sort_by (str): "best_match" | "rating" | "review_count" | "distance"
        limit (int): 1-20 (default: 10)
    """
    location = request.args.get("location", "New York City")
    term = request.args.get("term", "pizza")
    price = request.args.get("price")
    sort_by = request.args.get("sort_by", "best_match")
    limit = min(int(request.args.get("limit", 10)), 20)

    params = {
        "location": location,
        "term": term,
        "sort_by": sort_by,
        "limit": limit,
    }
    if price:
        params["price"] = price

    try:
        response = requests.get(
            f"{YELP_BASE_URL}/businesses/search",
            headers=get_yelp_headers(),
            params=params,
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        data = response.json()

        # Normalize Yelp's verbose response into a frontend-friendly shape
        results = []
        for biz in data.get("businesses", []):
            _cache_restaurant(biz)  # populate local cache
            results.append({
                "id": biz.get("id"),
                "name": biz.get("name"),
                "rating": biz.get("rating"),
                "review_count": biz.get("review_count"),
                "price": biz.get("price", "N/A"),
                "categories": [c.get("title") for c in biz.get("categories", [])],
                "phone": biz.get("display_phone", ""),
                "address": biz.get("location", {}).get("display_address", []),
                "image_url": biz.get("image_url", ""),
                "url": biz.get("url", ""),
                "is_closed": biz.get("is_closed", False),
                "coordinates": biz.get("coordinates", {}),
            })

        return jsonify({
            "status": "success",
            "metadata": {
                "total": data.get("total", 0),
                "returned": len(results),
                "location_searched": location,
                "term": term,
                "sort_by": sort_by,
            },
            "results": results,
        })

    except requests.exceptions.Timeout:
        return jsonify({"status": "error", "message": "Request timed out"}), 504
    except requests.exceptions.RequestException as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@search_bp.route("/business/<business_id>", methods=["GET"])
def business_details(business_id):
    """
    GET /api/business/<id>

    Fetches detailed information about a single business — used when a user
    clicks on a card to see the full restaurant page.
    """
    try:
        response = requests.get(
            f"{YELP_BASE_URL}/businesses/{business_id}",
            headers=get_yelp_headers(),
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        biz = response.json()

        return jsonify({
            "status": "success",
            "business": {
                "id": biz.get("id"),
                "name": biz.get("name"),
                "rating": biz.get("rating"),
                "review_count": biz.get("review_count"),
                "price": biz.get("price", "N/A"),
                "categories": [c.get("title") for c in biz.get("categories", [])],
                "phone": biz.get("display_phone", ""),
                "address": biz.get("location", {}).get("display_address", []),
                "image_url": biz.get("image_url", ""),
                "photos": biz.get("photos", []),
                "url": biz.get("url", ""),
                "is_closed": biz.get("is_closed", False),
                "hours": biz.get("hours", []),
                "coordinates": biz.get("coordinates", {}),
            },
        })

    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 404:
            return jsonify({
                "status": "error",
                "message": f"Business '{business_id}' not found on Yelp."
            }), 404
        return jsonify({"status": "error", "message": str(e)}), 500
    except requests.exceptions.RequestException as e:
        return jsonify({"status": "error", "message": str(e)}), 500
