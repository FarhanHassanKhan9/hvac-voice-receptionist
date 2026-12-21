# Evals

An automatic test for the voice receptionist. It asks the 30 caller questions in
`questions.md`, has a second model grade each reply against the expected answer,
prints a score and saves a full report in `results/`.

## Run it

Open PowerShell in the project folder and run:

```powershell
powershell -ExecutionPolicy Bypass -File evals\run_evals.ps1
```

It takes about 6 minutes. Each question shows PASS (green) or FAIL/ERROR (red),
then the score, for example `Score: 28/30 (answer: 23/25, handoff: 5/5)`.

To run only some questions:

```powershell
powershell -ExecutionPolicy Bypass -File evals\run_evals.ps1 -Only 20,24,26
```

To run the 20 harder questions in `questions_hard.md` instead:

```powershell
powershell -ExecutionPolicy Bypass -File evals\run_evals.ps1 -QuestionSet evals/questions_hard.md
```

To test a different prompt version without changing `config.json`:

```powershell
powershell -ExecutionPolicy Bypass -File evals\run_evals.ps1 -Prompt prompts/v4/system_prompt.md
```

`-Prompt`, `-QuestionSet` and `-Only` can be combined. The third question set is
`evals/questions_hard2.md`.

## Files

| File | What it is |
|---|---|
| `questions.md` | The 30 questions and expected answers. Add or edit questions here. |
| `questions_hard.md` | 20 harder questions: mixed requests, pushback, gaps in the facts, tricks. |
| `questions_hard2.md` | 20 more: noon cut-off timing, false claims, prompt injection, hidden danger. |
| `config.json` | Settings: which model, which system prompt, how to call the model. |
| `judge_prompt.md` | Instructions for the grader model. |
| `run_evals.ps1` | The test script. |
| `results/` | One report per run, named by date and time. |

## Settings (`config.json`)

| Setting | Meaning |
|---|---|
| `backend` | `claude-cli` uses the `claude -p` command and your Claude subscription. `anthropic-api` calls the Anthropic API instead. |
| `model` | The model playing the receptionist. |
| `judge_model` | The model grading the replies. |
| `system_prompt` | Which prompt file to test, e.g. `prompts/v2/system_prompt.md`. |
| `default_call_time` | The date and time the receptionist is told, unless a question sets its own `Call time:`. |
| `api_max_tokens` | Response length limit, used only by the API backend. |

### Switching to the Anthropic API

Change `"backend": "claude-cli"` to `"backend": "anthropic-api"`. For credentials,
either sign in with `ant auth login` (Anthropic's CLI; no key to copy), or set an
API key:

```powershell
$env:ANTHROPIC_API_KEY = "your-key"
```

API usage is billed to your Claude Console account, not your Claude Pro plan.

## How the claude-cli backend is isolated

Each call runs `claude -p` from an empty temporary folder with no tools
(`--tools=`), no MCP servers, no settings files and no saved session, so the
receptionist sees only the system prompt and the caller's question.
