"""The small map "stamp" on each postcard: one OpenStreetMap tile, with the place marked on it."""

import math

TILE_URL = "https://tile.openstreetmap.org/{zoom}/{x}/{y}.png"
TILE_SIZE = 256
ZOOMS = (17, 16, 15, 14)


def stamp_for(latitude, longitude):
    """Return the tile that shows a point nearest its middle, and the point's pixel position on it.

    Returns None without coordinates, as for addresses saved before the map was added.
    """
    if latitude is None or longitude is None:
        return None
    return min((_tile(latitude, longitude, zoom) for zoom in ZOOMS), key=_distance_from_middle)


def _tile(latitude, longitude, zoom):
    tiles = 2**zoom
    # Web Mercator maps stop short of the poles.
    latitude = math.radians(max(-85.0511, min(85.0511, latitude)))
    x = (longitude + 180) / 360 * tiles
    y = (1 - math.asinh(math.tan(latitude)) / math.pi) / 2 * tiles
    tile_x, tile_y = min(int(x), tiles - 1), min(int(y), tiles - 1)
    return {
        "url": TILE_URL.format(zoom=zoom, x=tile_x, y=tile_y),
        "x": round((x - tile_x) * TILE_SIZE),
        "y": round((y - tile_y) * TILE_SIZE),
    }


def _distance_from_middle(stamp):
    middle = TILE_SIZE / 2
    return max(abs(stamp["x"] - middle), abs(stamp["y"] - middle))
