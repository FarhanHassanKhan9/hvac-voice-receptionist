"""Appointment booking for the voice receptionist.

Reads the booking rules from knowledge/company_facts.md, lists free 2-hour
windows for a day, and books a window for a caller. Bookings are kept in a JSON
file. All times are Central Time.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import date, datetime, time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FACTS_FILE = PROJECT_ROOT / "knowledge" / "company_facts.md"
BOOKINGS_FILE = Path(__file__).resolve().parent / "bookings.json"

DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
DASH = r"\s*[–-]\s*"  # en dash or hyphen


class BookingError(Exception):
    """The booking can't be made. The message says why, in plain words."""


@dataclass(frozen=True)
class Window:
    start: time
    end: time
    label: str  # as written in the facts, e.g. "2–4"


@dataclass(frozen=True)
class Rules:
    windows: list[Window]
    open_hours: dict[int, tuple[time, time]]  # weekday (0 = Monday) -> (open, close)
    same_day_cutoff: time
    technicians: int  # how many bookings one window can take


# ---------------------------------------------------------------------------
# Reading the rules from company_facts.md
# ---------------------------------------------------------------------------

def _clock(text: str) -> time:
    """'7am' -> 07:00, '2pm' -> 14:00, '12pm' -> 12:00."""
    m = re.fullmatch(r"(\d{1,2})(?::(\d\d))?\s*(am|pm)", text.strip().lower())
    if not m:
        raise ValueError(f"Can't read the time {text!r}")
    hour, minute, ampm = int(m.group(1)), int(m.group(2) or 0), m.group(3)
    if ampm == "pm" and hour != 12:
        hour += 12
    if ampm == "am" and hour == 12:
        hour = 0
    return time(hour, minute)


def _window_hour(n: int) -> int:
    """Window times are written without am/pm: 8 and 10 are morning, 2 and 4 afternoon."""
    return n + 12 if n < 8 else n


def _find_line(facts: str, prefix: str) -> str:
    for line in facts.splitlines():
        if line.strip().lstrip("- ").startswith(prefix):
            return line
    raise ValueError(f"company_facts.md has no line starting with {prefix!r}")


def load_rules(facts_path: Path = FACTS_FILE) -> Rules:
    facts = Path(facts_path).read_text(encoding="utf-8")

    # "Appointments in 2-hour windows: 8–10, 10–12, 12–2, 2–4, 4–6"
    windows_text = _find_line(facts, "Appointments in").split(":", 1)[1]
    windows = []
    for m in re.finditer(rf"(\d{{1,2}}){DASH}(\d{{1,2}})", windows_text):
        start, end = _window_hour(int(m.group(1))), _window_hour(int(m.group(2)))
        windows.append(Window(time(start), time(end), m.group(0).strip()))

    # "Opening hours for appointments: Mon–Sat 8am–6pm (Central Time)"
    hours_text = _find_line(facts, "Opening hours").split(":", 1)[1]
    open_hours: dict[int, tuple[time, time]] = {}
    day = "|".join(DAY_NAMES)
    clock = r"\d{1,2}(?::\d\d)?\s*[ap]m"
    for m in re.finditer(rf"({day})(?:{DASH}({day}))?\s+({clock}){DASH}({clock})", hours_text):
        first = DAY_NAMES.index(m.group(1))
        last = DAY_NAMES.index(m.group(2)) if m.group(2) else first
        for weekday in range(first, last + 1):
            open_hours[weekday] = (_clock(m.group(3)), _clock(m.group(4)))

    # "Same-day appointments can only be booked when calling before 12pm"
    same_day = re.search(rf"before\s+({clock})", _find_line(facts, "Same-day"))
    if not same_day:
        raise ValueError("Can't read the same-day cut-off time in company_facts.md")

    # "Technicians: 5, so each window can take up to 5 bookings"
    technicians = re.search(r"Technicians:\s*(\d+)", _find_line(facts, "Technicians"))
    if not technicians or int(technicians.group(1)) < 1:
        raise ValueError("Can't read the number of technicians in company_facts.md")

    if not windows or not open_hours:
        raise ValueError("Can't read the appointment windows or opening hours")
    return Rules(windows, open_hours, _clock(same_day.group(1)), int(technicians.group(1)))


