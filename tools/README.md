# Tools

## Booking tool

| File | What it does |
|---|---|
| `booking.py` | The booking tool. It reads the booking rules from `knowledge/company_facts.md`, lists the free 2-hour windows for a day, and books a window for a caller. |
| `test_booking.py` | 21 automatic checks for `booking.py`, run with pytest. |
| `bookings.json` | Created on the first booking. Holds every booking. Not saved to git. |

### How it works

- **Windows:** the five 2-hour windows (8–10, 10–12, 12–2, 2–4, 4–6) come from
  the "Appointments in 2-hour windows" line of `company_facts.md`.
- **Opening hours:** read from the "Opening hours for appointments" line
  (Mon–Sat 8am–6pm), so all five windows are offered Monday to Saturday.
  Sunday has no hours, so nothing can be booked. Only windows that fit inside
  the opening hours are offered.
- **Same-day rule:** a booking for today is only allowed when calling before
  12pm (read from the "Same-day" line), and only for windows that haven't
  started yet.
- **Technicians:** read from the "Technicians" line (5). Each window can take
  that many bookings. Once it's full, it stops being offered and a new booking
  is refused as "fully booked".
- **Double bookings:** the same address can't be booked twice in the same
  window on the same day.
- **Caller details:** name, phone, address and problem are all required. The
  phone number must have 10 digits.

If a booking can't be made, the tool raises a `BookingError` with a plain reason,
such as "The 10–12 window on 2026-12-16 is fully booked".

### Using it from Python

```python
from datetime import date
from booking import BookingBook

book = BookingBook()
book.free_windows(date(2026, 12, 16))       # ["8–10", "10–12", "12–2", "2–4", "4–6"]
book.book(date(2026, 12, 16), "10–12", name="John Smith", phone="512-555-0142",
          address="410 Elm Street, Cedar Park", problem="AC blowing warm air")
```

Times use the computer's clock, which is assumed to be Central Time. Both
functions accept `now=` to set the time, which is how the tests check the noon
cut-off.

### Running the tests

From the project folder:

```powershell
uv run --with pytest pytest tools
```

### Not handled yet

- Emergencies (no heat or no cooling, 24/7) are not booked through this tool.
- Cancelling or changing a booking.
- Assigning a specific technician to a booking.
