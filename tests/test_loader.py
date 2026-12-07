"""Tests for pipeline.loader."""
import json

from pipeline.loader import load_applications


def good(app_id="APP-1", **changes):
    """A minimal valid application, with optional field overrides."""
    record = {"application_id": app_id,
              "applicant": {"name": "A Person", "email": "a@example.com", "phone": ""},
              "requested_areas": ["WOOD"]}
    record.update(changes)
    return json.dumps(record)


def load(tmp_path, lines):
    """Write lines to a temp file and load it."""
    path = tmp_path / "applications.jsonl"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return load_applications(path)


def test_valid_line_loads_with_line_number(tmp_path):
    apps, rejected = load(tmp_path, [good()])
    assert rejected == []
    assert apps[0]["_line"] == 1


def test_bad_lines_are_rejected_not_raised(tmp_path):
    lines = [
        '{"application_id": "APP-9", "applicant": {',        # truncated JSON
        good("APP-2", applicant={"name": "B", "email": "", "phone": " "}),
        good("APP-3", requested_areas=[]),
        good("APP-4", applicant={"name": "  ", "email": "x@y.z"}),
        "[1, 2]",
        "",                                                   # blank: skipped
        good("APP-5"),
    ]
    apps, rejected = load(tmp_path, lines)
    assert [a["application_id"] for a in apps] == ["APP-5"]
    assert [r["line_number"] for r in rejected] == [1, 2, 3, 4, 5]
    assert rejected[0]["application_id"] == "APP-9"
    assert "invalid JSON" in rejected[0]["reason"]
    assert "contact" in rejected[1]["reason"]


def test_repeated_application_id_is_rejected(tmp_path):
    apps, rejected = load(tmp_path, [good("APP-1"), good("APP-1")])
    assert len(apps) == 1
    assert rejected[0]["line_number"] == 2
    assert "first seen on line 1" in rejected[0]["reason"]


def test_byte_order_mark_does_not_reject_first_line(tmp_path):
    path = tmp_path / "applications.jsonl"
    path.write_bytes(b"\xef\xbb\xbf" + good("APP-1").encode() + b"\n" + good("APP-2").encode() + b"\n")
    apps, rejected = load_applications(path)
    assert rejected == []
    assert [a["application_id"] for a in apps] == ["APP-1", "APP-2"]


def test_phone_typed_as_number_counts_as_contact(tmp_path):
    lines = [good("APP-1", applicant={"name": "A", "email": None, "phone": 7000123456}),
             good("APP-2", applicant={"name": "B", "email": None, "phone": True})]
    apps, rejected = load(tmp_path, lines)
    assert [a["application_id"] for a in apps] == ["APP-1"]
    assert apps[0]["applicant"]["phone"] == "7000123456"
    assert "contact" in rejected[0]["reason"]


def test_wrong_typed_fields_are_tolerated(tmp_path):
    line = good("APP-1", requested_areas="WOOD, ELEC", inductions=None,
                availability="weekends", experience=None)
    apps, rejected = load(tmp_path, [line])
    assert rejected == []
    assert apps[0]["requested_areas"] == ["WOOD", "ELEC"]
    assert apps[0]["inductions"] == [] and apps[0]["experience"] == ""
    assert apps[0]["availability"] == {"windows": []}
