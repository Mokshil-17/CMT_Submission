# AI log

## Tools used
- Claude Code (Claude Opus 5.5): read the brief and data dictionary, profiled the data, wrote code, tests and docs under my direction.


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

### 2026-12-07 — full local run silently became mostly offline (timeout + safeguard)
- What: the AI started the full 205-application pipeline run on the local model (qwen2.5:3b-instruct, CPU only on an i7-1255U laptop) with a fixed 60 s timeout. As the laptop throttled under sustained load, one draft went from 10.8 s (19:10) to 59.8 s warm / 122.4 s cold (about 20:50). Three requests in a row timed out (ReadTimeout, up to 194 s with retries), the 3-failure safeguard switched the LLM off, and **161/205 drafts were offline** (44 llm). The only signal was a review reason inside each draft.
- How it was noticed: when I saw the counted drafts by `drafted_by` and saw the fallback reasons ("LLM draft failed (RuntimeError)" ×158, "ReadTimeout" ×3). `python -m eval.model_info` with the 60 s warm time, and Ollama `/api/ps` showed `size_vram: 0` (CPU only).
- Change (my decision): `output/` drafted with the hosted model `qwen/qwen3.8-27b` on Groq; the local model stays measured in `output/eval.md` (3 runs, 0 fallbacks). Added optional `LLM_TIMEOUT` and a loud WARNING when the safeguard trips (PR #8). The README documents the throttling and the 11–60 s range.

### 2026-12-07 — hosted run hit Groq's daily token limit
- What: the hosted output run (qwen/qwen3.8-27b on Groq) drafted 110 of 205 applications. Then Groq returned HTTP 429 "tokens per day (TPD): Limit 200000, Used 199237". The two hosted eval runs had already used most of the daily budget. The AI had not checked the per-day token limit before planning the run; it only looked at the per-minute limits.
- How it was noticed: progress lines slowed to 61–121 s per draft; the new WARNING printed when the safeguard tripped; one diagnostic request showed the 429 body naming the TPD limit.
- Decision (mine): commit `output/` as produced (110 llm + 95 offline, each fallback with a review reason) and state the counts in the README, rather than add new re-drafting code.

### 2026-12-07 — reasoning model returned no JSON
- What: redrafting the 95 offline drafts with `openai/gpt-oss-20b` failed at first: "Failed to validate JSON" (HTTP 400) or JSON that could not be parsed. The model spent the 400-token budget on hidden reasoning.
- How noticed: a 3-application test before touching `output/` fell back to offline 3/3; the raw response showed the error, and `reasoning_effort: "low"` returned complete JSON in 188 tokens.
- Change: optional `LLM_REASONING_EFFORT` (sent only when set) and `--redraft-offline`. Ran on a copy first, then replaced `output/drafts.jsonl`: 204/205 model drafts (110 qwen3.8-27b + 94 gpt-oss-20b), 1 offline (APP-48812 failed twice).

### 2026-12-07 — review said the v1.0 tag was on the wrong commit
- What: in a critical review of the project, the AI read `.git/refs/tags/v1.0` (`98622a9`), saw it differed from `main` (`2bcb54e`) and reported that v1.0 might not be the final version.
- How noticed: I asked it to check the tag. `git cat-file -t v1.0` printed `tag`: v1.0 is an annotated tag, `98622a9` is the tag object, and `v1.0^{commit}` was `2bcb54e`, both locally and on GitHub.
- Change: the claim was withdrawn. Lesson: resolve a tag with `^{commit}` before comparing it with a commit.

### 2026-12-07 — adding a new check to the committed drafts dropped a review reason
- What: to add the new "possible duplicate" reason to `output/drafts.jsonl` without a model, the AI ran `--offline --redraft-offline`. That kept the 204 model drafts but redrafted the one offline draft (APP-48812) offline, which removed its reason "LLM draft failed (HTTPError); offline draft used instead". The README relies on that reason.
- How noticed: the `git diff` of `output/drafts.jsonl` showed 3 changed lines where only 2 (the siblings) were expected; comparing APP-48812's `review_reasons` before and after showed the lost reason.
- Change: that line was restored from git, and the diff was checked again (only the expected drafts changed). For the later expired-induction and name/email checks, a script listed every changed draft with what was added and what was lost (nothing), and confirmed a fresh run gives APP-48812 no new reasons.
