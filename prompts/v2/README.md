# Prompt v2

Same as v1 (see `prompts/v1/README.md` for the placeholders), plus three fixes
for failures found by `evals/questions_hard.md` on v1:

- **Pricing:** never add fees together or work out totals; say the technician
  will confirm how fees combine (v1 guessed "$149 plus $89").
- **Schedule:** never say slots are full or free, because the receptionist can't
  see the schedule (v1 made up "today's appointments are full").
- **Services not offered:** examples of plumbing and electrical work, so a ceiling
  fan is turned down clearly (v1 said "I'm not sure").
