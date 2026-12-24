import os


def _required(name):
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"{name} is not set. See .env.example.")
    return value


def _database_url(url):
    """Use the psycopg 3 driver, whichever Postgres scheme the host hands us."""
    for scheme in ("postgres://", "postgresql://"):
        if url.startswith(scheme):
            return "postgresql+psycopg://" + url.removeprefix(scheme)
    return url


def from_environment():
    return {
        "SECRET_KEY": _required("SECRET_KEY"),
        "SQLALCHEMY_DATABASE_URI": _database_url(_required("DATABASE_URL")),
        # Serverless Postgres (Neon) drops idle connections, so test each one before use.
        "SQLALCHEMY_ENGINE_OPTIONS": {"pool_pre_ping": True},
        "GEO_API_KEY": os.environ.get("GEO_API_KEY"),
        "SESSION_COOKIE_SECURE": os.environ.get("COOKIE_SECURE", "true").lower() != "false",
        # Number of reverse proxies in front of the app.
        "PROXY_COUNT": int(os.environ.get("PROXY_COUNT", "0")),
        "CLIENT_IP_HEADER": os.environ.get("CLIENT_IP_HEADER"),
        "RATELIMIT_STORAGE_URI": os.environ.get("RATELIMIT_STORAGE_URI", "memory://"),
    }
