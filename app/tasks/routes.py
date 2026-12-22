from datetime import date, datetime, timedelta, timezone

from flask import Blueprint, Response, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ..auth.routes import _is_safe_next
from ..extensions import db
from ..meals.routes import MOOD_LABELS
from . import engine
from .engine import EFFORT_LABELS, IMPORTANCE_LABELS, MOODS, QUADRANT_LABELS, QUADRANTS, TaskInfo
from .ical import google_calendar_link, make_ics
from .models import Task

bp = Blueprint("tasks", __name__, url_prefix="/tasks")

MAX_OPEN = 300
MAX_TOTAL = 1000
MAX_TITLE = 120
MAX_NOTES = 500
MINUTES_CHOICES = (5, 15, 30, 60, 120)
FREE_TIME_CHOICES = (15, 30, 60)
KEEP_DONE_DAYS = 60


# ------------------------------------------------------------- helpers ----
def local_now() -> datetime:
    """The person's own clock. The browser tells us its offset from UTC in a small cookie (set by tasks.js);
    without it we fall back to UTC, which only matters for tasks due around midnight."""
    try:
        offset = int(request.cookies.get("tz_offset", "0"))
    except ValueError:
        offset = 0
    if abs(offset) > 14 * 60:
        offset = 0
    return datetime.now(timezone.utc) - timedelta(minutes=offset)  # JS offset is minutes *behind* UTC


def today() -> date:
    return local_now().date()


def _info(task: Task) -> TaskInfo:
    created = task.created_at.date() if task.created_at else None
    reviewed = task.reviewed_at.date() if task.reviewed_at else None
    return TaskInfo(id=task.id, title=task.title, importance=task.importance, due=task.due_date,
                    minutes=task.minutes, effort=task.effort, created=created, reviewed=reviewed)


def _open_tasks() -> list:
    return (Task.query.filter_by(user_id=current_user.id, completed_at=None)
            .order_by(Task.id).all())


def _own(task_id: int) -> Task:
    task = Task.query.filter_by(id=task_id, user_id=current_user.id).first()
    if task is None:
        abort(404)
    return task


def _card(task: Task, now: date) -> dict:
    d = engine.days_left(_info(task), now)
    return {
        "id": task.id, "title": task.title, "notes": task.notes, "unreadable": task.unreadable,
        "importance": task.importance, "importance_label": IMPORTANCE_LABELS[task.importance],
        "due": task.due_date, "when": engine.when_text(d) if d is not None else None,
        "late": d is not None and d < 0, "minutes": task.minutes,
        "effort_label": EFFORT_LABELS.get(engine.effective_effort(_info(task))),
        "google": google_calendar_link(task.title, task.due_date) if task.due_date and not task.unreadable else None,
        "done": task.is_done, "effort_set": task.effort,
    }


def _back(default_endpoint: str, **values) -> str:
    target = request.form.get("next", "")
    return target if _is_safe_next(target) else url_for(default_endpoint, **values)


def _int(value, allowed=None):
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None
    return number if allowed is None or number in allowed else None


def _parse_form(form, now: date):
    """Returns (values, error). Everything is checked on the server, whatever the browser sent."""
    title = " ".join((form.get("title") or "").split())
    notes = (form.get("notes") or "").strip()
    if not title:
        return None, "Give the task a short name."
    if len(title) > MAX_TITLE:
        return None, f"Keep the name under {MAX_TITLE} characters."
    if len(notes) > MAX_NOTES:
        return None, f"Keep the notes under {MAX_NOTES} characters."
    due = None
    raw_due = (form.get("due") or "").strip()
    if raw_due:
        try:
            due = date.fromisoformat(raw_due)
        except ValueError:
            return None, "That date doesn't look right."
        if not now - timedelta(days=30) <= due <= now + timedelta(days=3650):
            return None, "Pick a date within the next ten years (or the last month)."
    return {
        "title": title, "notes": notes, "due": due,
        "importance": _int(form.get("importance"), (1, 2, 3)) or 2,
        "minutes": _int(form.get("minutes"), MINUTES_CHOICES),
        "effort": _int(form.get("effort"), (1, 2, 3)),
    }, None


