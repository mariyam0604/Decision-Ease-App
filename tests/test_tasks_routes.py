import json
from datetime import date, datetime, timedelta, timezone

import pytest

from app.extensions import db
from app.models import User
from app.tasks.models import Task

from .conftest import GOOD_PASSWORD, login, register


@pytest.fixture()
def me(client):
    register(client)
    return client


def today():
    return datetime.now(timezone.utc).date()


def add(client, title="Send the form", importance=2, due_in=None, **extra):
    data = {"title": title, "importance": str(importance), **extra}
    if due_in is not None:
        data["due"] = (today() + timedelta(days=due_in)).isoformat()
    return client.post("/tasks/add", data=data, follow_redirects=True)


def rows():
    return Task.query.order_by(Task.id).all()


# --------------------------------------------------------------- access ----
def test_everything_needs_login(client):
    assert client.get("/tasks").status_code == 200  # guests see a preview page
    for path in ("/tasks/all", "/tasks/done", "/tasks/calendar.ics", "/tasks/1/edit", "/tasks/1/calendar.ics"):
        r = client.get(path)
        assert r.status_code == 302 and "/login" in r.headers["Location"], path
    for path in ("/tasks/add", "/tasks/pick", "/tasks/1/done", "/tasks/1/delete", "/tasks/1/reopen", "/tasks/done/clear"):
        r = client.post(path)
        assert r.status_code == 302 and "/login" in r.headers["Location"], path


def test_home_page_for_a_new_person_invites_the_first_task(me):
    page = me.get("/tasks").get_data(as_text=True)
    assert "Add your first task" in page and "Just pick for me" not in page


# ------------------------------------------------------------- adding ----
def test_adding_a_task_encrypts_the_words(app, me):
    r = add(me, "Call the clinic about my results", 3, 1, notes="ask about the blood test")
    assert b"Added" in r.data
    task = rows()[0]
    assert task.title == "Call the clinic about my results" and task.notes == "ask about the blood test"
    assert "clinic" not in task.text_enc and "blood" not in task.text_enc
    raw = db.session.execute(db.text("select text_enc from tasks")).scalar()
    assert "clinic" not in raw


@pytest.mark.parametrize("data", [
    {"title": ""}, {"title": "   "}, {"title": "x" * 121}, {"title": "ok", "notes": "n" * 501},
    {"title": "ok", "due": "not-a-date"}, {"title": "ok", "due": "1999-01-01"}, {"title": "ok", "due": "2999-01-01"},
])
def test_bad_input_is_rejected_without_saving(me, data):
    me.post("/tasks/add", data=data, follow_redirects=True)
    assert rows() == []


def test_odd_importance_or_minutes_fall_back_to_safe_values(me):
    me.post("/tasks/add", data={"title": "ok", "importance": "99", "minutes": "7", "effort": "x"})
    t = rows()[0]
    assert (t.importance, t.minutes, t.effort) == (2, None, None)


def test_titles_are_escaped_on_the_page(me):
    add(me, "<script>alert(1)</script>")
    page = me.get("/tasks/all").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in page and "&lt;script&gt;" in page


def test_open_task_limit(app, me):
    from app.tasks import routes
    user = User.query.first()
    for i in range(routes.MAX_OPEN):
        t = Task(user_id=user.id, importance=1)
        t.set_text(f"t{i}")
        db.session.add(t)
    db.session.commit()
    r = add(me, "one too many")
    assert b"plenty" in r.data and Task.query.count() == routes.MAX_OPEN


def test_old_finished_tasks_are_removed_when_adding(me):
    add(me, "old one")
    old = rows()[0]
    old.completed_at = datetime.now(timezone.utc) - timedelta(days=120)
    db.session.commit()
    add(me, "new one")
    assert [t.title for t in rows()] == ["new one"]


# ----------------------------------------------------------------- pick ----
def test_pick_shows_the_pressing_task_even_when_tired(me):
    add(me, "Easy tidy up", 1, None, effort="1", minutes="5")
    add(me, "Hand in the report", 3, 1, effort="3", minutes="120")
    page = me.post("/tasks/pick", data={"mood": "tired", "minutes": "15"}).get_data(as_text=True)
    main = page.split('task-card-main')[1]
    assert "Hand in the report" in main.split("If not that one")[0]
    assert "Do this one first" in page and "feeling tired" in page and "Due tomorrow, and it&#39;s really important." in page


def test_pick_follows_mood_when_nothing_is_pressing(me):
    add(me, "Big project", 2, 20, effort="3")
    add(me, "Small errand", 2, 20, effort="1")
    tired = me.post("/tasks/pick", data={"mood": "tired"}).get_data(as_text=True)
    assert tired.split("task-card-main")[1].split("<h1>")[1].startswith("Small errand")
    energetic = me.post("/tasks/pick", data={"mood": "energetic"}).get_data(as_text=True)
    assert energetic.split("task-card-main")[1].split("<h1>")[1].startswith("Big project")


