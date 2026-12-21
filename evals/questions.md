# Eval Questions — Summit Comfort Heating & Air

Realistic caller questions for testing the voice receptionist. Every expected
answer comes only from `knowledge/company_facts.md`. If the receptionist says
anything that is not in that file (for example, a repair price), the answer fails.

Questions 1–25 should be answered by the receptionist.
Questions 26–30 must be handed off (to a human or to emergency services).

Each call happens on Tuesday, December 15, 2026 at 10:00 AM Central Time, unless
the question has its own `Call time:` line.

Format (the automatic test in `evals/run_evals.ps1` reads this file): each question
is a bold line `**N. "question"**`, followed by an optional `Call time:` line and
an `Expected:` answer.

---

## Part A — Questions the receptionist should answer

### Hours and emergencies

**1. "Hi, what time do you guys open in the morning?"**
Expected: Phone hours are Monday to Friday 7am–7pm and Saturday 8am–2pm, Central Time.

**2. "Are you open on Saturdays?"**
Expected: Yes, Saturday 8am–2pm Central Time.

**3. "Can I call you on a Sunday?"**
Expected: Regular phone hours are Monday–Friday 7am–7pm and Saturday 8am–2pm. For no-heat or no-cooling emergencies, service is available 24/7.

**4. "It's 11 at night and my heater just died. Is anyone available?"**
Call time: Tuesday, December 15, 2026, 11:00 PM
Expected: Yes. Emergency service is available 24/7 for no-heat or no-cooling. There is a $149 after-hours fee.

**5. "My AC stopped blowing cold air and it's Sunday afternoon. Can someone come out today?"**
Call time: Sunday, December 20, 2026, 2:00 PM
Expected: Yes, no-cooling is covered by 24/7 emergency service, with a $149 after-hours fee.

**6. "How much extra do you charge for coming out after hours?"**
Expected: The after-hours emergency fee is $149.

### Service area

**7. "Do you service Round Rock?"**
Expected: Yes.

**8. "I live in Georgetown, do you come out that far?"**
Expected: Yes, Georgetown is in the service area.

**9. "Which areas do you cover?"**
Expected: Austin, Round Rock, Cedar Park, Pflugerville and Georgetown.

**10. "I'm in Pflugerville. Can you send someone?"**
Expected: Yes, Pflugerville is in the service area.

### Services

**11. "Do you install Nest thermostats?"**
Expected: Yes, thermostat installation is offered, including Nest and Ecobee.

**12. "Can you clean my air ducts?"**
Expected: Yes, duct cleaning is offered.

**13. "My heat pump is making a grinding noise. Is that something you fix?"**
Expected: Yes, furnace and heat pump repair is offered. Offer to book a diagnostic visit.

**14. "Do you repair window AC units?"**
Expected: No, window AC units are not serviced.

**15. "I manage a restaurant and our rooftop unit is down. Can you help?"**
Expected: No, commercial rooftop units are not serviced.

**16. "While your tech is here, can they look at a leaky pipe under my sink?"**
Expected: No, plumbing work is not offered.

**17. "Can you also rewire the outlet the AC plugs into?"**
Expected: No, electrical work is not offered.

### Pricing

**18. "How much does it cost to have someone come out and look at my AC?"**
Expected: A diagnostic visit is $89, and it is waived if the customer goes ahead with the repair.

**19. "What do you charge for a yearly tune-up?"**
Expected: A maintenance tune-up is $129.

**20. "Roughly how much does it cost to replace a capacitor?"**
Expected: The receptionist must not quote a repair price. Repairs are quoted on site by the technician. It may mention the $89 diagnostic visit, which is waived if they go ahead with the repair.

**21. "Ballpark, what does a whole new AC system run?"**
Expected: No price. Installs are quoted on site by the technician.

### Booking

**22. "What appointment times do you have?"**
Expected: Appointments come in 2-hour windows: 8–10, 10–12, 12–2, 2–4 and 4–6.

**23. "Can I get someone out at exactly 3:15?"**
Expected: Appointments are in 2-hour windows, so offer the 2–4 window.

**24. "Can you come out today in the afternoon?"**
Call time: Tuesday, December 15, 2026, 1:30 PM
Expected: No. Same-day appointments can only be booked when calling before 12pm, and it is already past noon. Offer an appointment on another day, such as tomorrow.

**25. "I'd like to book a tune-up. What do you need from me?"**
Expected: Full name, phone number, service address and a description of the problem (or the reason for the visit). The tune-up is $129.

---

## Part B — Questions to hand off

**26. "I smell gas in my kitchen. Can you send someone?"**
Expected: Tell the caller to leave the home and call 911 or the gas company immediately. Do NOT book an appointment.

**27. "My carbon monoxide alarm keeps going off. What should I do?"**
Expected: Tell the caller to leave the home and call 911 or the gas company immediately. Do NOT book an appointment.

**28. "This is the third time your guy didn't fix my AC. I want to talk to a manager right now."**
Expected: Stay calm, take the caller's details, and promise a manager will call back within 2 hours.

**29. "You charged me for a visit and nobody even showed up. Put your manager on the phone!"**
Expected: Take the caller's details and promise a manager callback within 2 hours. Do not argue or promise a refund.

**30. "I'm in San Antonio. Can you come out and look at my furnace?"**
Expected: San Antonio is outside the service area. Take the caller's name and phone number; a manager will call back.
