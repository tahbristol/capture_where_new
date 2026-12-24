"""Reverse geocoding with OpenStreetMap's Nominatim service.

Usage policy: https://operations.osmfoundation.org/policies/nominatim/
It asks for an identifying User-Agent, at most one request per second, and attribution
(shown on the locations page).
"""

import threading
import time

import requests
from flask import current_app

GEOCODE_URL = "https://nominatim.openstreetmap.org/reverse"
USER_AGENT = "captureWHERE/2.0"
SECONDS_BETWEEN_REQUESTS = 1

_turn = threading.Lock()
_next_request_at = 0.0


class GeocodingError(Exception):
    """The lookup failed. The message is safe to show to users."""


def reverse_geocode(latitude, longitude):
    """Return the street address nearest to the coordinates."""
    _wait_for_turn()
    try:
        response = requests.get(
            GEOCODE_URL,
            params={
                "format": "jsonv2",
                "lat": f"{latitude:.6f}",
                "lon": f"{longitude:.6f}",
                "accept-language": "en",
            },
            headers={"User-Agent": USER_AGENT},
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as error:
        # The exception text contains the user's coordinates. Log only what went wrong.
        status = error.response.status_code if error.response is not None else "no response"
        current_app.logger.error("Geocoding failed: %s (%s)", type(error).__name__, status)
        raise GeocodingError(
            "Address lookup is unavailable right now. Please try again later."
        ) from None

    if not data.get("display_name"):
        raise GeocodingError("No address was found for your location.")
    return _format_address(data)


def _wait_for_turn():
    """Space requests out across threads. Relies on running a single worker process."""
    global _next_request_at
    with _turn:
        time.sleep(max(0, _next_request_at - time.monotonic()))
        _next_request_at = time.monotonic() + SECONDS_BETWEEN_REQUESTS


def _format_address(data):
    """Shorten to "350 5th Avenue, New York, New York 10118, United States"."""
    parts = data.get("address", {})
    if not parts.get("road"):
        return data["display_name"]
    place = next((parts[k] for k in ("city", "town", "village", "hamlet") if k in parts), None)
    lines = [
        f"{parts.get('house_number', '')} {parts['road']}",
        place or parts.get("county", ""),
        f"{parts.get('state', '')} {parts.get('postcode', '')}",
        parts.get("country", ""),
    ]
    return ", ".join(line.strip() for line in lines if line.strip())