def test_not_this_one_moves_on_but_the_deadline_stays_in_view(me):
    add(me, "Pay the fine", 3, 0)
    add(me, "Water the plants", 1, None)
    first = me.post("/tasks/pick", data={}).get_data(as_text=True)
    assert "Pay the fine" in first.split("task-card-main")[1][:600]
    fine_id = next(t.id for t in rows() if t.title == "Pay the fine")
    again = me.post("/tasks/pick", data={"skipped": str(fine_id)}).get_data(as_text=True)
    assert "Water the plants" in again.split("task-card-main")[1][:600]
    assert "Don't forget" in again and "Pay the fine" in again.split("Don't forget")[1]


def test_when_everything_is_skipped_we_say_so(me):
    add(me, "Only task", 1, None)
    r = me.post("/tasks/pick", data={"skipped": str(rows()[0].id)}).get_data(as_text=True)
    assert "That's everything for now" in r


def test_pick_with_no_tasks_goes_home(me):
    r = me.post("/tasks/pick", data={})
    assert r.status_code == 302 and r.headers["Location"].endswith("/tasks")


def test_pick_ignores_junk_form_values(me):
    add(me, "A task", 2, 1)
    r = me.post("/tasks/pick", data={"mood": "<x>", "minutes": "abc", "skipped": "1,,x,99999999999999999999"})
    assert r.status_code == 200


# --------------------------------------------------------------- actions ----
def test_done_undo_delete_and_clear(me):
    add(me, "Task A", 2, 1)
    add(me, "Task B")
    a, b = rows()
    r = me.post(f"/tasks/{a.id}/done", follow_redirects=True)
    assert db.session.get(Task, a.id).is_done and b"Done" in r.data or b"done" in r.data
    assert "Task A" in me.get("/tasks/done").get_data(as_text=True)
    assert "Task A" not in me.get("/tasks/all").get_data(as_text=True)
    me.post(f"/tasks/{a.id}/reopen")
    assert not db.session.get(Task, a.id).is_done
    me.post(f"/tasks/{b.id}/delete")
    assert db.session.get(Task, b.id) is None
    me.post(f"/tasks/{a.id}/done")
    me.post("/tasks/done/clear")
    assert rows() == []


def test_edit_changes_everything_and_validates(me):
    add(me, "Old name", 1)
    t = rows()[0]
    assert "Old name" in me.get(f"/tasks/{t.id}/edit").get_data(as_text=True)
    me.post(f"/tasks/{t.id}/edit", data={"title": "New name", "importance": "3", "notes": "n", "minutes": "30", "effort": "2",
                                          "due": (today() + timedelta(days=5)).isoformat()})
    t = rows()[0]
    assert (t.title, t.importance, t.notes, t.minutes, t.effort) == ("New name", 3, "n", 30, 2)
    assert t.due_date == today() + timedelta(days=5)
    me.post(f"/tasks/{t.id}/edit", data={"title": ""})
    assert rows()[0].title == "New name"


def test_keep_resets_the_stale_clock(me):
    add(me, "Maybe", 1)
    t = rows()[0]
    t.created_at = datetime.now(timezone.utc) - timedelta(days=45)
    db.session.commit()
    assert "Still want these?" in me.get("/tasks/all").get_data(as_text=True)
    me.post(f"/tasks/{t.id}/keep")
    assert "Still want these?" not in me.get("/tasks/all").get_data(as_text=True)


def test_all_page_sorts_into_four_boxes(me):
    add(me, "Do-now thing", 3, 0)
    add(me, "Plan-it thing", 2, 20)
    add(me, "Quick thing", 1, 1)
    add(me, "Later thing", 1)
    page = me.get("/tasks/all").get_data(as_text=True)
    sections = {k: page.split(f'quad-{k}"')[1].split("</section>")[0] for k in ("do_now", "plan", "quick", "later")}
    assert "Do-now thing" in sections["do_now"] and "Plan-it thing" in sections["plan"]
    assert "Quick thing" in sections["quick"] and "Later thing" in sections["later"]


# ---------------------------------------------------------- time zone ----
def test_the_persons_own_midnight_decides_what_is_due_today(me):
    # A person far ahead of UTC: their "today" is a day later than the server's.
    add(me, "Due on the server's today", 3, 0)
    me.set_cookie("tz_offset", "-840")  # UTC+14
    ahead = me.get("/tasks/all")
    local = datetime.now(timezone.utc) + timedelta(hours=14)
    expected = "1 day late" if local.date() > today() else "Due today"
    assert expected in ahead.get_data(as_text=True)


def test_a_bad_time_zone_cookie_is_ignored(me):
    add(me, "x", 2, 0)
    for value in ("abc", "99999", "-99999", ""):
        me.set_cookie("tz_offset", value)
        r = me.get("/tasks/all")
        assert r.status_code == 200 and "Due today" in r.get_data(as_text=True)