# ---------------------------------------------------------------------------
# Bookings
# ---------------------------------------------------------------------------

class BookingBook:
    """Free windows and bookings, stored in a JSON file."""

    def __init__(self, path: Path = BOOKINGS_FILE, rules: Rules | None = None):
        self.path = Path(path)
        self.rules = rules or load_rules()

    # -- storage --------------------------------------------------------------

    def _load(self) -> list[dict]:
        if not self.path.exists():
            return []
        return json.loads(self.path.read_text(encoding="utf-8"))

    def _save(self, bookings: list[dict]) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(bookings, indent=2), encoding="utf-8")
        tmp.replace(self.path)  # replace in one step, so a crash can't leave half a file

    # -- rules ----------------------------------------------------------------

    def _bookable_windows(self, day: date, now: datetime) -> list[Window]:
        """Windows allowed on this day by business hours and the same-day rule."""
        hours = self.rules.open_hours.get(day.weekday())
        if hours is None or day < now.date():
            return []  # closed that day, or the day is in the past
        if day == now.date() and now.time() >= self.rules.same_day_cutoff:
            return []  # same-day rule: only when calling before the cut-off
        opens, closes = hours
        allowed = [w for w in self.rules.windows if w.start >= opens and w.end <= closes]
        if day == now.date():
            allowed = [w for w in allowed if w.start > now.time()]  # not started yet
        return allowed

    # -- public ---------------------------------------------------------------

    def _count(self, bookings: list[dict], day: date, window: str) -> int:
        return sum(1 for b in bookings if b["date"] == day.isoformat() and b["window"] == window)

    def free_windows(self, day: date, now: datetime | None = None) -> list[str]:
        """Labels of the windows that can still be booked on `day`, e.g. ["12–2", "2–4"].

        A window is free until every technician has a booking in it."""
        now = now or datetime.now()
        bookings = self._load()
        return [w.label for w in self._bookable_windows(day, now)
                if self._count(bookings, day, w.label) < self.rules.technicians]

    def book(self, day: date, window: str, name: str, phone: str, address: str,
             problem: str, now: datetime | None = None) -> dict:
        """Book `window` on `day`. Returns the booking, or raises BookingError."""
        now = now or datetime.now()

        details = {"name": name, "phone": phone, "address": address, "problem": problem}
        missing = [field for field, value in details.items() if not str(value).strip()]
        if missing:
            raise BookingError(f"Missing: {', '.join(missing)}")
        digits = re.sub(r"\D", "", phone)
        if len(digits) != 10:
            raise BookingError("The phone number must have 10 digits")

        window = window.replace("-", "–").replace(" ", "")
        if window not in {w.label for w in self.rules.windows}:
            raise BookingError(f"{window} is not one of our appointment windows")
        if window not in {w.label for w in self._bookable_windows(day, now)}:
            raise BookingError(f"The {window} window on {day.isoformat()} can't be booked")

        bookings = self._load()
        if self._count(bookings, day, window) >= self.rules.technicians:
            raise BookingError(f"The {window} window on {day.isoformat()} is fully booked")
        same_address = address.strip().lower()
        if any(b["date"] == day.isoformat() and b["window"] == window
               and b["address"].lower() == same_address for b in bookings):
            raise BookingError(f"{address.strip()} already has a booking in the {window} "
                               f"window on {day.isoformat()}")

        booking = {"date": day.isoformat(), "window": window, "name": name.strip(),
                   "phone": digits, "address": address.strip(), "problem": problem.strip(),
                   "booked_at": now.isoformat(timespec="minutes")}
        bookings.append(booking)
        self._save(bookings)
        return booking
