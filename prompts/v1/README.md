# Prompt v1

`system_prompt.md` is the system prompt for the voice receptionist. The whole
file is sent to the model, after two placeholders are filled in:

- `{{company_facts}}`: the full text of `knowledge/company_facts.md`
- `{{current_datetime}}`: the current date, day of week and time in Central Time

To try a new version, copy this folder to `prompts/v2/`, edit it, and point
`evals/config.json` at the new file.
