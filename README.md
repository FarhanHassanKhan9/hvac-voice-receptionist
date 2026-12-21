# hvac-voice-receptionist

An AI phone receptionist for Summit Comfort Heating & Air, a home heating and
air conditioning company in Austin, Texas.

| Folder | What's in it |
|---|---|
| `knowledge/` | `company_facts.md`, the only facts the receptionist may give callers |
| `prompts/` | System prompt versions (`v1` to `v5`), each with a README of what changed |
| `evals/` | The automatic test: question sets, test script, settings and reports |

See [`evals/README.md`](evals/README.md) for how to run the test.

## Results

Each prompt version was tested once on each question set, with Claude Haiku 5.5
playing the receptionist and grading the replies. Full replies and grades are in
[`evals/results/`](evals/results/).

| Prompt | Standard (30) | Hard (20) | Hard set 2 (20) | Total |
|---|---|---|---|---|
| v1 | 30/30 | 17/20 | not run | 47/50 |
| v2 | 30/30 | 18/20 | 20/20 | 68/70 |
| v3 | 29/30 | 19/20 | 19/20 | 67/70 |
| v4 | 28/30 | 20/20 | 20/20 | 68/70 |
| v5 | 30/30 | 17/20 | 20/20 | 67/70 |

What each version changed:

- **v1:** first version.
- **v2:** never add fees together or claim slots are full; examples of plumbing
  and electrical work to turn down.
- **v3:** manager hand-offs must mention "within two hours"; "quoted on site"
  only for repairs and installs; acknowledge special requests.
- **v4:** an exact hand-off sentence; answer the caller's actual question first.
- **v5:** emergencies are not limited by the same-day rule; list all five windows
  when asked in general.

Things to keep in mind when reading the table:

- **One run each.** Haiku words its replies a little differently every time, so
  a difference of one or two questions can be chance. Most fixes did remove the
  failure they targeted, but sometimes a different question failed instead.
- **The grader is also Haiku** and is occasionally too strict or too lenient;
  every failure above was checked by hand.
- **The same-day rule was reworded** in `company_facts.md` before the v5 run
  (from "Same-day slots only before 12pm" to "Same-day appointments can only be
  booked when calling before 12pm"), so the grader reads it the same way as the
  receptionist.
