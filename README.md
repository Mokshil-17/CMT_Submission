# Brasswork application review

AI drafts, a person decides. A pipeline checks makerspace applications against the rules and drafts a note for staff.

## Quick start (offline)
```
python -m venv venv
venv\Scripts\activate            # Windows  (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
python -m pipeline --input data --output output --offline
python -m pytest -q
```
Outputs in `output/`: `rejected.csv`, `superseded.csv`, `rule_checks.csv`, `drafts.jsonl`.
Add `--limit N` to draft only the first N applications.

Full documentation is added in later versions.
