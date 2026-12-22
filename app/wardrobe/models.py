from datetime import datetime, timezone

from ..crypto import UnreadableData, decrypt_json, encrypt_json
from ..extensions import db


def _now():
    return datetime.now(timezone.utc)


class WardrobeItem(db.Model):
    """One piece of clothing. Only plain facts (kind, colour, pattern) live here. The photo is stored
    separately, so listing items never loads image bytes."""

    __tablename__ = "wardrobe_items"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    kind = db.Column(db.String(32), nullable=False)
    colour = db.Column(db.String(16), nullable=False)
    pattern = db.Column(db.String(12), nullable=False, default="solid")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_now)
    last_worn_at = db.Column(db.DateTime(timezone=True), nullable=True)

    user = db.relationship("User", backref=db.backref("wardrobe_items", cascade="all, delete-orphan", lazy="dynamic"))
    photo = db.relationship("WardrobePhoto", uselist=False, cascade="all, delete-orphan", back_populates="item")


class WardrobePhoto(db.Model):
    __tablename__ = "wardrobe_photos"

    item_id = db.Column(db.Integer, db.ForeignKey("wardrobe_items.id", ondelete="CASCADE"), primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    display = db.Column(db.LargeBinary, nullable=False)
    thumb = db.Column(db.LargeBinary, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_now)

    item = db.relationship("WardrobeItem", back_populates="photo")


class WardrobeProfile(db.Model):
    """Style choices and the person's place, stored encrypted like the dietary profile."""

    __tablename__ = "wardrobe_profiles"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    data_enc = db.Column(db.Text, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_now, onupdate=_now)

    user = db.relationship("User", backref=db.backref("wardrobe_profile", cascade="all, delete-orphan", uselist=False))

    def data(self) -> dict | None:
        try:
            return decrypt_json(self.data_enc)
        except UnreadableData:
            return None

    def set_data(self, payload: dict) -> None:
        self.data_enc = encrypt_json(payload)
