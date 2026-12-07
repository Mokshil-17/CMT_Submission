"""Tests for pipeline.rules."""
from datetime import date

from pipeline.rules import (add_months, canonical_area_ids, check_age, check_application,
                            check_availability, check_induction)

AS_OF = date(2026, 12, 1)
WOOD = {"area_id": "WOOD", "status": "open", "min_age": 16, "guardian_below": 18,
        "induction": "IND-WOOD", "open_slots": [["Tue", "18:00", "21:00"]]}
CONFIG = {"as_of": AS_OF, "slot_timezone": "Asia/Kolkata",
          "areas": {"WOOD": WOOD, "LASER": {**WOOD, "area_id": "LASER", "status": "closed"}}}


def app(**changes):
    """A valid adult application for WOOD, with overrides."""
    record = {"application_id": "APP-1", "submitted_at": "2026-11-20T10:00:00+05:30",
              "applicant": {"name": "A", "date_of_birth": "1990-01-01"}, "guardian": None,
              "requested_areas": ["WOOD"], "inductions": [],
              "availability": {"timezone": "Asia/Kolkata",
                               "windows": [{"day": "Tue", "from": "18:00", "to": "19:00"}]}}
    record.update(changes)
    return record


def test_closed_and_unknown_areas_get_only_area_open_row():
    rows = check_application(app(requested_areas=["LASER", "ROBOTICS", "WOOD"]), CONFIG)
    by_area = {}
    for r in rows:
        by_area.setdefault(r["area_id"], []).append((r["check"], r["result"]))
    assert by_area["LASER"] == [("area_open", "fail")]
    assert by_area["ROBOTICS"] == [("area_open", "fail")]
    assert [c for c, _ in by_area["WOOD"]] == ["area_open", "age", "induction", "availability"]


def test_area_ids_match_ignoring_case():
    assert canonical_area_ids(["wood", " Laser ", "WOOD", "robotics"], CONFIG["areas"]) == \
        ["WOOD", "LASER", "robotics"]


def test_age_rules():
    minor = {"name": "Kid", "date_of_birth": "2009-12-02"}            # 16 on as_of
    assert check_age(app(applicant=minor), WOOD, AS_OF)[0] == "fail"   # no guardian
    assert check_age(app(applicant=minor, guardian={"name": "Parent"}), WOOD, AS_OF)[0] == "pass"
    too_young = {"name": "Kid", "date_of_birth": "2010-12-02"}        # 15
    assert check_age(app(applicant=too_young, guardian={"name": "P"}), WOOD, AS_OF)[0] == "fail"
    liar = {"name": "Kid", "date_of_birth": "2011-04-07", "stated_age": 19}
    assert check_age(app(applicant=liar), WOOD, AS_OF)[0] == "unclear"
    assert check_age(app(applicant={"name": "X"}), WOOD, AS_OF)[0] == "unclear"


def test_induction_expires_on_anniversary():
    def result(done):
        return check_induction(app(inductions=[{"induction": "IND-WOOD", "completed_on": done}]),
                               WOOD, AS_OF)[0]
    assert result("2025-12-02") == "pass"     # valid until 2026-12-01 inclusive
    assert result("2025-12-01") == "fail"     # expired on as_of
    assert result("2026-12-05") == "unclear"  # completed in the future
    assert check_induction(app(), WOOD, AS_OF)[0] == "fail"


def test_feb_29_induction_expires_feb_28():
    assert add_months(date(2024, 2, 29), 12) == date(2025, 2, 28)
    leap = app(inductions=[{"induction": "IND-WOOD", "completed_on": "2024-02-29"}])
    assert check_induction(leap, WOOD, date(2025, 2, 27))[0] == "pass"
    assert check_induction(leap, WOOD, date(2025, 2, 28))[0] == "fail"


def test_availability_converts_time_zones():
    def result(tz, day, start, end):
        a = app(availability={"timezone": tz, "windows": [{"day": day, "from": start, "to": end}]})
        return check_availability(a, WOOD, AS_OF, "Asia/Kolkata")[0]
    assert result("Asia/Kolkata", "Tue", "18:00", "19:00") == "pass"   # exactly 60 min
    assert result("Asia/Kolkata", "Tue", "18:00", "18:59") == "fail"
    assert result("Asia/Dubai", "Tue", "18:00", "19:00") == "pass"     # 19:30-20:30 IST
    assert result("Asia/Dubai", "Tue", "19:00", "21:00") == "fail"     # 20:30-22:30 IST: 30 min
    assert result("Europe/London", "Tue", "12:30", "14:00") == "pass"  # 18:00-19:30 IST
    assert result("Asia/Singapore", "Tue", "21:00", "00:00") == "pass" # 18:30-21:30 IST


def test_bad_age_settings_are_unclear_not_pass():
    adult = app()
    assert check_age(adult, {**WOOD, "min_age": "sixteen"}, AS_OF)[0] == "unclear"
    assert check_age(adult, {**WOOD, "guardian_below": [18]}, AS_OF)[0] == "unclear"
    assert check_age(adult, {**WOOD, "min_age": True}, AS_OF)[0] == "unclear"
    child = app(applicant={"name": "Kid", "date_of_birth": "2012-01-01"})   # 14
    assert check_age(child, {**WOOD, "min_age": "16"}, AS_OF)[0] == "fail"  # digits are read
    assert check_age(child, {**WOOD, "min_age": 16.0}, AS_OF)[0] == "fail"
    no_rule = {k: v for k, v in WOOD.items() if k not in ("min_age", "guardian_below")}
    assert check_age(child, no_rule, AS_OF)[0] == "pass"                     # missing: no rule


def test_window_with_same_start_and_end_is_unclear_not_pass():
    def result(windows, area=WOOD):
        a = app(availability={"timezone": "Asia/Kolkata", "windows": windows})
        return check_availability(a, area, AS_OF, "Asia/Kolkata")[0]
    same = {"day": "Tue", "from": "18:00", "to": "18:00"}
    assert result([same]) == "unclear"
    assert result([same, {"day": "Tue", "from": "18:00", "to": "19:00"}]) == "pass"
    assert result([{"day": "Tue", "from": "18:00", "to": "19:00"}],
                  {**WOOD, "open_slots": [["Tue", "18:00", "18:00"]]}) == "unclear"


def test_availability_unclear_when_data_missing():
    no_tz = app(availability={"timezone": None, "windows": [{"day": "Tue", "from": "18:00",
                                                             "to": "21:00"}]})
    no_windows = app(availability={"timezone": "Asia/Kolkata", "windows": [], "notes": "evenings"})
    assert check_availability(no_tz, WOOD, AS_OF, "Asia/Kolkata")[0] == "unclear"
    assert check_availability(no_windows, WOOD, AS_OF, "Asia/Kolkata")[0] == "unclear"
