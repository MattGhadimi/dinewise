"""
Configuration module for DineWise.

Loads the Yelp API key from a .env file (preferred) or environment variable.
Falls back to a hardcoded demo key so the app still runs out-of-the-box for
the presentation. In production you would NEVER commit an API key.
"""

import os
from pathlib import Path

# Try to load .env file if python-dotenv is installed
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent / ".env"
    if env_path.exists():
        load_dotenv(env_path)
except ImportError:
    # python-dotenv is optional - if not installed, just use os.environ directly
    pass


# Yelp Fusion API key — loaded from environment, with a demo fallback.
# For tomorrow's demo this will work; afterwards please rotate the key.
YELP_API_KEY = os.environ.get(
    "YELP_API_KEY",
    "dkw0FRuzlFAVgRoPVv3_LM-39uOmSGAnmHTP0ifHfg0DFv-mif76iBWzah7D86xIoAsI2OPMIUBKeu9_kLqwqUXTP7l533qpYBlGMbKto3lO0HdlENvj4Gt1hFLJaXYx"
)

# Yelp API base URL - all endpoints live under /v3
YELP_BASE_URL = "https://api.yelp.com/v3"

# SQLite database path
DATABASE_PATH = os.path.join(os.path.dirname(__file__), "dinewise.db")

# Default coordinates: NYU Tandon School of Engineering, Brooklyn, NY
DEFAULT_LATITUDE = 40.6943
DEFAULT_LONGITUDE = -73.9868

# Request timeout for outbound Yelp API calls (seconds)
REQUEST_TIMEOUT = 10


def get_yelp_headers():
    """
    Returns the standard headers required for any Yelp Fusion API request.
    Centralized so we never duplicate the auth logic across routes.
    """
    return {
        "accept": "application/json",
        "Authorization": f"Bearer {YELP_API_KEY}",
    }
