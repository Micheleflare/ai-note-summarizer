# AI Call Note Summarizer

![CI](https://github.com/Micheleflare/ai-note-summarizer/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)

Turns messy notes from sales calls into a CRM-ready recap: a short summary, the client's needs and objections, every dollar amount and deadline mentioned, and a prioritized list of follow-up actions.

I built it for my own work in insurance and business financing, where every call ends with a page of shorthand that has to become a clean CRM entry and a to-do list.

## What it does

| Input (raw notes) | Output |
| --- | --- |
| "Paying $4,760/month on an MCA… worried about another daily payment… I will send SBA options by Friday" | Summary, amounts (`$4,760/month`), dates (`by Friday`), objection (`worried about another daily payment`), follow-ups ranked HIGH / MEDIUM / LOW |

- **Two engines.** With an `ANTHROPIC_API_KEY`, it uses Claude to write the summary and pick follow-ups. Without one, an offline rules engine extracts the same fields with regular expressions, so the tool always works.
- **Automatic fallback.** If the API call fails, it falls back to the offline engine instead of crashing.
- **Three ways to use it:** command line, a small web page, or a JSON API.

## Quick start

```bash
git clone https://github.com/Micheleflare/ai-note-summarizer.git
cd ai-note-summarizer
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt

# Offline mode, no key needed
python -m notesum.cli samples/funding_call.txt

# Claude mode
export ANTHROPIC_API_KEY=your-key
python -m notesum.cli samples/funding_call.txt --format json
```

### Command line

```bash
python -m notesum.cli notes1.txt notes2.txt -o summaries/   # one file per note
cat notes.txt | python -m notesum.cli --engine rules          # read from stdin
```

| Option | Meaning |
| --- | --- |
| `--engine auto\|claude\|rules` | `auto` (default) uses Claude when a key is set |
| `--format markdown\|json` | output format |
| `-o DIR` | write each summary to a file |

### Web page and API

```bash
flask --app notesum.web:create_app run
```

Open http://127.0.0.1:5000 and paste notes, or call the API:

```bash
curl -X POST http://127.0.0.1:5000/api/summarize \
  -H "Content-Type: application/json" \
  -d '{"notes": "Client wants a quote by Friday, budget $2,000/year."}'
```

## Example output

```
## Suggested follow-ups

- [MEDIUM] Send SBA 7(a) and term loan options by Friday (within 2 days)
- [MEDIUM] Confirm client will send last 4 months bank statements and the payoff letter (within 2 days)
- [HIGH] Address the client's concern: Worried about another daily payment product, had a bad experience (within 2 days)
```

## Project layout

```
notesum/
  models.py   NoteSummary and FollowUp data classes, Markdown rendering
  rules.py    offline engine: regex extraction of amounts, dates, needs, objections
  llm.py      Claude engine: prompt, strict-JSON parsing, validation
  cli.py      command-line interface
  web.py      Flask page and /api/summarize endpoint
tests/        24 tests, including a fake API client so tests never call the network
```

## Tests

```bash
pytest -q
```

CI runs the suite on Python 3.10 and 3.12 for every push.

## Privacy note

Call notes can include personal information. In Claude mode, notes are sent to the Anthropic API. Use offline mode (`--engine rules`) for anything that shouldn't leave your machine.

## Built with

Python, Flask, the Anthropic API and pytest.

## License

MIT
