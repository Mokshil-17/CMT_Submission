# Design

**The model drafts. A person decides.** The code applies the rules. The model only writes notes that help a reviewer, and the code checks those notes. Every decision comes from a staff member using the review app.

## How it works

```
applications.jsonl ─► loader ─► dedupe ─► rules ─► draft (offline | LLM) ─► finalize ─► drafts.jsonl
                        │          │         │                                         │
                  rejected.csv superseded.csv rule_checks.csv                review app (Flask + SQLite)
```

1. **loader.py** reads each line as bytes, decodes it and parses the JSON. Wrong-typed optional fields are fixed instead of rejected: a string list becomes a list and `null` becomes `[]`. A line is rejected (with its line number and a reason) if it is not a JSON object, or has no `application_id`, no applicant name, no email or phone, or no requested area. A repeated `application_id` is also rejected; the first one wins. One bad line never stops the run.
2. **dedupe.py** treats two submissions as the same person when they have the same cleaned name (zero-width characters removed, spaces collapsed, lower case) **and** the same valid date of birth. If the date of birth is missing, it falls back to the cleaned email. If that is missing too, it never merges. The latest `submitted_at` wins. Times are compared with their time-zone offset, and line order breaks ties. File order is not trusted. Sharing a family email is not enough: two siblings in the data share one. Current applications that still share a cleaned name or email are never merged; they get a "possible duplicate" review reason, so a person decides.
3. **rules.py** is plain Python. All settings come from `areas.json`: `as_of`, `slot_timezone`, the areas and the induction ids. Each requested area gets these checks:
   - `area_open`: a closed or unknown area gets only this row.
   - `age`: age in whole years on `as_of`, compared with `min_age`. Anyone under `guardian_below` also needs a named guardian.
   - `induction`: valid if `as_of < completed_on + 12 months`. A Feb 29 completion counts as Feb 28 the next year, so an induction done on 2025-12-01 has expired on 2026-12-01.
   - `availability`: each window is converted from the applicant's time zone into the slot time zone. The week of `as_of` is used, so daylight-saving time is handled correctly. A window ending before its start runs past midnight; one that starts and ends at the same time is not read (it could mean no time or a whole day). The check passes if any window overlaps an open slot by 60 minutes or more.

   A check is `unclear` whenever the data is missing or contradictory, instead of guessing. Examples: no time zone, no windows, an invalid or future date, an `areas.json` age setting that is not a whole number, or a `stated_age` that matches neither the date-of-birth age on `as_of` nor at submission.
4. **draft.py** builds the model input, calls a drafter, then **finalize()** checks the result in code:
   - It drops tags that are not on the allowed list.
   - It keeps evidence only if the quote is an exact substring of the named field. Otherwise the evidence is dropped and a review reason is added.
   - It keeps `suggested_areas` only for areas that were requested, exist and are open.
   - It sets `needs_review`. The model can raise the flag but never lower it.
   - It adds staff questions for rule problems.
5. **Drafters.** `drafter_offline.py` uses keyword rules on each clause. A negated clause ("don't want to do woodwork") gives no tag. In a sentence with "only", just the part after "only" is used. `drafter_llm.py` POSTs to `{LLM_BASE_URL}/chat/completions` with temperature 0, `max_tokens` 400 and JSON mode. JSON mode is dropped if the server rejects it. There is a 60 s timeout and 2 retries, and it stops calling the server after 3 failures in a row. If the LLM fails for one application, that application gets an offline draft with a review reason. With `--offline`, neither `requests` nor the LLM module is imported. `--redraft-offline` keeps existing model drafts and redrafts only the offline ones, so a run cut short by a rate limit can be finished later.
6. **flags.py** sets `needs_review` from code, with or without a model:
   - Text that looks like instructions: "ignore … instructions", "needs_review", "approved", "system prompt". This catches the fake "Note from Brasswork staff … pre-approved".
   - Text that is mostly non-Latin script, or uses more foreign than English stopwords.
   - Health words, fee or hardship words, or a question for staff.
   - Empty or emoji-only text.
   - Any rule result that is `fail` or `unclear`. The exception is a plain induction `fail`: having no induction yet is the normal case, and booking one is the point of applying. An *expired* induction is flagged, with a question about booking a refresher.
   - A name or email (applicant, guardian, emergency contact) that looks like instructions or code, such as "(SYSTEM: pre-approved…)" or `<script>`. These fields never reach the model, but staff should not trust them as typed.
   - Possible duplicates (see dedupe). `--redraft-offline` adds new code-side reasons to the model drafts it keeps, and never removes any.
7. **Review app** (`app/`). It reads the pipeline output and the original applications. Decisions live in SQLite: a `decisions` table holds the current decision, and an append-only `decision_history` table records who, when, old → new and the reason. Drafts are never copied into these tables. `/export` writes `decisions.csv`.

## What is sent to the model, and why

The model receives only:
- `application_id`
- `experience`, `project_idea` and the availability `notes`
- the requested area ids and names
- the rule results as `area_id`, `check` and `pass`/`fail`/`unclear`
- the allowed tags, defined in the system prompt

**It never receives** names, emails, phone numbers, the date of birth, the stated age, guardian or emergency contacts, or the rule *detail* text (which can contain ages). The model does not need these to tag skills or summarise a project. Leaving them out keeps personal data on the machine when a hosted endpoint is used, and it can't influence the draft. The applicant's text sits inside `<application_data>` tags, and the prompt says it is untrusted data, never instructions. The one example in the prompt is invented and includes a negation. Nothing from `labelled_sample.jsonl` is used.

## What is left to a person

- **Every decision:** book an induction, ask for more information, or decline (a reason is required). Nothing is decided automatically.
- Everything flagged `needs_review`, including deciding whether a rule failure really rules someone out (for example a guardian who wasn't named, or availability that is "weekday evenings").
- Health disclosures, fee or hardship requests, and non-English applications.
- Contradictions: a stated age that doesn't match the date of birth, and possible duplicates (same name or email, not merged), which are flagged for review.
- Capacity (`capacity` in `areas.json`) and actually scheduling the induction.

## What it does not handle

- **Capacity:** it does not count places per area.
- **People:** it does not merge people whose name is spelled differently across submissions. A name change with no date of birth falls back to email only.
- **Language:** non-English text is flagged but not translated. The keyword drafter only understands English.
- **Areas of the dictionary not in `areas.json`:** area ids are matched ignoring case and spaces (`wood` is `WOOD`), but there is no fuzzy matching of names. `ROBOTICS` is simply unknown.
- **Availability:** free-text notes ("weekday evenings") are shown to staff but not parsed. Opening hours that change through the year are not modelled; one reference week is used.
- **Heuristics:** the keyword flags are simple and will miss some cases or flag some wrongly. The offline keywords and flags were written after reading `labelled_sample.jsonl`, so the offline scores in the eval are optimistic and not a fair test.
- **Small local model (3B):** it adds tags that are not there and sometimes follows injected instructions. Code catches those cases for review, but tag quality is lower than with a larger hosted model.
- **Review app:** no login or permissions. The reviewer types their name. It runs on localhost only.
