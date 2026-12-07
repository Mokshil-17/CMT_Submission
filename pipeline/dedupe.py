"""Keep only each person's latest submission; earlier ones are superseded.

Same person = same normalised name + same date of birth (decision in NOTES.md).
Latest = greatest submitted_at (time-zone aware), ties broken by later line.
"""
from datetime import datetime, timezone

OLDEST = datetime.min.replace(tzinfo=timezone.utc)


def person_key(app):
    """Normalised (name, date_of_birth) used to spot repeat applicants."""
    applicant = app["applicant"]
    name = " ".join(str(applicant.get("name", "")).split()).lower()
    return name, str(applicant.get("date_of_birth", "")).strip()


def submitted_time(app):
    """Parse submitted_at; unparseable or naive values sort as oldest."""
    try:
        value = datetime.fromisoformat(app.get("submitted_at", ""))
    except (TypeError, ValueError):
        return OLDEST
    return value if value.tzinfo else OLDEST


def dedupe(applications):
    """Split applications into (current, superseded_rows).

    superseded_rows: list of {application_id, replaced_by}.
    current keeps the original file order.
    """
    groups = {}
    for app in applications:
        groups.setdefault(person_key(app), []).append(app)
    latest_ids, superseded = set(), []
    for apps in groups.values():
        apps = sorted(apps, key=lambda a: (submitted_time(a), a["_line"]))
        latest = apps[-1]
        latest_ids.add(latest["application_id"])
        for old in apps[:-1]:
            superseded.append({"application_id": old["application_id"],
                               "replaced_by": latest["application_id"]})
    current = [a for a in applications if a["application_id"] in latest_ids]
    return current, superseded
