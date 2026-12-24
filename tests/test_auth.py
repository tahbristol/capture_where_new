import pytest
from conftest import PASSWORD

from capture_where.extensions import db
from capture_where.models import User


def test_signup_logs_in_and_hashes_password(app, signup):
    client = signup("New@Example.com")
    page = client.get("/locations")
    assert page.status_code == 200
    assert "Account created for new@example.com" in page.text
    with app.app_context():
        user = db.session.scalar(db.select(User))
        assert PASSWORD not in user.password_hash


@pytest.mark.parametrize(
    ("data", "message"),
    [
        ({"email": "nope"}, "Invalid email"),
        ({"password": "short", "password_confirmation": "short"}, "between 10 and 128"),
        ({"password_confirmation": "different"}, "Passwords must match"),
    ],
)
def test_signup_validation(client, data, message):
    form = {"email": "a@example.com", "password": PASSWORD, "password_confirmation": PASSWORD}
    assert message in client.post("/signup", data=form | data).text


def test_signup_rejects_taken_email_in_any_case(client, signup):
    signup("a@example.com")
    form = {"email": "A@example.com", "password": PASSWORD, "password_confirmation": PASSWORD}
    assert "already been taken" in client.post("/signup", data=form).text


def test_login_and_logout(client, signup):
    signup()
    response = client.post("/login", data={"email": "a@example.com", "password": PASSWORD})
    assert response.location == "/locations"
    assert client.get("/logout").status_code == 405
    client.post("/logout")
    assert client.get("/locations").location == "/login"


@pytest.mark.parametrize("email", ["a@example.com", "unknown@example.com"])
def test_login_failure_does_not_reveal_whether_account_exists(client, signup, email):
    signup()
    page = client.post("/login", data={"email": email, "password": "wrong password"})
    assert "Login unsuccessful" in page.text
    assert client.get("/locations").status_code == 302
