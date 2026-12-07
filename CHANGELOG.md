# Changelog

All notable changes to this project are documented here.

## [1.0] - 2026-12-07 (final; v1.0 tag moved here)
### Added
- `--redraft-offline`: keep model drafts already in `drafts.jsonl` and redraft only the offline ones.
- Optional `LLM_REASONING_EFFORT` (sent only when set) for reasoning models such as `openai/gpt-oss-20b`.
### Changed
- `output/drafts.jsonl`: the 95 offline drafts redrafted with `openai/gpt-oss-20b`; now 204/205 are model drafts.
- README restructured: quick start first, numbered sections, own runs go to `my_output/` so the committed `output/` is not overwritten.
- `.gitignore` fixed (a broken `.env` line) and now also ignores `NOTES.md` and `my_output/`; `NOTES.md` removed from the repository.
- `output/decisions.csv`: decisions recorded in the review app.

## [1.0 – first tag] - 2026-12-07
### Added
- LLM drafter (`pipeline/drafter_llm.py`): OpenAI-compatible chat completions via env vars / .env, temperature 0, max_tokens 400, JSON mode with automatic fallback, timeout + 2 retries, stops calling after 3 failures in a row, per-application fallback to offline.
- Prompt marks applicant text as untrusted data inside `<application_data>` tags; one synthetic negation example.
- `python -m eval.model_info`: prints model, Ollama version, parameters, quantisation and times one draft.
- `python -m eval.run_eval [--offline] [--runs N]`: tag precision/recall/F1 (per tag and micro), text-based needs_review agreement, mismatched cases, run-to-run stability, mean/p50/p95 seconds per draft -> output/eval.md.
- Review app (`python -m app`): list with filters (status, area, tag, needs_review, text search), detail page with application, colour-coded rule checks, draft labelled "AI DRAFT – not a decision", decision form (book induction / more info / decline with required reason, reviewer name), append-only history in SQLite, `/export` -> decisions.csv.
- DESIGN.md and full README (setup, pipeline, app, eval, tests, local model, local-vs-hosted comparison, troubleshooting).
### Changed
- Optional `LLM_TIMEOUT`; a WARNING is printed when the 3-failure safeguard switches the LLM off (and at the end of the run).
- `output/` drafted with hosted `qwen/qwen3.8-27b` (Groq); local model results kept in `output/eval.md`.
- LLM client waits for `Retry-After` on HTTP 429; `.gitignore` covers all `.env.*` except `.env.example`.
- LLM prompt: tag definitions, "as few tags as possible", evidence first; allowed tags only in the system prompt.
- Rule-check details (which can contain ages) are no longer sent to the model; only area/check/result.

## [0.1] - 2026-12-07
### Added
- Project scaffolding: requirements, .gitignore, .env.example, NOTES.md (rules checklist and data quirks).
- Pipeline core: `python -m pipeline` CLI, loader (validation, rejected.csv, tolerant of wrong-typed fields), dedupe (superseded.csv; name+DOB, email fallback), CSV/JSONL writers, tests.
- Rule checks (rule_checks.csv): area_open, age (+guardian, stated-age conflict -> unclear), induction (12-month validity, Feb 29 clamp), availability (time-zone conversion, midnight wrap, >= 60 min overlap). All settings read from areas.json.
- Offline drafter (keyword rules with negation/"only" handling), allowed tag list, code-side review flags (prompt injection, non-English, health, hardship, questions, empty text), shared post-validation of drafts, drafts.jsonl written line by line, `--limit N`.
