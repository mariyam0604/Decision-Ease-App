import re
from datetime import date, datetime, timedelta, timezone

import pytest

from app.tasks import engine
from app.tasks.engine import TaskInfo, pick_next
from app.tasks.ical import _fold, google_calendar_link, make_ics

TODAY = date(2026, 12, 21)


def t(id, importance=2, due_in=None, minutes=None, effort=None, age=0, title=None, reviewed_age=None):
    return TaskInfo(id=id, title=title or f"task {id}", importance=importance,
                    due=None if due_in is None else TODAY + timedelta(days=due_in),
                    minutes=minutes, effort=effort, created=TODAY - timedelta(days=age),
                    reviewed=None if reviewed_age is None else TODAY - timedelta(days=reviewed_age))


# ---------------------------------------------------------------- matrix ----
@pytest.mark.parametrize("importance, due_in, expected", [
    (3, 0, "do_now"), (2, 2, "do_now"), (2, -3, "do_now"),
    (2, 3, "plan"), (3, None, "plan"), (2, 30, "plan"),
    (1, 1, "quick"), (1, -1, "quick"), (1, 2, "quick"),
    (1, 3, "later"), (1, None, "later"),
])
def test_quadrants_are_worked_out_from_importance_and_due_date(importance, due_in, expected):
    assert engine.quadrant(t(1, importance, due_in), TODAY) == expected


def test_effort_is_guessed_from_minutes_when_not_given():
    assert engine.effective_effort(t(1, minutes=10)) == 1
    assert engine.effective_effort(t(1, minutes=30)) == 2
    assert engine.effective_effort(t(1, minutes=120)) == 3
    assert engine.effective_effort(t(1)) == 2
    assert engine.effective_effort(t(1, minutes=10, effort=3)) == 3


def test_stale_means_low_importance_no_date_and_waiting_a_month():
    assert engine.is_stale(t(1, 1, None, age=31), TODAY)
    assert not engine.is_stale(t(1, 1, None, age=10), TODAY)
    assert not engine.is_stale(t(1, 2, None, age=90), TODAY)
    assert not engine.is_stale(t(1, 1, 5, age=90), TODAY)
    assert not engine.is_stale(t(1, 1, None, age=90, reviewed_age=2), TODAY)  # "keep it" resets the clock


# ------------------------------------------------------------- the pick ----
def first(tasks, mood=None, minutes=None, skipped=()):
    return pick_next(tasks, TODAY, mood, minutes, skipped)[0]


def test_a_tired_person_gets_a_light_task_when_nothing_is_pressing():
    heavy = t(1, 2, 10, effort=3)
    light = t(2, 2, 10, effort=1)
    assert first([heavy, light], mood="tired").task.id == 2
    assert first([heavy, light], mood="energetic").task.id == 1


def test_an_energetic_person_gets_the_heavy_one():
    assert first([t(1, 1, None, effort=1), t(2, 1, None, effort=3)], mood="energetic").task.id == 2


def test_time_available_matters():
    long_one = t(1, 2, 10, minutes=120)
    short_one = t(2, 2, 10, minutes=15)
    assert first([long_one, short_one], minutes=30).task.id == 2


@pytest.mark.parametrize("mood", [*engine.MOODS, None])
def test_a_pressing_task_beats_any_mood(mood):
    pressing = t(1, 3, 1, effort=3, minutes=120)          # really important, due tomorrow, heavy
    easy = t(2, 1, None, effort=1, minutes=5)             # tiny and unimportant
    assert first([easy, pressing], mood=mood, minutes=15).task.id == 1


def test_the_pressing_rules():
    assert engine.is_pressing(t(1, 2, 1), TODAY)        # important, due tomorrow
    assert engine.is_pressing(t(1, 2, -4), TODAY)       # important and late
    assert engine.is_pressing(t(1, 3, 3), TODAY)        # really important, three days
    assert not engine.is_pressing(t(1, 2, 2), TODAY)    # important but two days away: soft, mood still counts
    assert not engine.is_pressing(t(1, 1, 0), TODAY)    # due today but nobody said it matters
    assert not engine.is_pressing(t(1, 3, None), TODAY) # important but no date


def test_pressing_tasks_come_with_a_kind_message_and_a_small_first_step():
    s = first([t(1, 3, 0)], mood="tired")
    assert s.pressing and s.message
    assert "due today" in s.message["fact"].lower() and "really important" in s.message["fact"]
    assert s.message["cheer"] and "10 minutes" in s.message["step"]
    energetic = first([t(1, 3, 0)], mood="energetic")
    assert "25 minutes" in energetic.message["step"]


def test_a_really_important_task_without_a_date_still_gets_a_word():
    s = first([t(1, 3, None)], mood="lazy")
    assert s.message and not s.pressing


def test_an_ordinary_task_gets_no_lecture():
    assert first([t(1, 1, 20)], mood="tired").message is None


