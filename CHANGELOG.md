# Changelog

All notable changes to this project are documented here.

## [Unreleased]
### Added
- Project scaffolding: requirements, .gitignore, .env.example, NOTES.md (rules checklist and data quirks).
- Pipeline core: `python -m pipeline` CLI, loader (validation, rejected.csv, tolerant of wrong-typed fields), dedupe (superseded.csv; name+DOB, email fallback), CSV/JSONL writers, tests.
- Rule checks (rule_checks.csv): area_open, age (+guardian, stated-age conflict -> unclear), induction (12-month validity, Feb 29 clamp), availability (time-zone conversion, midnight wrap, >= 60 min overlap). All settings read from areas.json.
- Offline drafter (keyword rules with negation/"only" handling), allowed tag list, code-side review flags (prompt injection, non-English, health, hardship, questions, empty text), shared post-validation of drafts, drafts.jsonl written line by line, `--limit N`.
