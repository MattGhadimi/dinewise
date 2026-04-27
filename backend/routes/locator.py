"""
Locator route - geospatial proximity search.

Given a lat/lng (defaulting to NYU Tandon's coordinates), returns the closest
restaurants sorted by distance. Yelp returns distances in meters; we convert
to miles for an American audience.
"""

import requests
from flask import Blueprint, request, jsonify
from config import (
    YELP_BASE_URL, REQUEST_TIMEOUT,
    DEFAULT_LATITUDE, DEFAULT_LONGITUDE,
    get_yelp_headers,
)

locator_bp = Blueprint("locator", __name__)

# 1 meter = 0.000621371 miles (defined constant for readability)
METERS_TO_MILES = 0.000621371


@locator_bp.route("/locator", methods=["GET"])
def store_locator():
    """
    GET /api/locator

    Query params:
        lat (float): Center latitude (default: NYU Tandon)
        lng (float): Center longitude (default: NYU Tandon)
        radius (int): Search radius in meters (default: 1609 = 1 mile, max 40000)
        limit (int): Number of results (default: 10, max: 20)
    """
    lat = request.args.get("lat", DEFAULT_LATITUDE, type=float)
    lng = request.args.get("lng", DEFAULT_LONGITUDE, type=float)
    radius = min(int(request.args.get("radius", 1609)), 40000)  # Yelp max is 40km
    limit = min(int(request.args.get("limit", 10)), 20)

    params = {
        "latitude": lat,
        "longitude": lng,
        "radius": radius,
        "categories": "restaurants",
        "sort_by": "distance",
        "limit": limit,
    }

    try:
        response = requests.get(
            f"{YELP_BASE_URL}/businesses/search",
            headers=get_yelp_headers(),
            params=params,
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        data = response.json()

        nearby = []
        for biz in data.get("businesses", []):
            distance_meters = biz.get("distance", 0)
            distance_miles = round(distance_meters * METERS_TO_MILES, 2)

            address_lines = biz.get("location", {}).get("display_address", [])

            nearby.append({
                "id": biz.get("id"),
                "name": biz.get("name"),
                "rating": biz.get("rating"),
                "review_count": biz.get("review_count"),
                "price": biz.get("price", "N/A"),
                "categories": [c.get("title") for c in biz.get("categories", [])],
                "phone": biz.get("display_phone", "N/A"),
                "address": address_lines[0] if address_lines else "Address unavailable",
                "full_address": address_lines,
                "distance_meters": round(distance_meters, 1),
                "distance_miles": distance_miles,
                "distance_label": f"{distance_miles} mi",
                "image_url": biz.get("image_url", ""),
                "coordinates": biz.get("coordinates", {}),
            })

        return jsonify({
            "status": "success",
            "search_center": {
                "latitude": lat,
                "longitude": lng,
                "radius_meters": radius,
                "radius_miles": round(radius * METERS_TO_MILES, 2),
            },
            "total_found": data.get("total", 0),
            "nearby_restaurants": nearby,
        })

    except requests.exceptions.RequestException as e:
        return jsonify({"status": "error", "message": str(e)}), 500
