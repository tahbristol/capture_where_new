# captureWHERE

A mobile-first web app for quickly saving where you are. Tap **Save location** and it looks up
the street address for your coordinates and stores it, with an optional note, so you can look
something up about the place later.

This is a rewrite of [capture_where](https://github.com/tahbristol/capture_where), built with
Flask, SQLAlchemy and [OpenStreetMap](https://www.openstreetmap.org/copyright) address data.

## Run it locally

You need [uv](https://docs.astral.sh/uv/).

1. Copy `.env.example` to `.env` and fill in `SECRET_KEY`.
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
| `COOKIE_SECURE` | no | Defaults to `true`. Set to `false` only for local http. |
| `PROXY_COUNT` | behind a proxy | Number of reverse proxies in front of the app (`1` on Render). Needed for HTTPS redirects. Leave at `0` with no proxy, or visitors could fake their address. |
| `CLIENT_IP_HEADER` | no | Header holding the visitor's IP address, for rate limits (`CF-Connecting-IP` on Render). Only set it if your host always overwrites that header. |
| `RATELIMIT_STORAGE_URI` | no | Defaults to memory, which each gunicorn worker counts separately. For shared limits use Redis (`redis://…`) and run `uv add redis`. |

## Deployment

The app is live at <https://capture-where.onrender.com>. It runs on Render's free plan, with its
Postgres database on Neon's free plan.

Merging to `main` deploys it: Render builds the app, applies any new migrations and restarts it.
If a merge doesn't start a deploy, use **Manual Deploy** in the Render dashboard and check that
Render's GitHub app has access to this repository.

The free service sleeps after 15 idle minutes, and the next visit takes about a minute to wake it.

### Set up a new copy

The live service was created directly, not from `render.yaml`, so applying that file as a Blueprint
creates a second, separate service. Only do this to set the app up from scratch:

1. In [Neon](https://console.neon.tech), create a project in **AWS US West 2 (Oregon)**, the same
   region as the Render service. Click **Connect**, turn **Connection pooling** off, and copy the
   connection string.
2. In [Render](https://dashboard.render.com), choose **New > Blueprint** and pick this repository.
   Paste the connection string as `DATABASE_URL`.

## Address lookups

Addresses come from OpenStreetMap's public Nominatim service, which is free and needs no key. Its
[usage policy](https://operations.osmfoundation.org/policies/nominatim/) allows light use only: at
most one lookup a second for the whole app. The app spaces lookups out within one process, so run a
single gunicorn worker. For heavier use, switch `capture_where/geocoding.py` to a paid provider or
your own Nominatim server.

The fonts, Zilla Slab and Libre Franklin, are bundled in `static/fonts` under the SIL Open Font License.
Each saved location also loads one OpenStreetMap tile as its stamp.

The map uses [Leaflet](https://leafletjs.com) (bundled in `static/leaflet`) with OpenStreetMap's
free tiles, under its [tile usage policy](https://operations.osmfoundation.org/policies/tiles/).

## Develop

```bash
uv run pytest
uv run ruff check .
```

Tests use in-memory SQLite. To run them on Postgres, point `TEST_DATABASE_URL` at an **empty,
disposable** database (its tables are dropped): `postgresql+psycopg://user:password@host/name`.

After changing `models.py`, create a migration with
`uv run flask --app wsgi db migrate -m "Describe the change"` and review it before committing.
