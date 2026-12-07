"""Read applications.jsonl line by line and validate each line.

A line that cannot be used becomes a rejected row; the loader never raises.
"""
import json
import re

ID_PATTERN = re.compile(r'"application_id"\s*:\s*"([^"]*)"')


def is_blank(value):
    """True if value is missing, not a string, or only whitespace."""
    return not isinstance(value, str) or not value.strip()


def as_list(value):
    """Coerce a field that should be a list: None -> [], "A, B" -> ["A", "B"]."""
    if value is None:
        return []
    if isinstance(value, str):
        return [part.strip() for part in value.split(",") if part.strip()]
    if isinstance(value, list):
        return value
    return [value]


def as_dict(value):
    """Coerce a field that should be an object: anything else -> {}."""
    return value if isinstance(value, dict) else {}


def normalize(record):
    """Fix wrong-typed optional fields in place so later stages can trust types."""
    record["requested_areas"] = [str(a).strip() for a in as_list(record.get("requested_areas"))
                                 if a is not None and str(a).strip()]
    record["inductions"] = [i for i in as_list(record.get("inductions")) if isinstance(i, dict)]
    record["availability"] = as_dict(record.get("availability"))
    record["availability"]["windows"] = [w for w in as_list(record["availability"].get("windows"))
                                         if isinstance(w, dict)]
    record["guardian"] = record.get("guardian") if isinstance(record.get("guardian"), dict) else None
    applicant = record.get("applicant")
    if isinstance(applicant, dict):
        phone = applicant.get("phone")
        if isinstance(phone, int) and not isinstance(phone, bool):
            applicant["phone"] = str(phone)       # typed in as a number: still a way to call

    for field in ("experience", "project_idea"):
        if not isinstance(record.get(field), str):
            record[field] = ""
    return record


def validate(record):
    """Return a rejection reason for one parsed record, or None if it is usable."""
    if not isinstance(record, dict):
        return "line is not a JSON object"
    if is_blank(record.get("application_id")):
        return "missing or non-text application_id"
    applicant = record.get("applicant")
    if not isinstance(applicant, dict):
        return "missing applicant"
    if is_blank(applicant.get("name")):
        return "missing applicant name"
    if is_blank(applicant.get("email")) and is_blank(applicant.get("phone")):
        return "no contact details (email or phone)"
    areas = record.get("requested_areas")
    if not isinstance(areas, list) or not areas:
        return "no requested areas"
    return None


def guess_id(text):
    """Best-effort application_id from a line that is not valid JSON."""
    match = ID_PATTERN.search(text)
    return match.group(1) if match else ""


def load_applications(path):
    """Load and validate every line of a JSONL file.

    Returns (applications, rejected):
      applications: list of record dicts, each with an added "_line" (1-based).
      rejected: list of dicts {line_number, application_id, reason}.
    Blank lines are skipped.
    """
    applications, rejected = [], []
    seen_ids = {}
    with open(path, "rb") as f:
        raw_lines = f.read().split(b"\n")
    for line_number, raw in enumerate(raw_lines, start=1):
        if not raw.strip():
            continue
        try:
            text = raw.decode("utf-8-sig")          # -sig: a byte-order mark (Windows files) is dropped
        except UnicodeDecodeError:
            rejected.append(_reject(line_number, "", "line is not valid UTF-8"))
            continue
        try:
            record = json.loads(text)
        except json.JSONDecodeError as err:
            rejected.append(_reject(line_number, guess_id(text), f"invalid JSON: {err.msg}"))
            continue
        if isinstance(record, dict):
            normalize(record)
        reason = validate(record)
        app_id = record.get("application_id", "") if isinstance(record, dict) else ""
        if reason is None and app_id in seen_ids:
            reason = f"duplicate application_id (first seen on line {seen_ids[app_id]}; first wins)"
        if reason:
            rejected.append(_reject(line_number, app_id if isinstance(app_id, str) else "", reason))
            continue
        seen_ids[app_id] = line_number
        record["_line"] = line_number
        applications.append(record)
    return applications, rejected


def _reject(line_number, application_id, reason):
    """Build one rejected row."""
    return {"line_number": line_number, "application_id": application_id, "reason": reason}
