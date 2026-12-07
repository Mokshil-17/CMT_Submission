"""Rule checks done in plain Python (never by the model).

For each requested area: area_open, then age, induction, availability.
A closed or unknown area only gets its area_open row.
Each check returns (result, detail) where result is pass, fail or unclear.
'unclear' means the data is missing or contradictory: we never guess.
Everything (as_of date, slot time zone, areas, induction ids) comes from areas.json.
"""
import json
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

PASS, FAIL, UNCLEAR = "pass", "fail", "unclear"
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
WEEK_MINUTES = 7 * 24 * 60
MIN_OVERLAP_MINUTES = 60


# ---------- loading ----------

def load_areas(path):
    """Read areas.json into {as_of: date, slot_timezone: str, areas: {area_id: area}}."""
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    as_of = parse_date(raw.get("as_of"))
    if as_of is None:
        as_of = date.today()
        print(f"warning: areas.json has no valid as_of; using today ({as_of})")
    areas = {a["area_id"]: a for a in raw.get("areas", []) if isinstance(a, dict) and a.get("area_id")}
    return {"as_of": as_of, "slot_timezone": raw.get("slot_timezone") or "UTC", "areas": areas}


def canonical_area_ids(area_ids, areas):
    """Match requested area ids to areas.json ignoring case and spaces ("wood" -> "WOOD").
    Unknown ids are kept as typed (they fail area_open); repeats are dropped."""
    by_key = {area_id.strip().casefold(): area_id for area_id in areas}
    out = []
    for area_id in area_ids:
        canonical = by_key.get(area_id.strip().casefold(), area_id)
        if canonical not in out:
            out.append(canonical)
    return out


def parse_date(value):
    """Parse YYYY-MM-DD; return None if missing or invalid."""
    try:
        return date.fromisoformat(str(value).strip())
    except ValueError:
        return None


# ---------- area_open ----------

def check_area_open(area_id, area):
    """pass if the area exists and its status is open."""
    if area is None:
        return FAIL, f"unknown area '{area_id}'"
    if area.get("status") != "open":
        until = f" until {area['closed_until']}" if area.get("closed_until") else ""
        note = f": {area['note']}" if area.get("note") else ""
        return FAIL, f"area is {area.get('status', 'not open')}{until}{note}"
    return PASS, "area is open"


# ---------- age ----------

def age_on(dob, day):
    """Whole years between dob and day."""
    return day.year - dob.year - ((day.month, day.day) < (dob.month, dob.day))


def has_named_guardian(app):
    """True if the application names a guardian."""
    guardian = app.get("guardian")
    return isinstance(guardian, dict) and str(guardian.get("name") or "").strip() != ""


def stated_age_conflicts(app, dob, age):
    """True if stated_age matches neither age on as_of nor age when submitted."""
    stated = app["applicant"].get("stated_age")
    if stated is None or stated == "":
        return False
    try:
        stated = int(stated)
    except (TypeError, ValueError):
        return True
    allowed = {age}
    try:
        submitted = datetime.fromisoformat(app.get("submitted_at", "")).date()
        allowed.add(age_on(dob, submitted))
    except (TypeError, ValueError):
        pass
    return stated not in allowed


def area_whole_number(area, key):
    """Read a whole-number setting of an area. Returns (value, error).

    Missing or null: (None, None), the rule does not apply.
    A whole number, or text of digits such as "16": (int, None).
    Anything else: (None, message), so the check is unclear instead of silently passing.
    """
    value = area.get(key)
    if value is None:
        return None, None
    if isinstance(value, int) and not isinstance(value, bool):
        return value, None
    if isinstance(value, float) and value.is_integer():
        return int(value), None
    if isinstance(value, str) and value.strip().isdigit():
        return int(value.strip()), None
    return None, f"areas.json {key} is not a whole number: {value!r}"


def check_age(app, area, as_of):
    """Age (from date_of_birth on as_of) against min_age and guardian_below."""
    min_age, min_age_error = area_whole_number(area, "min_age")
    guardian_below, guardian_error = area_whole_number(area, "guardian_below")
    if min_age_error or guardian_error:
        return UNCLEAR, min_age_error or guardian_error
    dob = parse_date(app["applicant"].get("date_of_birth"))
    if dob is None or dob > as_of:
        return UNCLEAR, "date of birth missing or invalid"
    age = age_on(dob, as_of)
    if stated_age_conflicts(app, dob, age):
        return UNCLEAR, (f"stated age {app['applicant'].get('stated_age')} does not match "
                         f"date of birth (age {age})")
    if min_age is not None and age < min_age:
        return FAIL, f"age {age} is below minimum {min_age}"
    if guardian_below is not None and age < guardian_below:
        if not has_named_guardian(app):
            return FAIL, f"age {age} needs a named guardian (under {guardian_below})"
        return PASS, f"age {age}, guardian named"
    return PASS, f"age {age}"


# ---------- induction ----------

def add_months(day, months):
    """Add months to a date, clamping to the month's last day (Feb 29 -> Feb 28)."""
    month_index = day.month - 1 + months
    year, month = day.year + month_index // 12, month_index % 12 + 1
    for d in (day.day, 30, 29, 28):
        try:
            return date(year, month, min(day.day, d))
        except ValueError:
            continue


