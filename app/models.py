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

    # ---- passwords: hashed with Argon2, never stored or logged in plain text ----
    def set_password(self, password: str) -> None:
        self.password_hash = _hasher.hash(password)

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
        return {
            "email": self.email,
            "display_name": self.display_name,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "dietary_needs": diet,
            "favourite_recipes": [f.recipe_slug for f in self.favorite_recipes],
            "recently_viewed_recipes": [v.recipe_slug for v in
                                        self.recipe_views.order_by(RecipeView.viewed_at.desc())],
            "tasks": tasks,
        }


@login_manager.user_loader
def load_user(user_id: str):
    try:
        return db.session.get(User, int(user_id))
    except (TypeError, ValueError):
        return None