def _form_options() -> dict:
    return {
        "importance_options": sorted(IMPORTANCE_LABELS.items()),
        "minutes_options": [(m, "2 h or more" if m == 120 else "1 hour" if m == 60 else f"{m} min") for m in MINUTES_CHOICES],
        "effort_options": sorted(EFFORT_LABELS.items()),
        "max_title": MAX_TITLE, "max_notes": MAX_NOTES,
    }


def _mood_options():
    return [(m, f"{MOOD_LABELS[m][0]} {MOOD_LABELS[m][1]}") for m in MOODS]


# ------------------------------------------------------------- screens ----
@bp.route("", strict_slashes=False)
def home():
    if not current_user.is_authenticated:
        return render_template("tasks/preview.html", active_page="tasks")
    now = today()
    tasks = _open_tasks()
    infos = [_info(t) for t in tasks]
    by_id = {t.id: t for t in tasks}
    since = datetime.now(timezone.utc) - timedelta(hours=24)
    finished = (Task.query.filter(Task.user_id == current_user.id, Task.completed_at >= since).count())
    return render_template(
        "tasks/home.html", active_page="tasks", open_count=len(tasks), finished_recently=finished,
        urgent=[_card(by_id[t.id], now) for t in engine.heads_up(infos, now)],
        mood_options=_mood_options(),
        time_options=[(m, "1 hour" if m == 60 else f"{m} min") for m in FREE_TIME_CHOICES],
        today=now, **_form_options(),
    )


@bp.route("/add", methods=["POST"])
@login_required
def add():
    now = today()
    values, error = _parse_form(request.form, now)
    if error:
        flash(error, "error")
        return redirect(url_for("tasks.home"))
    if Task.query.filter_by(user_id=current_user.id, completed_at=None).count() >= MAX_OPEN:
        flash(f"You have {MAX_OPEN} open tasks, which is plenty. Finish or let go of a few first.", "error")
        return redirect(url_for("tasks.home"))
    # Housekeeping: finished tasks are kept for a while (for "undo"), then removed.
    cutoff = datetime.now(timezone.utc) - timedelta(days=KEEP_DONE_DAYS)
    Task.query.filter(Task.user_id == current_user.id, Task.completed_at < cutoff).delete()
    if Task.query.filter_by(user_id=current_user.id).count() >= MAX_TOTAL:
        flash("You've reached the limit for saved tasks. Clear your finished tasks and try again.", "error")
        return redirect(url_for("tasks.home"))
    task = Task(user_id=current_user.id, importance=values["importance"], due_date=values["due"],
                minutes=values["minutes"], effort=values["effort"])
    task.set_text(values["title"], values["notes"])
    db.session.add(task)
    db.session.commit()
    flash("Added. You don't have to think about it until it's time.", "success")
    return redirect(_back("tasks.home"))


@bp.route("/pick", methods=["POST"])
@login_required
def pick():
    now = today()
    mood = request.form.get("mood") if request.form.get("mood") in MOODS else None
    minutes = _int(request.form.get("minutes"), FREE_TIME_CHOICES)
    skipped = [n for n in (_int(s) for s in request.form.get("skipped", "").split(",")[:MAX_OPEN]) if n is not None]

    tasks = _open_tasks()
    if not tasks:
        flash("Nothing on your list yet. Add the first thing and we'll take it from there.", "info")
        return redirect(url_for("tasks.home"))
    by_id = {t.id: t for t in tasks}
    infos = [_info(t) for t in tasks]
    suggestions = engine.pick_next(infos, now, mood, minutes, skipped, count=3)
    shown = {s.task.id for s in suggestions}
    cards = []
    for s in suggestions:
        card = _card(by_id[s.task.id], now)
        card.update(reasons=s.reasons, message=s.message, pressing=s.pressing)
        cards.append(card)
    urgent = [_card(by_id[t.id], now) for t in engine.heads_up(infos, now, exclude=shown)]
    return render_template(
        "tasks/result.html", active_page="tasks", cards=cards, urgent=urgent,
        mood=mood, minutes=minutes, mood_label=MOOD_LABELS.get(mood),
        skipped=",".join(str(n) for n in skipped), ran_out=bool(skipped) and not cards,
    )


