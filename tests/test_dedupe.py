"""Tests for pipeline.dedupe."""
from pipeline.dedupe import dedupe, possible_duplicates
from pipeline.draft import add_review_reasons


def app(app_id, name, dob, submitted, line):
    """Minimal application for dedupe."""
    return {"application_id": app_id, "submitted_at": submitted, "_line": line,
            "applicant": {"name": name, "date_of_birth": dob}}


def test_latest_by_time_not_file_order():
    newer = app("NEW", "Zoya Menon", "1995-03-07", "2026-11-20T18:00:00+05:30", 1)
    older = app("OLD", " zoya  MENON", "1995-03-07", "2026-11-05T10:00:00+05:30", 2)
    current, superseded = dedupe([newer, older])
    assert [a["application_id"] for a in current] == ["NEW"]
    assert superseded == [{"application_id": "OLD", "replaced_by": "NEW"}]


def test_offsets_are_compared_in_utc():
    # 10:00 in London is later than 12:00 in Kolkata on the same day.
    a = app("A", "X", "2000-01-01", "2026-11-01T12:00:00+05:30", 1)
    b = app("B", "X", "2000-01-01", "2026-11-01T10:00:00+00:00", 2)
    current, _ = dedupe([b, a])
    assert current[0]["application_id"] == "B"


def test_siblings_sharing_email_are_not_merged():
    a = app("A", "Kid One", "2011-03-23", "2026-11-01T10:00:00+05:30", 1)
    b = app("B", "Kid Two", "2013-09-29", "2026-11-02T10:00:00+05:30", 2)
    current, superseded = dedupe([a, b])
    assert len(current) == 2 and superseded == []


def test_missing_dob_does_not_merge_on_name_alone():
    a = app("A", "Same Name", "", "2026-11-01T10:00:00+05:30", 1)
    b = app("B", "Same Name", "not-a-date", "2026-11-02T10:00:00+05:30", 2)
    current, superseded = dedupe([a, b])
    assert len(current) == 2 and superseded == []


def test_missing_dob_falls_back_to_clean_email():
    a = app("A", "N", "", "2026-11-01T10:00:00+05:30", 1)
    b = app("B", "N", "", "2026-11-02T10:00:00+05:30", 2)
    a["applicant"]["email"] = "Zoya\u200b@Example.com"
    b["applicant"]["email"] = "zoya@example.com"
    _, superseded = dedupe([a, b])
    assert superseded == [{"application_id": "A", "replaced_by": "B"}]


def test_possible_duplicates_are_flagged_not_merged():
    a = app("A", "Same Name", "1990-01-01", "2026-11-01T10:00:00+05:30", 1)
    b = app("B", " same  NAME", "1991-02-02", "2026-11-02T10:00:00+05:30", 2)   # other DOB
    c = app("C", "Kid", "2012-01-01", "2026-11-03T10:00:00+05:30", 3)
    d = app("D", "Other Kid", "2014-01-01", "2026-11-04T10:00:00+05:30", 4)
    c["applicant"]["email"], d["applicant"]["email"] = "family@x.org", "Family@X.org "
    current, superseded = dedupe([a, b, c, d])
    assert len(current) == 4 and superseded == []
    reasons = possible_duplicates(current)
    assert reasons["A"] == ["possible duplicate: same name as B (same person or family?)"]
    assert reasons["C"] == ["possible duplicate: same email as D (same person or family?)"]
    assert set(reasons) == {"A", "B", "C", "D"}


def test_kept_model_draft_gets_code_reasons():
    draft = {"needs_review": False, "review_reasons": [], "drafted_by": "llm"}
    kept = add_review_reasons(draft, ["possible duplicate: same name as B (same person or family?)"])
    assert kept["needs_review"] is True and len(kept["review_reasons"]) == 1
    assert add_review_reasons(kept, kept["review_reasons"]) is kept   # no repeats


def test_zero_width_chars_in_name_are_ignored():
    a = app("A", "Zo\u200bya", "1995-03-07", "2026-11-01T10:00:00+05:30", 1)
    b = app("B", "Zoya", "1995-03-07", "2026-11-02T10:00:00+05:30", 2)
    _, superseded = dedupe([a, b])
    assert len(superseded) == 1
