import pytest

from capture_where import config


@pytest.mark.parametrize("path", ["/login", "/signup", "/logout", "/locations/1/delete"])
def test_posts_need_a_csrf_token(make_app, path):
    client = make_app(WTF_CSRF_ENABLED=True).test_client()
    response = client.post(path)
    assert response.status_code == 400
    assert "CSRF" in response.text


def test_json_save_needs_a_csrf_token(make_app):
    response = make_app(WTF_CSRF_ENABLED=True).test_client().post("/locations", json={})
    assert response.status_code == 400
    assert "CSRF" in response.json["error"]


def test_login_is_rate_limited(make_app):
    client = make_app(RATELIMIT_ENABLED=True).test_client()
    form = {"email": "a@example.com", "password": "guess"}
    codes = [client.post("/login", data=form).status_code for _ in range(11)]
    assert codes == [200] * 10 + [429]
    assert client.get("/login").status_code == 200


def test_rate_limits_use_the_configured_client_ip_header(make_app):
    app = make_app(RATELIMIT_ENABLED=True, CLIENT_IP_HEADER="CF-Connecting-IP")
    client = app.test_client()

    def attempt(ip, forwarded_for):
        headers = {"CF-Connecting-IP": ip, "X-Forwarded-For": forwarded_for}
        return client.post("/login", headers=headers).status_code

    # Changing X-Forwarded-For doesn't get around the limit.
    assert [attempt("203.0.113.1", f"10.0.0.{n}") for n in range(11)] == [200] * 10 + [429]
    assert attempt("203.0.113.2", "10.0.0.1") == 200


def test_security_headers(client):
    headers = client.get("/login").headers
    assert "default-src 'self'" in headers["Content-Security-Policy"]
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["Cache-Control"] == "no-store"
    assert "Access-Control-Allow-Origin" not in headers


def test_http_is_redirected_to_https_behind_a_proxy(make_app):
    client = make_app(
        PROXY_COUNT=1, SESSION_COOKIE_SECURE=True, WTF_CSRF_ENABLED=True
    ).test_client()
    response = client.get("/login", headers={"X-Forwarded-Proto": "http"})
    assert response.status_code == 308
    assert response.location == "https://localhost/login"

    response = client.get("/login", headers={"X-Forwarded-Proto": "https"})
    assert response.status_code == 200
    assert "Strict-Transport-Security" in response.headers
    assert "Secure" in response.headers["Set-Cookie"]


def test_unknown_page_is_404(client):
    assert client.get("/nope").status_code == 404


def test_configuration_from_environment(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "s")
    monkeypatch.setenv("DATABASE_URL", "postgres://u:p@host/db")
    monkeypatch.delenv("COOKIE_SECURE", raising=False)
    settings = config.from_environment()
    assert settings["SQLALCHEMY_DATABASE_URI"] == "postgresql+psycopg://u:p@host/db"
    assert settings["SESSION_COOKIE_SECURE"] is True

    monkeypatch.delenv("SECRET_KEY")
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        config.from_environment()