@bp.route("/all")
@login_required
def all_tasks():
    now = today()
    tasks = _open_tasks()
    groups = {q: [] for q in QUADRANTS}
    stale = []
    for t in tasks:
        info = _info(t)
        groups[engine.quadrant(info, now)].append((info, t))
        if engine.is_stale(info, now):
            stale.append(_card(t, now))
    quadrants = []
    for q in QUADRANTS:
        rows = sorted(groups[q], key=lambda p: (p[0].due or date.max, -p[0].importance, p[0].id))
        quadrants.append({"key": q, "name": QUADRANT_LABELS[q][0], "help": QUADRANT_LABELS[q][1],
                          "cards": [_card(t, now) for _, t in rows]})
    return render_template("tasks/all.html", active_page="tasks", quadrants=quadrants, stale=stale,
                           open_count=len(tasks), has_dates=any(t.due_date for t in tasks))


@bp.route("/done")
@login_required
def done():
    now = today()
    rows = (Task.query.filter(Task.user_id == current_user.id, Task.completed_at.isnot(None))
            .order_by(Task.completed_at.desc()).limit(100).all())
    return render_template("tasks/done.html", active_page="tasks", cards=[_card(t, now) for t in rows],
                           keep_days=KEEP_DONE_DAYS)


# ------------------------------------------------------------- actions ----
@bp.route("/<int:task_id>/done", methods=["POST"])
@login_required
def complete(task_id):
    task = _own(task_id)
    if not task.is_done:
        task.completed_at = datetime.now(timezone.utc)
        db.session.commit()
        flash(engine.done_message(_info(task), today()), "success")
    return redirect(_back("tasks.home"))


@bp.route("/<int:task_id>/reopen", methods=["POST"])
@login_required
def reopen(task_id):
    task = _own(task_id)
    task.completed_at = None
    db.session.commit()
    flash("Moved back to your list.", "success")
    return redirect(_back("tasks.done"))


@bp.route("/<int:task_id>/keep", methods=["POST"])
@login_required
def keep(task_id):
    task = _own(task_id)
    task.reviewed_at = datetime.now(timezone.utc)
    db.session.commit()
    flash("Okay, it stays on your list.", "success")
    return redirect(_back("tasks.all_tasks"))


@bp.route("/<int:task_id>/delete", methods=["POST"])
@login_required
def delete(task_id):
    db.session.delete(_own(task_id))
    db.session.commit()
    flash("Removed. One less thing to think about.", "success")
    return redirect(_back("tasks.all_tasks"))


@bp.route("/done/clear", methods=["POST"])
@login_required
def clear_done():
    Task.query.filter(Task.user_id == current_user.id, Task.completed_at.isnot(None)).delete()
    db.session.commit()
    flash("Finished tasks cleared.", "success")
    return redirect(url_for("tasks.done"))


@bp.route("/<int:task_id>/edit", methods=["GET", "POST"])
@login_required
def edit(task_id):
    task = _own(task_id)
    now = today()
    if request.method == "POST":
        values, error = _parse_form(request.form, now)
        if error:
            flash(error, "error")
        else:
            task.set_text(values["title"], values["notes"])
            task.importance, task.due_date = values["importance"], values["due"]
            task.minutes, task.effort = values["minutes"], values["effort"]
            db.session.commit()
            flash("Saved.", "success")
            return redirect(_back("tasks.all_tasks"))
    return render_template("tasks/edit.html", active_page="tasks", task=_card(task, now), model=task,
                           today=now, **_form_options())


# ------------------------------------------------------------ calendar ----
def _ics_response(items, filename):
    return Response(make_ics(items), mimetype="text/calendar", headers={
        "Content-Disposition": f"attachment; filename={filename}", "Cache-Control": "no-store"})


@bp.route("/<int:task_id>/calendar.ics")
@login_required
def calendar_one(task_id):
    task = _own(task_id)
    if task.due_date is None or task.unreadable:
        flash("Add a due date first, then it can go in your calendar.", "info")
        return redirect(url_for("tasks.edit", task_id=task.id))
    return _ics_response([(task.id, task.title, task.due_date)], "decision-ease-task.ics")


@bp.route("/calendar.ics")
@login_required
def calendar_all():
    items = [(t.id, t.title, t.due_date) for t in _open_tasks() if t.due_date and not t.unreadable]
    if not items:
        flash("None of your open tasks have a due date yet.", "info")
        return redirect(url_for("tasks.all_tasks"))
    return _ics_response(items, "decision-ease-tasks.ics")
