"""The thinking behind Tasks. Pure functions: no database, no web, so every rule can be tested.

The Eisenhower matrix is worked out for the person:
  important = marked "important" or "really important"
  urgent    = due within two days (or already late)
so they only ever have to say how much a task matters. The four boxes are:
  do_now (important + urgent) · plan (important) · quick (urgent) · later (neither).

"Do this next" blends four things: how important it is, how close the deadline is, how the person feels
(a light task on a tired day), and how much time they have. One rule sits above all of it: a task that
is really important, or due very soon, is never hidden by a low mood. The person is told so kindly.
"""
import random
from dataclasses import dataclass, field
from datetime import date

MOODS = ("tired", "stressed", "happy", "celebrating", "low", "lazy", "energetic")
IMPORTANCE_LABELS = {1: "Nice to do", 2: "Important", 3: "Really important"}
EFFORT_LABELS = {1: "Light", 2: "Medium", 3: "Heavy"}
QUADRANTS = ("do_now", "plan", "quick", "later")
QUADRANT_LABELS = {
    "do_now": ("Do now", "Important and close to its date."),
    "plan": ("Plan it", "Important, with time to do it well."),
    "quick": ("Quick or hand off", "Soon, but not a big deal. Get it out of the way or ask for help."),
    "later": ("Maybe later", "No rush and not a big deal. Fine to leave, or let go of."),
}

URGENT_DAYS = 2          # due within this many days counts as urgent
STALE_DAYS = 30          # a "nice to do" with no date, waiting this long, may be worth letting go

# How much effort suits each mood: 1 light, 2 medium, 3 heavy.
MOOD_EFFORT = {"tired": 1, "low": 1, "lazy": 1, "stressed": 1, "happy": 2, "celebrating": 2, "energetic": 3}


@dataclass(frozen=True)
class TaskInfo:
    id: int
    title: str
    importance: int = 2
    due: date | None = None
    minutes: int | None = None
    effort: int | None = None
    created: date | None = None
    reviewed: date | None = None


@dataclass
class Suggestion:
    task: TaskInfo
    score: float
    pressing: bool                      # mood must not hide this one
    matters: bool                       # worth a word of encouragement
    reasons: list = field(default_factory=list)
    message: dict | None = None         # {"fact": ..., "cheer": ..., "step": ...}


# ------------------------------------------------------------ the matrix ----
def days_left(task: TaskInfo, today: date) -> int | None:
    return None if task.due is None else (task.due - today).days


def is_important(task: TaskInfo) -> bool:
    return task.importance >= 2


def is_urgent(task: TaskInfo, today: date) -> bool:
    d = days_left(task, today)
    return d is not None and d <= URGENT_DAYS


def quadrant(task: TaskInfo, today: date) -> str:
    important, urgent = is_important(task), is_urgent(task, today)
    if important and urgent:
        return "do_now"
    if important:
        return "plan"
    if urgent:
        return "quick"
    return "later"


def effective_effort(task: TaskInfo) -> int:
    if task.effort in (1, 2, 3):
        return task.effort
    if task.minutes is not None:
        return 1 if task.minutes <= 15 else 2 if task.minutes <= 45 else 3
    return 2


def is_pressing(task: TaskInfo, today: date) -> bool:
    """True when mood must not decide: a deadline is close and the task matters, or it is really
    important and due within three days."""
    d = days_left(task, today)
    if d is None:
        return False
    return (task.importance >= 2 and d <= 1) or (task.importance == 3 and d <= 3)


def matters(task: TaskInfo, today: date) -> bool:
    """Worth a word of encouragement if it is picked: really important, or due very soon."""
    d = days_left(task, today)
    return task.importance == 3 or (d is not None and d <= URGENT_DAYS)


def is_stale(task: TaskInfo, today: date) -> bool:
    """A low-importance task with no date that has sat for a month: worth asking 'still want this?'."""
    if task.importance != 1 or task.due is not None:
        return False
    since = max(d for d in (task.created, task.reviewed) if d is not None) if (task.created or task.reviewed) else None
    return since is not None and (today - since).days >= STALE_DAYS


# ---------------------------------------------------------------- scoring ----
_IMPORTANCE_POINTS = {1: 5, 2: 25, 3: 45}


def _deadline_points(d: int | None) -> int:
    if d is None:
        return 0
    if d < 0:
        return 60
    for limit, points in ((0, 55), (1, 45), (2, 35), (3, 28), (5, 18), (7, 10)):
        if d <= limit:
            return points
    return 3


def _mood_points(task: TaskInfo, mood: str | None) -> int:
    if mood not in MOOD_EFFORT:
        return 0
    gap = abs(effective_effort(task) - MOOD_EFFORT[mood])
    return {0: 20, 1: 8}.get(gap, -12)


def _time_points(task: TaskInfo, minutes: int | None) -> int:
    if not minutes or task.minutes is None:
        return 0
    return 10 if task.minutes <= minutes else -30


def score(task: TaskInfo, today: date, mood: str | None = None, minutes: int | None = None) -> float:
    pts = _IMPORTANCE_POINTS.get(task.importance, 25) + _deadline_points(days_left(task, today))
    pts += _mood_points(task, mood) + _time_points(task, minutes)
    if task.created is not None:  # tasks that have waited a long time slowly rise, so nothing rots
        pts += min((today - task.created).days / 7, 6)
    if is_pressing(task, today):
        pts += 1000
    return pts


