from unittest.mock import Mock

import pytest
import requests

from capture_where import geocoding

HERE = {"latitude": 40.7, "longitude": -74.0, "note": "coffee"}


@pytest.fixture
def google(monkeypatch):
    """Stand in for Google's API. Set google.data, or google.get.side_effect, per test."""
    fake = Mock()
    fake.data = {"status": "OK", "results": [{"formatted_address": "1 Main St"}]}
    fake.get = Mock(side_effect=lambda *a, **k: Mock(json=lambda: fake.data))
    monkeypatch.setattr(geocoding.requests, "get", fake.get)
    return fake


def test_save_list_and_delete(signup, google):
    client = signup()
    response = client.post("/locations", json=HERE)
    assert response.status_code == 201
    assert response.json["location"] == "1 Main St"
    assert google.get.call_args.kwargs["params"]["latlng"] == "40.7,-74.0"
    assert "1 Main St" in client.get("/locations").text

    assert client.post(response.json["delete_url"]).status_code == 302
    assert "1 Main St" not in client.get("/locations").text


def test_users_cannot_see_or_delete_each_others_addresses(signup, google):
    owner, other = signup("a@example.com"), signup("b@example.com")
    delete_url = owner.post("/locations", json=HERE).json["delete_url"]
    assert "1 Main St" not in other.get("/locations").text
    assert other.post(delete_url).status_code == 404
    assert "1 Main St" in owner.get("/locations").text


def test_anonymous_visitors_are_turned_away(client, signup, google):
    delete_url = signup().post("/locations", json=HERE).json["delete_url"]
    google.get.reset_mock()
    assert client.get("/locations").location == "/login"
    assert client.post("/locations", json=HERE).status_code == 401
    assert client.post(delete_url).location == "/login"
    google.get.assert_not_called()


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
def test_rejects_bad_input(signup, google, change):
    response = signup().post("/locations", json=HERE | change)
    assert response.status_code == 400
    assert response.json["error"]
    google.get.assert_not_called()


def test_rejects_json_that_is_not_an_object(signup):
    assert signup().post("/locations", json=[1]).status_code == 400


@pytest.mark.parametrize(
    ("data", "message"),
    [
        ({"status": "ZERO_RESULTS", "results": []}, "No address was found"),
        ({"status": "REQUEST_DENIED"}, "unavailable"),
        ({"status": "OVER_QUERY_LIMIT"}, "unavailable"),
    ],
)
def test_google_errors_are_reported(signup, google, data, message):
    google.data = data
    response = signup().post("/locations", json=HERE)
    assert response.status_code == 502
    assert message in response.json["error"]


def test_network_failure_does_not_log_api_key(signup, google, caplog):
    google.get.side_effect = requests.ConnectionError("url: /json?key=test-key")
    assert signup().post("/locations", json=HERE).status_code == 502
    assert "ConnectionError" in caplog.text
    assert "test-key" not in caplog.text


def test_notes_are_escaped(signup, google):
    client = signup()
    client.post("/locations", json=HERE | {"note": "<script>alert(1)</script>"})
    page = client.get("/locations").text
    assert "<script>alert" not in page
    assert "&lt;script&gt;alert" in page