def test_not_this_one_skips_it_but_pressing_tasks_stay_visible():
    pressing = t(1, 3, 0)
    other = t(2, 1, None)
    picks = pick_next([pressing, other], TODAY, skipped=[1])
    assert [s.task.id for s in picks] == [2]
    assert [x.id for x in engine.heads_up([pressing, other], TODAY, exclude={2})] == [1]


def test_heads_up_is_soonest_first_and_limited():
    tasks = [t(i, 3, d) for i, d in ((1, 1), (2, -2), (3, 0), (4, 1), (5, 3))]
    assert [x.id for x in engine.heads_up(tasks, TODAY)] == [2, 3, 1]


def test_old_tasks_slowly_rise():
    old = t(1, 2, None, age=50)
    new = t(2, 2, None, age=0)
    assert first([new, old]).task.id == 1


def test_the_message_is_short_and_does_not_repeat_itself():
    for mood in (*engine.MOODS, None):
        for tid in range(20):
            msg = engine.encouragement(t(tid, 2, 1), TODAY, mood, True)
            assert msg["fact"].count(".") == 1 and len(msg["fact"]) < 60
            assert "anyway" not in " ".join([msg["fact"], msg["cheer"], msg["step"]])
            assert not any(w in msg["cheer"].lower() for w in ("you're tired", "you are tired"))


def test_messages_are_stable_during_a_day_and_never_shame():
    a = engine.encouragement(t(1, 3, 0), TODAY, "lazy", True)
    b = engine.encouragement(t(1, 3, 0), TODAY, "lazy", True)
    assert a == b
    banned = re.compile(r"\b(lazy bum|pathetic|failure|stupid|useless|worthless|should be ashamed|no excuse)\b", re.I)
    for mood in (*engine.MOODS, None):
        for tid in range(30):
            for pressing in (True, False):
                msg = engine.encouragement(t(tid, 3, 0), TODAY, mood, pressing)
                assert not banned.search(" ".join(msg.values() if False else [msg["fact"], msg["cheer"], msg["step"]]))


def test_done_message_is_different_for_tasks_that_mattered():
    assert engine.done_message(t(1, 3, 0), TODAY) in engine._DONE_MATTERED
    assert engine.done_message(t(1, 1, None), TODAY) in engine._DONE


def test_late_tasks_are_described_kindly_and_clearly():
    assert engine.when_text(-1) == "1 day late" and engine.when_text(-5) == "5 days late"
    assert engine.when_text(0) == "due today" and engine.when_text(1) == "due tomorrow"
    assert "late" in engine._fact(t(1, 3, -2), TODAY)


# ------------------------------------------------------------- calendar ----
def unfold(data: bytes) -> list:
    return data.decode().replace("\r\n ", "").split("\r\n")


def test_ics_has_the_required_shape():
    data = make_ics([(7, "Send the form", date(2026, 12, 24))], now=datetime(2026, 12, 21, 9, 0, tzinfo=timezone.utc))
    lines = unfold(data)
    assert lines[0] == "BEGIN:VCALENDAR" and lines[-2] == "END:VCALENDAR" and lines[-1] == ""
    assert "VERSION:2.0" in lines and "UID:task-7@decision-ease" in lines
    assert "DTSTART;VALUE=DATE:20261224" in lines and "DTEND;VALUE=DATE:20261225" in lines
    assert "DTSTAMP:20261221T090000Z" in lines and "SUMMARY:Send the form" in lines
    assert lines.count("BEGIN:VALARM") == 2 and "TRIGGER:-PT15H" in lines and "TRIGGER:PT9H" in lines
    assert b"\n" not in data.replace(b"\r\n", b"")  # only CRLF line breaks


def test_ics_escapes_special_characters_and_cannot_be_broken_out_of():
    nasty = "Buy milk, eggs; bread\\n\r\nEND:VEVENT\r\nBEGIN:VEVENT"
    lines = unfold(make_ics([(1, nasty, date(2026, 12, 24))]))
    assert lines.count("BEGIN:VEVENT") == 1 and lines.count("END:VEVENT") == 1
    summary = next(l for l in lines if l.startswith("SUMMARY:"))
    assert "\\," in summary and "\\;" in summary and "\\n" in summary


def test_ics_long_lines_are_folded_to_75_bytes_without_splitting_characters():
    title = "é" * 120 + " " + "x" * 200
    data = make_ics([(1, title, date(2026, 12, 24))])
    for raw in data.split(b"\r\n"):
        assert len(raw) <= 75
    assert next(l for l in unfold(data) if l.startswith("SUMMARY:")) == "SUMMARY:" + title
    assert _fold("short") == "short"


def test_google_link_carries_the_title_and_date():
    link = google_calendar_link("Pay rent & bills", date(2026, 12, 31))
    assert link.startswith("https://calendar.google.com/calendar/render?")
    assert "text=Pay+rent+%26+bills" in link and "dates=20261231%2F20270101" in link
