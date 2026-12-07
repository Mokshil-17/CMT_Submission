# Changelog

All notable changes to this project are documented here.

## [Unreleased]
### Added
- Project scaffolding: requirements, .gitignore, .env.example, NOTES.md (rules checklist and data quirks).
- Pipeline core: `python -m pipeline` CLI, loader (validation, rejected.csv, tolerant of wrong-typed fields), dedupe (superseded.csv; name+DOB, email fallback), CSV/JSONL writers, tests.
