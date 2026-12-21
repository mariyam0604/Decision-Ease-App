"""Calendar export: an .ics file any calendar app understands, and an "Add to Google Calendar" link.
Tasks become all-day events on their due date, with a reminder at 9:00 the day before and at 9:00 on the day."""
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlencode

PRODID = "-//Decision Ease//Tasks//EN"


def _escape(text: str) -> str:
    text = text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
    return text.replace("\r\n", "\\n").replace("\n", "\\n").replace("\r", "\\n")


def _fold(line: str) -> str:
    """Lines may not be longer than 75 bytes. Longer ones continue on the next line after one space."""
    raw = line.encode("utf-8")
    if len(raw) <= 75:
        return line
    parts, current, size = [], "", 0
    for ch in line:
        n = len(ch.encode("utf-8"))
        limit = 75 if not parts else 74  # continuation lines start with a space
        if size + n > limit:
            parts.append(current)
            current, size = "", 0
        current += ch
        size += n
    parts.append(current)
    return "\r\n ".join(parts)


def _event(task_id: int, title: str, due: date, stamp: datetime) -> list:
    return [
        "BEGIN:VEVENT",
        f"UID:task-{task_id}@decision-ease",
        f"DTSTAMP:{stamp.strftime('%Y%m%dT%H%M%SZ')}",
        f"DTSTART;VALUE=DATE:{due.strftime('%Y%m%d')}",
        f"DTEND;VALUE=DATE:{(due + timedelta(days=1)).strftime('%Y%m%d')}",
        f"SUMMARY:{_escape(title)}",
        "DESCRIPTION:Added from Decision Ease.",
        "TRANSP:TRANSPARENT",
        "BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{_escape('Due tomorrow: ' + title)}", "TRIGGER:-PT15H", "END:VALARM",
        "BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{_escape('Due today: ' + title)}", "TRIGGER:PT9H", "END:VALARM",
        "END:VEVENT",
    ]


def make_ics(items, now: datetime | None = None) -> bytes:
    """items: (task_id, title, due_date) triples. Returns the file's bytes."""
    stamp = now or datetime.now(timezone.utc)
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", f"PRODID:{PRODID}", "CALSCALE:GREGORIAN", "METHOD:PUBLISH"]
    for task_id, title, due in items:
        lines += _event(task_id, title, due, stamp)
    lines.append("END:VCALENDAR")
    return ("\r\n".join(_fold(line) for line in lines) + "\r\n").encode("utf-8")


def google_calendar_link(title: str, due: date) -> str:
    query = urlencode({
        "action": "TEMPLATE",
        "text": title,
        "dates": f"{due.strftime('%Y%m%d')}/{(due + timedelta(days=1)).strftime('%Y%m%d')}",
        "details": "Added from Decision Ease.",
    })
    return "https://calendar.google.com/calendar/render?" + query
