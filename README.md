# captureWHERE

A mobile-first web app for quickly saving where you are. Tap **Save location** and it looks up
the street address for your coordinates and stores it, with an optional note, so you can look
something up about the place later.

This is a rewrite of [capture_where](https://github.com/tahbristol/capture_where), built with
Flask, SQLAlchemy and the Google Geocoding API.

## Run it locally

You need [uv](https://docs.astral.sh/uv/) and a Google Maps Platform API key with the Geocoding
API enabled.

1. Copy `.env.example` to `.env` and fill in `SECRET_KEY` and `GEO_API_KEY`.
2. Install dependencies, create the database and start the app:

   ```bash
   uv sync
   uv run flask --app wsgi db upgrade
   uv run flask --app wsgi run --debug
   ```

3. Open <http://localhost:5000>. Browsers only share location with `localhost` or HTTPS sites.

## Settings

| Variable | Required | Purpose |
| --- | --- | --- |
| `SECRET_KEY` | yes | Signs session cookies. Use a long random value and keep it private. |
| `DATABASE_URL` | yes | Postgres in production, SQLite for development. |
| `GEO_API_KEY` | to save locations | Google Geocoding API key. |
| `COOKIE_SECURE` | no | Defaults to `true`. Set to `false` only for local http. |
| `PROXY_COUNT` | behind a proxy | Number of reverse proxies in front of the app (`1` on Render). Needed for HTTPS redirects. Leave at `0` with no proxy, or visitors could fake their address. |
| `CLIENT_IP_HEADER` | no | Header holding the visitor's IP address, for rate limits (`CF-Connecting-IP` on Render). Only set it if your host always overwrites that header. |
| `RATELIMIT_STORAGE_URI` | no | Defaults to memory, which each gunicorn worker counts separately. For shared limits use Redis (`redis://…`) and run `uv add redis`. |

## Deploy for free on Render and Neon

`render.yaml` describes the whole setup, on Render's free plan.

1. In [Neon](https://console.neon.tech), create a project in **AWS US West 2 (Oregon)**, the same
   region as the Render service. Click **Connect**, turn **Connection pooling** off, and copy the
   connection string.
2. In the Google Cloud console, create an API key restricted to the Geocoding API, and set a daily
   quota on that API (300 a day stays inside the 10,000 free lookups a month).
3. In [Render](https://dashboard.render.com), choose **New > Blueprint** and pick this repository.
   Paste the connection string as `DATABASE_URL` and the Google key as `GEO_API_KEY`.

Render redeploys on every push to `main`. The free service sleeps after 15 idle minutes, and the
next visit takes about a minute to wake it.

## Develop

```bash
uv run pytest
uv run ruff check .
```

Tests use in-memory SQLite. To run them on Postgres, point `TEST_DATABASE_URL` at an **empty,
disposable** database (its tables are dropped): `postgresql+psycopg://user:password@host/name`.

After changing `models.py`, create a migration with
`uv run flask --app wsgi db migrate -m "Describe the change"` and review it before committing.
