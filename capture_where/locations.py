from flask import Blueprint, abort, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from capture_where.extensions import db, limiter
from capture_where.geocoding import GeocodingError, reverse_geocode
from capture_where.models import NOTE_MAX, Address

bp = Blueprint("locations", __name__, url_prefix="/locations")


def _coordinate(value, limit):
    if isinstance(value, bool) or not isinstance(value, int | float) or not abs(value) <= limit:
        abort(400, "Those coordinates aren't valid.")
    return value


def _note(value):
    if not isinstance(value, str) or "\x00" in value:
        abort(400, "That note isn't valid.")
    value = value.strip()
    if len(value) > NOTE_MAX:
        abort(400, f"Notes can be at most {NOTE_MAX} characters.")
    return value


@bp.get("")
@login_required
def index():
    return render_template("locations.html", addresses=current_user.addresses, note_max=NOTE_MAX)


@bp.get("/map")
@login_required
def show_map():
    addresses = current_user.addresses
    points = [
        {
            "location": address.location,
            "note": address.note,
            "latitude": address.latitude,
            "longitude": address.longitude,
        }
        for address in addresses
        if address.latitude is not None and address.longitude is not None
    ]
    return render_template("map.html", points=points, unmapped=len(addresses) - len(points))


@bp.post("")
@limiter.limit("20 per minute; 200 per day")
@login_required
def create():
    data = request.get_json()
    if not isinstance(data, dict):
        abort(400, "Expected a JSON object.")
    latitude = _coordinate(data.get("latitude"), 90)
    longitude = _coordinate(data.get("longitude"), 180)
    note = _note(data.get("note", ""))

    try:
        location = reverse_geocode(latitude, longitude)
    except GeocodingError as error:
        return jsonify(error=str(error)), 502

    address = Address(
        location=location,
        note=note,
        latitude=latitude,
        longitude=longitude,
        user_id=current_user.id,
    )
    db.session.add(address)
    db.session.commit()
    return jsonify(
        location=address.location,
        note=address.note,
        delete_url=url_for("locations.delete", address_id=address.id),
    ), 201


@bp.post("/<int(max=2147483647):address_id>/delete")
@login_required
def delete(address_id):
    # Scoped to the current user, so someone else's address looks like it doesn't exist.
    address = db.first_or_404(db.select(Address).filter_by(id=address_id, user_id=current_user.id))
    db.session.delete(address)
    db.session.commit()
    return redirect(url_for("locations.index"))