def check_induction(app, area, as_of):
    """pass if a matching induction was completed less than 12 months before as_of."""
    needed = area.get("induction")
    if not needed:
        return PASS, "no induction required"
    matches = [i for i in app.get("inductions", []) if i.get("induction") == needed]
    if not matches:
        return FAIL, f"no {needed} on record"
    unclear, latest_expiry = False, None
    for entry in matches:
        done = parse_date(entry.get("completed_on"))
        if done is None or done > as_of:
            unclear = True
            continue
        expiry = add_months(done, 12)
        if as_of < expiry:
            return PASS, f"{needed} completed {done}, valid until {expiry - timedelta(days=1)}"
        latest_expiry = max(latest_expiry or expiry, expiry)
    if unclear:
        return UNCLEAR, f"{needed} has a missing, invalid or future completion date"
    return FAIL, f"{needed} expired on {latest_expiry}"


# ---------- availability ----------

def parse_minutes(text):
    """'HH:MM' -> minutes after midnight (24:00 allowed). Raises ValueError."""
    hours, minutes = str(text).split(":")
    hours, minutes = int(hours), int(minutes)
    if not (0 <= hours <= 24 and 0 <= minutes < 60) or (hours == 24 and minutes):
        raise ValueError(text)
    return hours * 60 + minutes


def to_week_minutes(day, start, end, tz, week_start, slot_tz):
    """Convert one weekly slot in tz to (start, end) minutes from week_start in slot_tz.

    end < start means the slot runs past midnight into the next day.
    end == start raises ValueError: it could mean no time or a whole day, so we do not guess.
    """
    if day not in DAYS:
        raise ValueError(f"bad day {day!r}")
    start_min, end_min = parse_minutes(start), parse_minutes(end)
    if end_min == start_min:
        raise ValueError(f"slot starts and ends at {start}")
    if end_min < start_min:
        end_min += 24 * 60
    midnight = datetime.combine(week_start + timedelta(days=DAYS.index(day)),
                                datetime.min.time(), tzinfo=tz)
    origin = datetime.combine(week_start, datetime.min.time(), tzinfo=slot_tz)

    def convert(minutes):
        moment = (midnight + timedelta(minutes=minutes)).astimezone(slot_tz)
        return (moment - origin).total_seconds() / 60

    return convert(start_min), convert(end_min)


def overlap(a, b):
    """Minutes two (start, end) ranges overlap, allowing week wrap-around."""
    best = 0
    for shift in (-WEEK_MINUTES, 0, WEEK_MINUTES):
        best = max(best, min(a[1], b[1] + shift) - max(a[0], b[0] + shift))
    return best


def check_availability(app, area, as_of, slot_timezone):
    """pass if any applicant window overlaps any open slot by >= 60 minutes."""
    availability = app.get("availability", {})
    windows = availability.get("windows", [])
    notes = str(availability.get("notes") or "").strip()
    note_text = f" (notes: '{notes}')" if notes else ""
    if not windows:
        return UNCLEAR, "no availability windows given" + note_text
    try:
        applicant_tz = ZoneInfo(str(availability.get("timezone")))
        slot_tz = ZoneInfo(slot_timezone)
    except (ZoneInfoNotFoundError, ValueError):
        return UNCLEAR, f"time zone missing or unknown: {availability.get('timezone')}" + note_text
    week_start = as_of - timedelta(days=as_of.weekday())
    try:
        slots = [to_week_minutes(d, s, e, slot_tz, week_start, slot_tz)
                 for d, s, e in area.get("open_slots", [])]
    except (ValueError, TypeError):
        return UNCLEAR, "area open_slots in areas.json could not be read"
    best, bad_windows = 0, 0
    for w in windows:
        try:
            window = to_week_minutes(w.get("day"), w.get("from"), w.get("to"),
                                     applicant_tz, week_start, slot_tz)
        except (ValueError, TypeError, AttributeError):
            bad_windows += 1
            continue
        for slot in slots:
            best = max(best, overlap(window, slot))
    if best >= MIN_OVERLAP_MINUTES:
        return PASS, f"overlaps an open slot by {best:.0f} min"
    if bad_windows:
        return UNCLEAR, f"{bad_windows} window(s) could not be read; best overlap {best:.0f} min"
    return FAIL, f"best overlap with open slots is {best:.0f} min (need {MIN_OVERLAP_MINUTES})"


# ---------- all checks ----------

def check_application(app, config):
    """Return rule_checks rows for every requested area of one application."""
    rows = []
    for area_id in app.get("requested_areas", []):
        area = config["areas"].get(area_id)
        results = [("area_open", check_area_open(area_id, area))]
        if results[0][1][0] == PASS:
            results += [
                ("age", check_age(app, area, config["as_of"])),
                ("induction", check_induction(app, area, config["as_of"])),
                ("availability", check_availability(app, area, config["as_of"],
                                                    config["slot_timezone"])),
            ]
        for check, (result, detail) in results:
            rows.append({"application_id": app["application_id"], "area_id": area_id,
                         "check": check, "result": result, "detail": detail})
    return rows
