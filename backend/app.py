"""
DineWise Backend - Main Flask Application
Team Culinary Coders | NYU Tandon LeetCode Bootcamp Spring 2026

This is the main entrypoint for the DineWise Flask server. It registers all
modular blueprints (search, reviews, compare, locator, wishlist, etc.) and
serves the frontend single-page application.

Run with:
    python app.py
Then open:
    http://127.0.0.1:5000/
"""

import os
from flask import Flask, send_from_directory, jsonify
from flask_cors import CORS

# Local module imports (each route lives in its own file under /routes)
from database import init_db
from routes.search import search_bp
from routes.autocomplete import autocomplete_bp
from routes.reviews import reviews_bp
from routes.compare import compare_bp
from routes.locator import locator_bp
from routes.wishlist import wishlist_bp
from routes.notifications import notifications_bp


def create_app():
    """Application factory pattern - creates and configures the Flask app."""
    # Frontend lives one directory up, in /frontend
    frontend_dir = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "frontend")
    )

    app = Flask(__name__, static_folder=frontend_dir, static_url_path="")

    # Enable CORS so the frontend can call the API from any origin during demos
    CORS(app)

    # Initialize the SQLite database on startup
    init_db()

    # Register all the API blueprints under /api
    app.register_blueprint(search_bp, url_prefix="/api")
    app.register_blueprint(autocomplete_bp, url_prefix="/api")
    app.register_blueprint(reviews_bp, url_prefix="/api")
    app.register_blueprint(compare_bp, url_prefix="/api")
    app.register_blueprint(locator_bp, url_prefix="/api")
    app.register_blueprint(wishlist_bp, url_prefix="/api")
    app.register_blueprint(notifications_bp, url_prefix="/api")

    # ---- Frontend serving ----
    @app.route("/")
    def index():
        """Serve the main frontend HTML page."""
        return send_from_directory(frontend_dir, "index.html")

    @app.route("/<path:path>")
    def static_proxy(path):
        """Serve any other static file from the frontend folder (css, js, images)."""
        full_path = os.path.join(frontend_dir, path)
        if os.path.exists(full_path):
            return send_from_directory(frontend_dir, path)
        # Fallback to index.html for any unknown route (SPA-friendly)
        return send_from_directory(frontend_dir, "index.html")

    # ---- Health check endpoint ----
    @app.route("/api/health")
    def health():
        """Quick endpoint to confirm the server is alive. Useful in demos."""
        return jsonify({
            "status": "ok",
            "service": "DineWise Backend",
            "team": "Culinary Coders",
            "version": "2.0"
        })

    # ---- Global error handlers ----
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({"status": "error", "message": "Endpoint not found"}), 404

    @app.errorhandler(500)
    def server_error(error):
        return jsonify({"status": "error", "message": "Internal server error"}), 500

    return app


if __name__ == "__main__":
    app = create_app()
    print("=" * 60)
    print("  DineWise Backend - Culinary Coders")
    print("  NYU Tandon LeetCode Bootcamp")
    print("=" * 60)
    print("  Server running at: http://127.0.0.1:5000")
    print("  Open that URL in your browser to view the demo!")
    print("=" * 60)
    app.run(debug=True, host="127.0.0.1", port=5000)