def _reasons(task: TaskInfo, today: date, mood, minutes) -> list:
    """Why this one fits right now. Importance and due date are already shown as tags, so only the
    personal fit (mood, time) is listed here."""
    out = []
    if mood in MOOD_EFFORT and abs(effective_effort(task) - MOOD_EFFORT[mood]) == 0:
        out.append({1: "A light one for how you feel", 2: "A good size for how you feel",
                    3: "A good use of your energy"}[effective_effort(task)])
    if minutes and task.minutes is not None and task.minutes <= minutes:
        out.append(f"Fits your {minutes} minutes")
    return out


def when_text(d: int) -> str:
    if d < -1:
        return f"{-d} days late"
    return {-1: "1 day late", 0: "due today", 1: "due tomorrow"}.get(d, f"due in {d} days")


# --------------------------------------------------------------- the pick ----
def rank(tasks, today: date, mood=None, minutes=None, skipped=()) -> list:
    """Open tasks, best next step first. `skipped` ids are left out (the person said 'not this one')."""
    skipped = set(skipped)
    out = []
    for t in tasks:
        if t.id in skipped:
            continue
        pressing = is_pressing(t, today)
        out.append(Suggestion(task=t, score=score(t, today, mood, minutes), pressing=pressing,
                              matters=matters(t, today), reasons=_reasons(t, today, mood, minutes)))
    out.sort(key=lambda s: (-s.score, s.task.due or date.max, s.task.id))
    return out


def pick_next(tasks, today: date, mood=None, minutes=None, skipped=(), count: int = 3) -> list:
    """The best `count` tasks to do next, each with its encouragement if it matters."""
    ranked = rank(tasks, today, mood, minutes, skipped)[:count]
    for s in ranked:
        if s.matters:
            s.message = encouragement(s.task, today, mood, s.pressing, minutes)
    return ranked


def heads_up(tasks, today: date, exclude=(), limit: int = 3) -> list:
    """Pressing tasks to always keep in view, even after 'not this one'. Soonest first."""
    exclude = set(exclude)
    rows = [t for t in tasks if t.id not in exclude and is_pressing(t, today)]
    rows.sort(key=lambda t: (days_left(t, today), -t.importance, t.id))
    return rows[:limit]


# ------------------------------------------------------------ the words ----
_CHEER = {
    "tired": [
        "You're tired, and starting anyway is the hard part. It doesn't have to be perfect, it just has to begin.",
        "Tired is real. A little effort now saves you a stressful tomorrow.",
        "Low energy doesn't mean you can't start. Go slow and steady.",
    ],
    "stressed": [
        "It feels heavy because it matters to you. One tiny step makes it lighter.",
        "Take a breath. You only have to do the next small piece, not the whole thing.",
        "You've handled hard things before. One small step, then see how you feel.",
    ],
    "low": [
        "Be gentle with yourself today. A small start is still a win.",
        "On a low day, even starting counts. If it truly can't be done today, it's okay to ask for more time.",
        "You don't have to feel ready. A few minutes is enough for now.",
    ],
    "lazy": [
        "Future you will be grateful. Give it five minutes, and you're allowed to stop after that if you really want.",
        "The couch will still be there in ten minutes. Start with a tiny bit first.",
        "You don't have to want to. You only have to begin.",
    ],
    "happy": [
        "You're in a good mood, which is a great time to get this done.",
        "Good mood, good momentum. Spend a little of it here.",
    ],
    "celebrating": [
        "Finish this one and the celebrating gets even sweeter.",
        "Ride the high: a quick win now, then enjoy the rest of your day.",
    ],
    "energetic": [
        "You've got energy, so let's put it to work on this one.",
        "Perfect timing. Tackle it while you feel strong.",
    ],
    None: [
        "You can do this. Starting is the hardest part.",
        "Taking care of this now will feel good later.",
    ],
}
_STEP = {
    "gentle": "If the whole thing feels too big, do just the first 10 minutes and see how it goes.",
    "go": "Set a timer for 25 minutes and see how far you get.",
}


def _fact(task: TaskInfo, today: date) -> str:
    d = days_left(task, today)
    big = task.importance == 3
    if d is not None and d < 0:
        late = "It's late now, but it's not too late to deal with it"
        return f"{late}, and it matters." if task.importance >= 2 else f"{late}."
    if d == 0:
        return "This is due today" + (" and it's really important." if big else " and it matters." if task.importance == 2 else ".")
    if d == 1:
        return "This is due tomorrow" + (" and it's really important." if big else " and it matters." if task.importance == 2 else ".")
    if d is not None and d <= URGENT_DAYS:
        return f"This is due in {d} days" + (" and it's really important." if big else ".")
    if d is not None and big:
        return f"This is really important, and it's due in {d} days."
    return "This is really important to you."


def encouragement(task: TaskInfo, today: date, mood=None, pressing: bool = False, minutes=None) -> dict:
    """What to say about a task that matters: the plain fact, a kind push, and a small first step.
    Chosen with a seed from the task and the day, so it doesn't change on every refresh."""
    rng = random.Random(f"{task.id}-{today.isoformat()}-{mood}")
    key = mood if mood in _CHEER else None
    gentle = mood in ("tired", "stressed", "low", "lazy")
    return {
        "fact": _fact(task, today),
        "cheer": rng.choice(_CHEER[key]),
        "step": _STEP["gentle" if gentle else "go"],
        "pressing": pressing,
    }


_DONE = [
    "Done. Nice work.",
    "One less thing to carry.",
    "That's finished. Well done.",
    "Ticked off. You did that.",
]
_DONE_MATTERED = [
    "That one really mattered, and it's done. Well done.",
    "You did the hard one. Take a breath, you've earned it.",
]


def done_message(task: TaskInfo, today: date) -> str:
    rng = random.Random(f"done-{task.id}-{today.isoformat()}")
    return rng.choice(_DONE_MATTERED if matters(task, today) else _DONE)
