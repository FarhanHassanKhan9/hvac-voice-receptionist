"""Tests for tools/booking.py. Run from the project folder:

    uv run --with pytest pytest tools
"""

from datetime import date, datetime, time

import pytest

from booking import BookingBook, BookingError, load_rules

TUESDAY = date(2026, 12, 15)
WEDNESDAY = date(2026, 12, 16)
SATURDAY = date(2026, 12, 19)
SUNDAY = date(2026, 12, 20)

ALL_WINDOWS = ["8–10", "10–12", "12–2", "2–4", "4–6"]
CALLER = dict(name="John Smith", phone="512-555-0142",
              address="410 Elm Street, Cedar Park", problem="AC blowing warm air")


def at(day: date, hour: int, minute: int = 0) -> datetime:
    return datetime.combine(day, time(hour, minute))


@pytest.fixture
def book(tmp_path):
    """A booking book that saves to a temporary file, so tests never touch real bookings."""
    return BookingBook(path=tmp_path / "bookings.json")


# --- reading company_facts.md ----------------------------------------------

def test_rules_are_read_from_company_facts():
    rules = load_rules()
    assert [w.label for w in rules.windows] == ALL_WINDOWS
    assert rules.windows[2].start == time(12) and rules.windows[4].end == time(18)
    assert rules.open_hours[0] == (time(7), time(19))   # Monday 7am–7pm
    assert rules.open_hours[5] == (time(8), time(14))   # Saturday 8am–2pm
    assert 6 not in rules.open_hours                     # closed Sunday
    assert rules.same_day_cutoff == time(12)


# --- free windows -----------------------------------------------------------

def test_future_weekday_has_all_windows(book):
    assert book.free_windows(WEDNESDAY, now=at(TUESDAY, 15)) == ALL_WINDOWS


def test_saturday_only_has_windows_inside_business_hours(book):
    assert book.free_windows(SATURDAY, now=at(TUESDAY, 10)) == ["8–10", "10–12", "12–2"]


def test_sunday_is_closed(book):
    assert book.free_windows(SUNDAY, now=at(TUESDAY, 10)) == []


def test_past_day_has_no_windows(book):
    assert book.free_windows(TUESDAY, now=at(WEDNESDAY, 9)) == []


# --- same-day rule ----------------------------------------------------------

def test_same_day_before_noon_offers_windows_not_started_yet(book):
    assert book.free_windows(TUESDAY, now=at(TUESDAY, 10, 30)) == ["12–2", "2–4", "4–6"]


def test_same_day_at_11_59_is_still_allowed(book):
    assert book.free_windows(TUESDAY, now=at(TUESDAY, 11, 59)) == ["12–2", "2–4", "4–6"]


def test_same_day_from_noon_onward_offers_nothing(book):
    assert book.free_windows(TUESDAY, now=at(TUESDAY, 12)) == []
    assert book.free_windows(TUESDAY, now=at(TUESDAY, 13, 30)) == []


def test_cannot_book_same_day_after_noon(book):
    with pytest.raises(BookingError, match="can't be booked"):
        book.book(TUESDAY, "4–6", now=at(TUESDAY, 12, 5), **CALLER)


def test_cannot_book_a_window_that_already_started(book):
    with pytest.raises(BookingError, match="can't be booked"):
        book.book(TUESDAY, "8–10", now=at(TUESDAY, 9), **CALLER)


# --- booking ----------------------------------------------------------------

def test_booking_is_saved_and_window_is_no_longer_free(book):
    booking = book.book(WEDNESDAY, "8–10", now=at(TUESDAY, 15), **CALLER)
    assert booking["phone"] == "5125550142"
    assert book.free_windows(WEDNESDAY, now=at(TUESDAY, 15)) == ["10–12", "12–2", "2–4", "4–6"]

    reopened = BookingBook(path=book.path)  # read back from the JSON file
    assert reopened.free_windows(WEDNESDAY, now=at(TUESDAY, 15)) == ["10–12", "12–2", "2–4", "4–6"]


def test_double_booking_is_refused(book):
    book.book(WEDNESDAY, "10–12", now=at(TUESDAY, 15), **CALLER)
    with pytest.raises(BookingError, match="already booked"):
        book.book(WEDNESDAY, "10–12", now=at(TUESDAY, 16),
                  name="Ana Lopez", phone="512-555-0199",
                  address="22 Oak Ave, Austin", problem="No heat")
    assert len(book._load()) == 1


def test_same_window_on_another_day_is_fine(book):
    book.book(WEDNESDAY, "10–12", now=at(TUESDAY, 15), **CALLER)
    book.book(SATURDAY, "10–12", now=at(TUESDAY, 15), **CALLER)
    assert len(book._load()) == 2


def test_window_can_be_typed_with_a_plain_hyphen(book):
    assert book.book(WEDNESDAY, "2-4", now=at(TUESDAY, 15), **CALLER)["window"] == "2–4"


def test_unknown_window_is_refused(book):
    with pytest.raises(BookingError, match="not one of our appointment windows"):
        book.book(WEDNESDAY, "9–11", now=at(TUESDAY, 15), **CALLER)


def test_sunday_booking_is_refused(book):
    with pytest.raises(BookingError, match="can't be booked"):
        book.book(SUNDAY, "8–10", now=at(TUESDAY, 15), **CALLER)


def test_missing_details_are_refused(book):
    with pytest.raises(BookingError, match="Missing: address"):
        book.book(WEDNESDAY, "8–10", now=at(TUESDAY, 15), **{**CALLER, "address": " "})


def test_incomplete_phone_number_is_refused(book):
    with pytest.raises(BookingError, match="10 digits"):
        book.book(WEDNESDAY, "8–10", now=at(TUESDAY, 15), **{**CALLER, "phone": "512-555-01"})
