# Brasswork application review

**The model drafts. A person decides.**

This repository has two parts:
1. **A pipeline** (`python -m pipeline`). It checks makerspace applications against the rules in `areas.json` and drafts a short note for each one.
2. **A review app** (`python -m app`). Staff read the drafts in it and record their own decisions.

More: [DESIGN.md](DESIGN.md) · [CHANGELOG.md](CHANGELOG.md) · [AI_LOG.md](AI_LOG.md) · Screen recording: [Video Link](https://drive.google.com/file/d/11wJXx4wjNa3uZP-RySgM0lXgKLVuxCUc/view?usp=sharing)

---

## Quick start (5 minutes, no model needed)

You need **Python 3.11+** and **Git**.

```bash
git clone https://github.com/Mokshil-17/CMT_Submission.git
cd CMT_Submission
python -m venv venv
venv\Scripts\activate                 # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt

python -m app                                                 # 1. review the committed results: http://127.0.0.1:5000
python -m pipeline --input data --output my_output --offline  # 2. run the pipeline yourself (Ctrl+C the app first, or use a new terminal)
python -m app --output my_output                              # 3. review your own run
```

`output/` already holds the results of a run with a language model. Writing a new run to `output/` replaces them, so use another folder such as `my_output`.

Activate the venv again (`venv\Scripts\activate`) in every new terminal. Run all commands from the repository folder.

---

## 1. The pipeline

```bash
python -m pipeline --input data --output my_output --offline   # no network, no key
python -m pipeline --input data --output my_output             # with a language model (see section 4)
python -m pipeline --input data --output my_output --limit 5   # only draft the first 5 (for testing)
python -m pipeline --input data --output my_output --redraft-offline   # keep existing model drafts, redraft only offline ones
```

It writes these files to the output folder (created if missing):

| File | Contents |
|---|---|
| `rejected.csv` | lines that could not be used: `line_number, application_id, reason` |
| `superseded.csv` | earlier submissions replaced by a later one: `application_id, replaced_by` |
| `rule_checks.csv` | `application_id, area_id, check, result, detail` (result is pass, fail or unclear) |
| `drafts.jsonl` | one draft note per current application |

The rule checks are always done by code, never by the model. If the model fails for one application, that application gets an offline draft and a review reason saying why. After 3 failures in a row the model is switched off for the rest of the run, and a `WARNING` is printed.

## 2. The review app

```bash
python -m app                       # http://127.0.0.1:5000
python -m app --port 5050           # if port 5000 is busy
```

By default it reads `output/` (drafts and rule checks) and `data/` (the original applications). Other folders: `--input DIR --output DIR`.

- **List page:** filter by decision, area, tag and needs review, or search the text.
- **Application page:** the application, the rule checks (green pass, red fail, amber unclear), the draft in a box marked **"AI DRAFT – not a decision"**, and the decision form.
- **Decide:** book an induction, ask for more information, or decline (a reason is required). Enter your name as reviewer. Every change is kept in a history on the same page.
- **Export decisions.csv** (top right): downloads one row per decided application (its current decision) and also saves it as `output/decisions.csv`.

Decisions are stored in `output/decisions.db` (SQLite), separate from the drafts. To start the review again, delete that file.

## 3. Tests and evaluation

```bash
python -m pytest -q                                             # tests: loader, dedupe, rules, flags, drafts
python -m eval.run_eval --offline --output my_output/eval_offline.md   # evaluate the offline drafter
python -m eval.run_eval --runs 3 --output my_output/eval.md            # evaluate the model in .env
```

The evaluation drafts the 30 hand-labelled samples in `data/labelled_sample.jsonl` (3 times by default). It reports:
- how well the tags and the "needs review" flag match the staff labels;
- which cases went wrong;
- how much the results change between runs;
- seconds per draft.

Every number comes from the script. Only the text-based "needs review" flag is compared, because the samples have no ages, areas or availability.

## 4. Using a language model

Any OpenAI-compatible endpoint works. Copy the example settings file and fill it in:

```bash
copy .env.example .env               # macOS/Linux: cp .env.example .env
```

| Setting | Local (Ollama) | Hosted (Groq, free tier) |
|---|---|---|
| `LLM_BASE_URL` | `http://localhost:11434/v1` | `https://api.groq.com/openai/v1` |
| `LLM_MODEL` | `qwen2.5:3b-instruct` | `qwen/qwen3.8-27b` |
| `LLM_API_KEY` | `ollama` | your key from https://console.groq.com/keys |
| `LLM_TIMEOUT` (optional) | e.g. `180` on a slow laptop | leave empty (default 60 s) |
| `LLM_REASONING_EFFORT` (optional) | leave empty | `low` for reasoning models such as `openai/gpt-oss-20b` (otherwise they return no JSON) |

**Using a reasoning model** (for example `openai/gpt-oss-20b`, DeepSeek-R1, or Qwen3 with thinking on)? Set `LLM_REASONING_EFFORT=low`. Otherwise the model can spend its whole token budget thinking and return no JSON. Every draft then falls back to offline, and the run prints `WARNING: LLM switched off after 3 failures in a row`.

For the local model, install [Ollama](https://ollama.com) first, then run `ollama pull qwen2.5:3b-instruct`.
To check the setup and time one draft, run `python -m eval.model_info`. It prints the model, the Ollama version, the parameter count and the quantisation.

The model only sees the application id, the free-text fields, the requested areas and the rule results (pass, fail or unclear). It never sees names, contact details or dates of birth. See DESIGN.md.

---

## Results

### Which model produced `output/`
`output/drafts.jsonl` has 205 drafts, and **204 were written by a hosted model on Groq** (free tier):
- **110 by `qwen/qwen3.8-27b`** (first run). Partway through that run, Groq's free limit of 200,000 tokens per day for this model ran out. The model was switched off after 3 failures and the rest were drafted offline (warning in `output/pipeline_run.log`).
- **94 by `openai/gpt-oss-20b`**. These replaced the offline drafts using `--redraft-offline` with `LLM_REASONING_EFFORT=low` (log: `output/pipeline_redraft.log`).
- **1 offline draft** (APP-48812). `gpt-oss-20b` failed on it twice. The draft says so in its review reasons.

Each draft records `drafted_by` and `model`. `rejected.csv`, `superseded.csv` and `rule_checks.csv` do not depend on the model.

### Local model (bonus)
| | |
|---|---|
| Model | `qwen2.5:3b-instruct`, 3.1B parameters, Q4_K_M quantisation (GGUF) |
| Runtime | Ollama 0.40.21 |
| Hardware | Laptop: Intel Core i7-1255U (12th Gen), Intel Iris Xe Graphics (integrated), 16 GB RAM |
| Runs on | CPU only (Ollama reports `size_vram: 0`) |
| Time per draft | about 15 s on average (eval: mean 14.70 s, p50 14.23 s, p95 21.73 s), but **11 s to 60 s** depending on how hot the laptop was |

**Why the local model did not draft `output/`:**
- This 15 W laptop chip slows down under long, continuous load.
- After about two hours of inference, one draft took 60 s (it was 11 s at the start).
- During the full run, 3 requests in a row hit the 60 s timeout, so the model was switched off and most drafts fell back to offline.

For a full local run, plug the laptop in, choose Windows "Best performance", set `LLM_TIMEOUT=180`, and allow 1–3 hours.

### Local vs hosted on the labelled sample (30 samples × 3 runs)
Copied from `output/eval.md` (local), `output/eval_hosted.md` (hosted) and `output/eval_offline.md`.

| Metric | Local qwen2.5:3b-instruct | Hosted qwen/qwen3.8-27b | Offline keywords |
|---|---|---|---|
| Tag precision | 0.727 | 0.951 | 0.953 |
| Tag recall | 0.762 | 0.921 | 0.976 |
| Tag F1 | 0.744 | 0.935 | 0.965 |
| "Needs review" matches staff | 90/90 | 89/90 | 90/90 |
| Same tags in every run | 30/30 | 29/30 | 30/30 |
| Seconds per draft (mean / p50 / p95) | 14.70 / 14.23 / 21.73 | 8.26 / 8.03 / 15.05 | 0.00 |
| Model failures (fell back to offline) | 0 | 1 | – |

- The bigger hosted model tags much better than the small local one. Its times include waiting on free-tier rate limits.
- "Needs review" matches well for every drafter because code sets it (`pipeline/flags.py`). The model can only add reasons, never remove them.
- The offline scores are optimistic: its keywords were written after reading these samples.

---

## Repository layout
```
pipeline/   the pipeline (python -m pipeline)
  __main__.py         command line: load -> dedupe -> rules -> drafts
  loader.py           read and validate lines -> rejected.csv
  dedupe.py           keep each person's latest submission -> superseded.csv
  rules.py            area_open, age, induction, availability -> rule_checks.csv
  flags.py            code-side "needs review" reasons
  tags.py             allowed tag list
  draft.py            what the model sees + checks on every draft
  drafter_offline.py  keyword drafter (no network)
  drafter_llm.py      OpenAI-compatible model client
  text.py, writer.py  small helpers
app/        the review app (python -m app): Flask, SQLite, templates
eval/       run_eval.py (evaluation report), model_info.py (model details + timing)
tests/      pytest tests for loader, dedupe, rules, flags and drafts
data/       the input files, unchanged
output/     results: pipeline files, eval reports, decisions.csv
```

## Troubleshooting
| Problem | Fix |
|---|---|
| `ModuleNotFoundError` | Activate the venv and run commands from the repository folder. |
| `ZoneInfoNotFoundError` | `pip install -r requirements.txt` (installs `tzdata`, needed on Windows). |
| All drafts are `offline` without `--offline` | Check `.env` has `LLM_BASE_URL` and `LLM_MODEL`, and that Ollama is running. The reason is in each draft's `review_reasons`. |
| `WARNING: LLM switched off after 3 failures in a row` | The model is down, rate-limited or too slow. Raise `LLM_TIMEOUT` or try again later. |
| Very slow drafts | The first draft loads the model. Use `--limit 5` while testing. |
| Some drafts fell back to offline | Fix the cause (limit, timeout, model), then rerun with `--redraft-offline` to redraft only those. |
| Reasoning model (gpt-oss) fails every draft | Set `LLM_REASONING_EFFORT=low`. |
| Port 5000 is busy | `python -m app --port 5050` |
