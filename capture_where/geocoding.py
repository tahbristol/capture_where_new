"""Reverse geocoding with the Google Geocoding API."""

import requests
from flask import current_app

GEOCODE_URL = "https://maps.googleapis.com/maps/api/geocode/json"


class GeocodingError(Exception):
    """The lookup failed. The message is safe to show to users."""


def reverse_geocode(latitude, longitude):
    """Return the street address nearest to the coordinates."""
    unavailable = GeocodingError("Address lookup is unavailable right now. Please try again later.")
    api_key = current_app.config.get("GEO_API_KEY")
    if not api_key:
        current_app.logger.error("GEO_API_KEY is not set")
        raise unavailable

    try:
        response = requests.get(
            GEOCODE_URL, params={"latlng": f"{latitude},{longitude}", "key": api_key}, timeout=10
        )
        data = response.json()
    except requests.RequestException as error:
        # The exception text contains the request URL, and so the API key. Log only its type.
        current_app.logger.error("Geocoding request failed: %s", type(error).__name__)
        raise unavailable from None

    status = data.get("status")
    if status == "ZERO_RESULTS":
        raise GeocodingError("No address was found for your location.")
    if status != "OK" or not data.get("results"):
        current_app.logger.error("Geocoding failed: %s %s", status, data.get("error_message", ""))
        raise unavailable
    return data["results"][0]["formatted_address"]
