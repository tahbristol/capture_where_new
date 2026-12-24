import time
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import Mock

import pytest
import requests

from capture_where import geocoding

HERE = {"latitude": 40.7, "longitude": -74.0, "note": "coffee"}


@pytest.fixture
def osm(monkeypatch):
    """Stand in for OpenStreetMap. Set osm.data, or osm.get.side_effect, per test."""
    fake = Mock()
    fake.data = {
        "display_name": "Cafe, 1, Main Street, Springfield, Illinois, 62701, United States",
        "address": {
            "house_number": "1",
            "road": "Main Street",
            "city": "Springfield",
            "state": "Illinois",
            "postcode": "62701",
            "country": "United States",
        },
    }
    fake.get = Mock(side_effect=lambda *a, **k: Mock(json=lambda: fake.data))
    monkeypatch.setattr(geocoding.requests, "get", fake.get)
    monkeypatch.setattr(geocoding, "SECONDS_BETWEEN_REQUESTS", 0)
    return fake


def test_save_list_and_delete(signup, osm):
    client = signup()
    response = client.post("/locations", json=HERE)
    assert response.status_code == 201
    assert response.json["location"] == "1 Main Street, Springfield, Illinois 62701, United States"
    sent = osm.get.call_args.kwargs
    assert (sent["params"]["lat"], sent["params"]["lon"]) == ("40.700000", "-74.000000")
    assert sent["headers"]["User-Agent"].startswith("captureWHERE")
    assert "1 Main St" in client.get("/locations").text

    assert client.post(response.json["delete_url"]).status_code == 302
    assert "1 Main St" not in client.get("/locations").text


def test_users_cannot_see_or_delete_each_others_addresses(signup, osm):
    owner, other = signup("a@example.com"), signup("b@example.com")
    delete_url = owner.post("/locations", json=HERE).json["delete_url"]
    assert "1 Main St" not in other.get("/locations").text
    assert other.post(delete_url).status_code == 404
    assert "1 Main St" in owner.get("/locations").text


def test_anonymous_visitors_are_turned_away(client, signup, osm):
    delete_url = signup().post("/locations", json=HERE).json["delete_url"]
    osm.get.reset_mock()
    assert client.get("/locations").location == "/login"
    assert client.post("/locations", json=HERE).status_code == 401
    assert client.post(delete_url).location == "/login"
    osm.get.assert_not_called()


@pytest.mark.parametrize(
    "change",
    [
        {"latitude": 91},
        {"longitude": -181},
        {"latitude": None},
        {"latitude": "40&key=x"},
        {"latitude": True},
        {"latitude": float("nan")},
        {"note": "x" * 256},
        {"note": 5},
        {"note": "a\x00b"},
    ],
)
def test_rejects_bad_input(signup, osm, change):
    response = signup().post("/locations", json=HERE | change)
    assert response.status_code == 400
    assert response.json["error"]
    osm.get.assert_not_called()


def test_rejects_json_that_is_not_an_object(signup):
    assert signup().post("/locations", json=[1]).status_code == 400


def test_no_address_found(signup, osm):
    osm.data = {"error": "Unable to geocode"}
    response = signup().post("/locations", json=HERE)
    assert response.status_code == 502
    assert "No address was found" in response.json["error"]


def test_place_without_a_road_uses_the_full_name(signup, osm):
    osm.data = {"display_name": "Lake Tahoe, United States", "address": {"water": "Lake Tahoe"}}
    response = signup().post("/locations", json=HERE)
    assert response.json["location"] == "Lake Tahoe, United States"


@pytest.mark.parametrize(
    "error",
    [
        requests.ConnectionError("url: /reverse?lat=40.7"),
        requests.HTTPError("url: /reverse?lat=40.7", response=Mock(status_code=429)),
    ],
)
def test_service_failure_does_not_log_coordinates(signup, osm, caplog, error):
    osm.get.side_effect = error
    response = signup().post("/locations", json=HERE)
    assert response.status_code == 502
    assert "unavailable" in response.json["error"]
    assert type(error).__name__ in caplog.text
    assert "40.7" not in caplog.text


def test_lookups_are_spaced_out(app, osm, monkeypatch):
    monkeypatch.setattr(geocoding, "SECONDS_BETWEEN_REQUESTS", 0.2)
    monkeypatch.setattr(geocoding, "_next_request_at", 0.0)
    started = time.monotonic()
    with ThreadPoolExecutor() as pool:
        list(pool.map(lambda _: geocoding.reverse_geocode(1, 2), range(3)))
    assert time.monotonic() - started >= 0.4


def test_notes_are_escaped(signup, osm):
    client = signup()
    client.post("/locations", json=HERE | {"note": "<script>alert(1)</script>"})
    page = client.get("/locations").text
    assert "<script>alert" not in page
    assert "&lt;script&gt;alert" in page
