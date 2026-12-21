from datetime import datetime, timezone

from ..crypto import UnreadableData, decrypt_json, encrypt_json
from ..extensions import db

UNREADABLE_TITLE = "(this task could not be read)"


def _now():
    return datetime.now(timezone.utc)


class Task(db.Model):
    """One thing to do. The words (title and notes) are stored encrypted, because they can say a lot
    about someone's life. Only the plain facts needed to sort tasks (importance, due date, size) are
    stored as normal columns."""

    __tablename__ = "tasks"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    text_enc = db.Column(db.Text, nullable=False)
    importance = db.Column(db.Integer, nullable=False, default=2)  # 1 nice to do, 2 important, 3 really important
    due_date = db.Column(db.Date, nullable=True)
    minutes = db.Column(db.Integer, nullable=True)  # rough time needed
    effort = db.Column(db.Integer, nullable=True)  # 1 light, 2 medium, 3 heavy (None = guess from minutes)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_now)
    completed_at = db.Column(db.DateTime(timezone=True), nullable=True, index=True)
    reviewed_at = db.Column(db.DateTime(timezone=True), nullable=True)  # "yes, I still want this"

    user = db.relationship("User", backref=db.backref("tasks", cascade="all, delete-orphan", lazy="dynamic"))

    # ---- the encrypted words ----
    def _text(self) -> dict:
        cached = getattr(self, "_text_cache", None)
        if cached is None:
            try:
                cached = decrypt_json(self.text_enc)
            except UnreadableData:
                cached = {"title": UNREADABLE_TITLE, "notes": "", "unreadable": True}
            self._text_cache = cached
        return cached

    @property
    def title(self) -> str:
        return self._text().get("title", "")

    @property
    def notes(self) -> str:
        return self._text().get("notes", "")

    @property
    def unreadable(self) -> bool:
        return bool(self._text().get("unreadable"))

    def set_text(self, title: str, notes: str = "") -> None:
        self.text_enc = encrypt_json({"title": title, "notes": notes})
        self._text_cache = {"title": title, "notes": notes}

    @property
    def is_done(self) -> bool:
        return self.completed_at is not None

    def __repr__(self):
        return f"<Task {self.id}>"
