from flask import Flask, jsonify, redirect, render_template, request, url_for
from flask_login import current_user
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix

from capture_where import auth, config, locations
from capture_where.extensions import csrf, db, limiter, login_manager, migrate

CONTENT_SECURITY_POLICY = (
    "default-src 'self'; img-src 'self' data: https://tile.openstreetmap.org; "
    "object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
)


def create_app(settings=None):
    app = Flask(__name__)
    app.config.update(
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        MAX_CONTENT_LENGTH=64 * 1024,
        # Tokens last as long as the session, so a page left open keeps working.
        WTF_CSRF_TIME_LIMIT=None,
    )
    app.config.update(config.from_environment() if settings is None else settings)

    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)
    limiter.init_app(app)
    login_manager.init_app(app)

    app.register_blueprint(auth.bp)
    app.register_blueprint(locations.bp)
    app.register_error_handler(HTTPException, handle_http_error)
    app.after_request(set_security_headers)

    proxies = app.config.get("PROXY_COUNT", 0)
    if proxies:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=proxies, x_proto=proxies)
        if app.config["SESSION_COOKIE_SECURE"]:
            # Registered first so it runs ahead of the CSRF and rate limit checks.
            app.before_request_funcs.setdefault(None, []).insert(0, redirect_to_https)

    @app.get("/")
    def home():
        return redirect(
            url_for("locations.index" if current_user.is_authenticated else "auth.signup")
        )

    return app


def redirect_to_https():
    if not request.is_secure:
        return redirect(request.url.replace("http://", "https://", 1), code=308)


def handle_http_error(error):
    """Keep the response (and headers) of redirects etc., but give errors a friendly body."""
    if error.code is None or error.code < 400:
        return error
    message = {
        404: "We couldn't find that.",
        429: "Too many attempts. Please wait a while and try again.",
        500: "Something went wrong. Please try again.",
    }.get(error.code, error.description)
    if request.is_json:
        return jsonify(error=message), error.code
    return render_template("error.html", title=error.name, message=message), error.code


def set_security_headers(response):
    response.headers["Content-Security-Policy"] = CONTENT_SECURITY_POLICY
    response.headers["X-Content-Type-Options"] = "nosniff"
    # OpenStreetMap's map tiles need the site's origin. Paths are never sent to other sites.
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(self), camera=(), microphone=()"
    if request.is_secure:
        response.headers["Strict-Transport-Security"] = "max-age=31536000"
    if request.endpoint != "static":
        response.headers["Cache-Control"] = "no-store"
    return response
