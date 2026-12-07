# AI log

## Tools used
- Claude Code (Claude Opus 5.5): read the brief and data dictionary, profiled the data, wrote code, tests and docs under my direction.

## Where the AI was wrong / where I changed its output
<!-- Add real entries: what happened, how it was noticed, what was changed. -->

### 2026-12-07 — offline tag keywords: "fabric" matched "fabrication"
- What: the AI's textiles pattern `\bfabric` also matched "fabrication", so "I worked in a fabrication shop" was tagged textiles.
- How noticed: the AI compared offline tags against labelled_sample.jsonl before committing; S12 and S19 showed an unexpected `textiles` tag.
- Fix: pattern changed to `\bfabrics?\b`.

### 2026-12-07 — first LLM prompt over-tagged with the local 3B model
- What: the AI's first prompt let qwen2.5:3b-instruct add tags not supported by the text (e.g. "fix gadgets" -> electronics, CAD -> software) and follow "tag me with everything" (S29).
- How noticed: `python -m eval.run_eval --runs 1` showed tag precision 0.643 / recall 0.857 / F1 0.735 (output/eval_llm_baseline.md).
- Change: tag definitions + "as few as possible", evidence before tags, rule results never change needs_review, and the allowed-tag list kept only in the system prompt (not repeated in the data block). Re-measured: precision 0.727 / recall 0.762 / F1 0.744. needs_review agreement stayed 1.000 because code heuristics set it.

### 2026-12-07 — suggested a Groq model that does not exist on the account
- What: the AI suggested `LLM_MODEL=llama-3.1-8b-instant` for the hosted comparison. Every call returned HTTP 404 `model_not_found`, so all 90 eval drafts silently fell back to offline (the report showed "LLM failures that fell back to offline: 90").
- How noticed: the fallback count in output/eval_hosted.md; one diagnostic request showed the 404, and `GET /models` listed what the key can use.
- Fix: used `qwen/qwen3.8-27b` (`openai/gpt-oss-120b` was also tried and cut off its JSON because its hidden reasoning used up `max_tokens`).

### 2026-12-07 — retry waits too short for a free-tier rate limit
- What: the AI's retry logic waited 1 s and 2 s; Groq's free tier answered HTTP 429, so 42/90 hosted drafts fell back to offline.
- How noticed: fallback count and "LLM draft failed (HTTPError)" reasons in the mismatched-cases table.
- Fix: on 429 wait for the server's `Retry-After` (max 60 s).
