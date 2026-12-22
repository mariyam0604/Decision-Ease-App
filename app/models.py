from datetime import datetime, timezone

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from flask_login import UserMixin

from .extensions import db, login_manager

_hasher = PasswordHasher()
# Used to keep login timing similar whether or not the email exists.
_DUMMY_HASH = _hasher.hash("not-a-real-password")


def utcnow():
    return datetime.now(timezone.utc)


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(254), unique=True, nullable=False, index=True)
    display_name = db.Column(db.String(60), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    email_verified_at = db.Column(db.DateTime(timezone=True), nullable=True)
    # Bumped whenever the password changes. Login sessions carry it, so changing or resetting the
    # password signs out every other device (and anyone who had stolen a session).
    auth_version = db.Column(db.Integer, nullable=False, default=0, server_default="0")

    @property
    def email_verified(self) -> bool:
        return self.email_verified_at is not None

    def get_id(self) -> str:
        return f"{self.id}:{self.auth_version}"

    # ---- passwords: hashed with Argon2, never stored or logged in plain text ----
    def set_password(self, password: str) -> None:
        self.password_hash = _hasher.hash(password)

    def change_password(self, password: str) -> None:
        """Set a new password and end every other login session."""
        self.set_password(password)
        self.auth_version = (self.auth_version or 0) + 1

    def check_password(self, password: str) -> bool:
        try:
            ok = _hasher.verify(self.password_hash, password)
        except (VerificationError, InvalidHashError):
            return False
        if ok and _hasher.check_needs_rehash(self.password_hash):
            self.set_password(password)
            db.session.commit()
        return ok

    @staticmethod
    def fake_check(password: str) -> None:
        """Spend the same time as a real check when the email is unknown."""
        try:
            _hasher.verify(_DUMMY_HASH, password)
        except (VerificationError, InvalidHashError):
            pass

    def export_data(self) -> dict:
        """Everything we store about this user (used by 'Download my data')."""
        from .meals.models import RecipeView
        from .meals.profile import ProfileMissing, ProfileUnreadable, profile_data

        try:
            diet = profile_data(self)
        except ProfileMissing:
            diet = None
        except ProfileUnreadable:
            diet = "saved, but could not be decrypted"
        from .tasks.models import Task

        tasks = []
        for t in self.tasks.order_by(Task.id):
            tasks.append({
                "title": t.title, "notes": t.notes,
                "importance": t.importance, "due_date": t.due_date.isoformat() if t.due_date else None,
                "minutes": t.minutes, "effort": t.effort,
                "created_at": t.created_at.isoformat() if t.created_at else None,
                "completed_at": t.completed_at.isoformat() if t.completed_at else None,
            })
        from .wardrobe.profile import load_style
        from .wardrobe.models import WardrobeItem

        wardrobe = []
        for item in self.wardrobe_items.order_by(WardrobeItem.id):
            photo = None
            if item.photo is not None:
                import base64
                photo = "data:image/webp;base64," + base64.b64encode(bytes(item.photo.display)).decode("ascii")
            wardrobe.append({
                "kind": item.kind, "colour": item.colour, "pattern": item.pattern,
                "added_at": item.created_at.isoformat() if item.created_at else None,
                "last_worn_at": item.last_worn_at.isoformat() if item.last_worn_at else None,
                "photo": photo,
            })
        return {
            "email": self.email,
            "display_name": self.display_name,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "email_verified": self.email_verified,
            "dietary_needs": diet,
            "favourite_recipes": [f.recipe_slug for f in self.favorite_recipes],
            "recently_viewed_recipes": [v.recipe_slug for v in
                                        self.recipe_views.order_by(RecipeView.viewed_at.desc())],
            "tasks": tasks,
            "wardrobe_style": load_style(self),
            "wardrobe_items": wardrobe,
        }


@login_manager.user_loader
def load_user(user_id: str):
    # Session ids look like "12:3" (user 12, auth version 3). Sessions from before this existed are
    # just "12", which counts as version 0.
    raw_id, _, raw_version = str(user_id).partition(":")
    try:
        user = db.session.get(User, int(raw_id))
        version = int(raw_version) if raw_version else 0
    except (TypeError, ValueError):
        return None
    if user is None or (user.auth_version or 0) != version:
        return None
    return user
