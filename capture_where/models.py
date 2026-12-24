from flask_login import UserMixin
from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from werkzeug.security import check_password_hash, generate_password_hash

from capture_where.extensions import db, login_manager
from capture_where.stamps import stamp_for

EMAIL_MAX = 254
NOTE_MAX = 255


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(EMAIL_MAX), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    addresses: Mapped[list["Address"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", order_by="Address.id"
    )

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Address(db.Model):
    __tablename__ = "addresses"

    id: Mapped[int] = mapped_column(primary_key=True)
    location: Mapped[str] = mapped_column(Text)
    note: Mapped[str] = mapped_column(String(NOTE_MAX), default="")
    # Empty for addresses saved before the map was added.
    latitude: Mapped[float | None]
    longitude: Mapped[float | None]
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    user: Mapped[User] = relationship(back_populates="addresses")

    @property
    def street(self):
        return self.location.partition(", ")[0]

    @property
    def area(self):
        return self.location.partition(", ")[2]

    @property
    def stamp(self):
        return stamp_for(self.latitude, self.longitude)

    def to_postcard(self):
        """What the page's scripts need to draw this address."""
        return {
            "street": self.street,
            "area": self.area,
            "note": self.note,
            "stamp": self.stamp,
        }


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))