# -------------------------------------------------------------- calendar ----
def test_calendar_download_for_one_task_and_for_all(me):
    add(me, "Dentist, 3pm", 2, 4)
    add(me, "No date")
    one = rows()[0]
    r = me.get(f"/tasks/{one.id}/calendar.ics")
    assert r.status_code == 200 and r.mimetype == "text/calendar"
    assert "attachment" in r.headers["Content-Disposition"] and r.headers["Cache-Control"] == "no-store"
    body = r.get_data(as_text=True)
    assert "SUMMARY:Dentist\\, 3pm" in body and body.count("BEGIN:VEVENT") == 1
    everything = me.get("/tasks/calendar.ics").get_data(as_text=True)
    assert everything.count("BEGIN:VEVENT") == 1 and "No date" not in everything
    nodate = rows()[1]
    r = me.get(f"/tasks/{nodate.id}/calendar.ics")
    assert r.status_code == 302 and f"/tasks/{nodate.id}/edit" in r.headers["Location"]


def test_calendar_all_without_dates_explains(me):
    add(me, "No date")
    r = me.get("/tasks/calendar.ics", follow_redirects=True)
    assert b"due date" in r.data


def test_google_calendar_link_is_on_the_page(me):
    add(me, "Renew passport", 2, 10)
    assert "https://calendar.google.com/calendar/render?action=TEMPLATE" in me.get("/tasks/all").get_data(as_text=True)


# -------------------------------------------------------------- privacy ----
def test_people_cannot_touch_each_others_tasks():
    # Two separate browsers against one app. Built without the shared test app context, because that
    # context would keep the first person logged in for every request.
    from app import create_app
    from app.config import TestingConfig

    app = create_app(TestingConfig)
    with app.app_context():
        db.create_all()
    mine, other = app.test_client(), app.test_client()
    register(mine)
    register(other, email="omar@example.com", name="Omar")
    mine.post("/tasks/add", data={"title": "Private thing", "importance": "2",
                                  "due": (today() + timedelta(days=3)).isoformat()})
    with app.app_context():
        task = Task.query.one()
        task_id = task.id
    for method, path in (("get", f"/tasks/{task_id}/edit"), ("post", f"/tasks/{task_id}/edit"),
                         ("post", f"/tasks/{task_id}/done"), ("post", f"/tasks/{task_id}/delete"),
                         ("post", f"/tasks/{task_id}/keep"), ("post", f"/tasks/{task_id}/reopen"),
                         ("get", f"/tasks/{task_id}/calendar.ics")):
        r = getattr(other, method)(path, data={"title": "hacked"}) if method == "post" else other.get(path)
        assert r.status_code == 404, path
    assert "Private thing" not in other.get("/tasks/all").get_data(as_text=True)
    assert "Private thing" not in other.get("/tasks/calendar.ics", follow_redirects=True).get_data(as_text=True)
    assert "Private thing" in mine.get("/tasks/all").get_data(as_text=True)
    with app.app_context():
        task = db.session.get(Task, task_id)
        assert task.title == "Private thing" and not task.is_done
        db.drop_all()


def test_unsafe_next_links_are_ignored(me):
    add(me, "x")
    t = rows()[0]
    r = me.post(f"/tasks/{t.id}/done", data={"next": "https://evil.example.com/"})
    assert r.status_code == 302 and "evil.example.com" not in r.headers["Location"]


def test_unreadable_tasks_do_not_crash_anything(app, me):
    add(me, "Secret", 2, 2)
    t = rows()[0]
    t.text_enc = "garbage"
    db.session.commit()
    for path in ("/tasks", "/tasks/all", "/tasks/done", f"/tasks/{t.id}/edit", "/tasks/calendar.ics"):
        assert me.get(path, follow_redirects=True).status_code == 200, path
    assert me.post("/tasks/pick", data={}).status_code == 200
    assert "could not be read" in me.get("/tasks/all").get_data(as_text=True)


def test_export_includes_tasks_and_deleting_the_account_removes_them(app, me):
    add(me, "Book flights", 3, 6, notes="check the dates")
    data = json.loads(me.get("/account/export").get_data(as_text=True))
    assert data["tasks"][0]["title"] == "Book flights" and data["tasks"][0]["notes"] == "check the dates"
    assert data["tasks"][0]["importance"] == 3
    me.post("/account/delete", data={"password": GOOD_PASSWORD})
    assert Task.query.count() == 0


def test_task_pages_are_not_cached(me):
    add(me, "x")
    for path in ("/tasks", "/tasks/all"):
        assert "no-store" in me.get(path).headers["Cache-Control"]


def test_nav_and_homepage_link_to_the_real_tasks_page(client):
    page = client.get("/").get_data(as_text=True)
    assert 'href="/tasks"' in page and "coming soon" not in page.lower().split("tasks-card")[1].split("</a>")[0]
