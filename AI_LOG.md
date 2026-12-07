# AI log

## Tools used
- Claude Code (Claude Opus 5.5): read the brief and data dictionary, profiled the data, wrote code, tests and docs under my direction.

## Where the AI was wrong / where I changed its output
<!-- Add real entries: what happened, how it was noticed, what was changed. -->

### 2026-12-07 — offline tag keywords: "fabric" matched "fabrication"
- What: the AI's textiles pattern `\bfabric` also matched "fabrication", so "I worked in a fabrication shop" was tagged textiles.
- How noticed: the AI compared offline tags against labelled_sample.jsonl before committing; S12 and S19 showed an unexpected `textiles` tag.
- Fix: pattern changed to `\bfabrics?\b`.
