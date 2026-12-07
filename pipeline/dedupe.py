"""Keep only each person's latest submission; earlier ones are superseded.

Same person = same cleaned name + same valid date of birth.
If the date of birth is missing/invalid we do not merge on name alone:
fall back to the cleaned email, and if that is empty too, never merge.
Latest = greatest submitted_at (time-zone aware), ties broken by later line.
"""
from datetime import date, datetime, timezone

from pipeline.text import clean

OLDEST = datetime.min.replace(tzinfo=timezone.utc)


def valid_dob(value):
    """Return the date of birth as an ISO string if it parses, else ''."""
    try:
        return date.fromisoformat(str(value).strip()).isoformat()
    except ValueError:
        return ""


def person_key(app):
    """Key used to spot repeat applicants (see module docstring)."""
    applicant = app["applicant"]
    dob = valid_dob(applicant.get("date_of_birth"))
    if dob:
        return ("name+dob", clean(applicant.get("name")).lower(), dob)
    email = clean(applicant.get("email")).replace(" ", "").lower()
    if email:
        return ("email", email)
    return ("unique", app["application_id"])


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


def possible_duplicates(current):
    """{application_id: [review reasons]} for current applications that share a cleaned
    name or email with another current one.

    The person key did not merge them (different or missing date of birth, or a family
    sharing one email), so we never merge here: a person decides if it is the same applicant.
    """
    groups = {}
    for app in current:
        applicant = app["applicant"]
        name = clean(applicant.get("name")).lower()
        email = clean(applicant.get("email")).replace(" ", "").lower()
        if name:
            groups.setdefault(("name", name), []).append(app["application_id"])
        if email:
            groups.setdefault(("email", email), []).append(app["application_id"])
    reasons = {}
    for (field, _), ids in groups.items():
        for app_id in ids if len(ids) > 1 else []:
            others = ", ".join(i for i in ids if i != app_id)
            reasons.setdefault(app_id, []).append(
                f"possible duplicate: same {field} as {others} (same person or family?)")
    return reasons
