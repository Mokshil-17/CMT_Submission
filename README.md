# Brasswork application review

**The model drafts. A person decides.** This is a command-line pipeline that checks makerspace applications against the rules in `areas.json` and drafts a note for each one, plus a small web app where staff read the drafts and record their own decisions.

See [DESIGN.md](DESIGN.md) for how it works, [CHANGELOG.md](CHANGELOG.md) for versions and [AI_LOG.md](AI_LOG.md) for how AI was used.

## Prerequisites
- Python 3.11 or newer (developed on 3.14, Windows 11).
- Git.
- Optional, for LLM drafting: [Ollama](https://ollama.com) or any OpenAI-compatible endpoint.

## Setup
```bash
git clone https://github.com/Mokshil-17/CMT_Submission.git
cd CMT_Submission
python -m venv venv
# Windows:      venv\Scripts\activate
# macOS/Linux:  source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # Windows: copy .env.example .env   (only needed for LLM mode)
```
`requirements.txt` pins `requests`, `flask`, `pytest` and `tzdata`. `tzdata` supplies time-zone data, which Windows does not ship.

## Run the pipeline
```bash
# Offline: no network, no key. Keyword drafter.
python -m pipeline --input data --output output --offline

# With a model: reads LLM_BASE_URL, LLM_MODEL, LLM_API_KEY from the environment or .env
python -m pipeline --input data --output output

# Dev: draft only the first N applications
python -m pipeline --input data --output output --limit 5
```
It writes these files to the output folder (created if missing):

| File | Contents |
|---|---|
| `rejected.csv` | `line_number, application_id, reason` (lines counted from 1) |
| `superseded.csv` | `application_id, replaced_by` |
| `rule_checks.csv` | `application_id, area_id, check, result, detail` |
| `drafts.jsonl` | one draft per current application (written line by line) |

If an LLM call fails for one application, that application gets an offline draft (`drafted_by: "offline"`) with a review reason. If the `LLM_*` variables are missing, the whole run uses offline drafts and prints a warning.

## Run the review app
```bash
python -m app                                   # http://127.0.0.1:5000
python -m app --input data --output output --port 5000
```
The folders can also be set with `APP_INPUT_DIR` and `APP_OUTPUT_DIR`. Run the pipeline first: the app reads `drafts.jsonl` and `rule_checks.csv` from the output folder, and the original applications from the input folder.

- **List page:** filter by status/decision, area, tag and needs_review, or search the text.
- **Detail page:** the application, the rule checks (green pass, red fail, amber unclear), the draft labelled **"AI DRAFT – not a decision"** with `drafted_by`/`model`, and the decision form. The choices are book an induction, ask for more information, or decline; decline requires a reason. The reviewer's name is required.
- **Storage:** decisions are kept in `output/decisions.db` (SQLite), separate from the drafts, with an append-only history.
- **Export decisions.csv** (link in the header) downloads `decisions.csv` and also writes it to `output/decisions.csv`.

Screen recording: _link to be added_.

## Run the evaluation
```bash
python -m eval.run_eval --offline --output output/eval_offline.md   # keyword drafter
python -m eval.run_eval --runs 3                                    # LLM from .env -> output/eval.md
python -m eval.run_eval --runs 3 --output output/eval_hosted.md     # with a hosted model in .env
```
It drafts every sample in `data/labelled_sample.jsonl` N times and reports:
- tag precision, recall and F1 (per tag and overall);
- agreement between the **text-based** needs_review flag and the staff label (the sample has no rule data);
- the mismatched cases;
- run-to-run stability;
- seconds per draft (mean, p50, p95).

Every number in the report is computed by the script.

## Run the tests
```bash
python -m pytest -q
```
The tests cover the loader, dedupe and rule checks, including the induction expiry boundary, Feb 29, time-zone shifts and the 60-minute overlap.

## Local model
| | |
|---|---|
| Model | `qwen2.5:3b-instruct` |
| Parameters | 3.1B |
| Quantisation | Q4_K_M (GGUF) |
| Runtime | Ollama 0.40.21 |
| Hardware | Laptop, 12th Gen Intel Core i7-1255U (CPU), Intel Iris Xe Graphics (integrated), 16 GB RAM |
| One draft | 10.8 s warm, 23.2 s first call including model load (`python -m eval.model_info`) |

Set it up:
```bash
ollama pull qwen2.5:3b-instruct
# .env
LLM_BASE_URL=http://localhost:11434/v1
LLM_MODEL=qwen2.5:3b-instruct
LLM_API_KEY=ollama
python -m eval.model_info      # prints model, Ollama version, parameters, quantisation; times one draft
ollama --version               # runtime version
ollama show qwen2.5:3b-instruct
```

### Hosted model used for comparison
Groq (free tier), `LLM_BASE_URL=https://api.groq.com/openai/v1`, `LLM_MODEL=qwen/qwen3.8-27b`, key from https://console.groq.com/keys.
To use it, put those three values in `.env`, or export them in your shell (exported values take priority over `.env`).

### Local vs hosted (from `output/eval.md` and `output/eval_hosted.md`)
| Metric (30 samples × 3 runs) | Local qwen2.5:3b-instruct (Ollama, i7-1255U laptop) | Hosted qwen/qwen3.8-27b (Groq free tier) | Offline keyword drafter |
|---|---|---|---|
| Tag precision (micro) | 0.727 | 0.951 | 0.953 |
| Tag recall (micro) | 0.762 | 0.921 | 0.976 |
| Tag F1 (micro) | 0.744 | 0.935 | 0.965 |
| needs_review agreement | 1.000 (90/90) | 0.989 (89/90) | 1.000 (90/90) |
| Samples with identical tags in every run | 30/30 | 29/30 | 30/30 |
| Samples with identical needs_review in every run | 30/30 | 29/30 | 30/30 |
| Mean pairwise tag Jaccard across runs | 1.000 | 0.989 | 1.000 |
| Seconds per draft: mean / p50 / p95 | 14.70 / 14.23 / 21.73 | 8.26 / 8.03 / 15.05 | 0.00 / 0.00 / 0.00 |
| LLM failures -> offline fallback | 0 | 1 | 0 |

Copied from the generated reports (`output/eval.md`, `output/eval_hosted.md`, `output/eval_offline.md`).
- The larger hosted model tags much better (F1 0.935 vs 0.744) and is faster per draft. Its times include waiting on free-tier rate limits (HTTP 429 + `Retry-After`).
- needs_review agreement is high for every drafter because the code-side flags (`pipeline/flags.py`) set it. The model can only add to it.
- The offline drafter's scores are **optimistic**: its keywords and flags were written after reading this sample. Treat it as a baseline, not as a fair test.


## Repository layout
```
pipeline/            python -m pipeline
  __main__.py        CLI: load -> dedupe -> rules -> drafts
  loader.py          read + validate lines -> rejected rows
  dedupe.py          latest submission per person -> superseded rows
  rules.py           area_open, age, induction, availability (pure Python)
  flags.py           code-side needs_review reasons (text + rule results)
  tags.py            allowed tag list
  draft.py           model input (no personal data) + post-validation of drafts
  drafter_offline.py keyword drafter
  drafter_llm.py     OpenAI-compatible chat completions client
  text.py, writer.py helpers
app/                 python -m app (Flask, SQLite, Jinja templates)
eval/                run_eval.py (report), model_info.py (model details + timing)
tests/               pytest: loader, dedupe, rules
data/                input files as supplied (never edited)
output/              results from a run with the local model
```

## Troubleshooting
- **`ZoneInfoNotFoundError` / no time zone found:** run `pip install -r requirements.txt` (installs `tzdata`).
- **All drafts say `drafted_by: offline` without `--offline`:** check that `.env` has `LLM_BASE_URL` and `LLM_MODEL`, and that the server is running (`ollama serve`, or open the Ollama app). Read the `review_reasons` in `drafts.jsonl` for the error.
- **Very slow drafts:** the first call loads the model. Use `--limit 5` while testing.
- **HTTP 400 from a provider:** some do not support JSON mode. The client retries without it automatically.
- **`ModuleNotFoundError: pipeline`:** run the commands from the repository root.
- **Port 5000 in use** (common on macOS): `python -m app --port 5050`.
- **Start the review over:** delete `output/decisions.db`.
