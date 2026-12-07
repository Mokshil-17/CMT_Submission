"""Turn one application into a checked draft.

1. build_model_input(): the ONLY data a drafter sees (no names, contacts, DOB).
2. A drafter (offline rules or the LLM) returns a raw draft.
3. finalize(): code checks the raw draft and sets needs_review. The model can
   raise needs_review but can never lower what the code requires.
"""
from pipeline.drafter_offline import TEXT_FIELDS, draft_offline
from pipeline.flags import induction_expired, rule_flags, text_flags
from pipeline.tags import ALLOWED_TAGS, clean_tags, tags_for_area

RULE_QUESTIONS = {
    ("age", "fail"): "Age rule not met for {area}: check age/guardian before booking.",
    ("age", "unclear"): "Confirm the applicant's date of birth/age for {area}.",
    ("availability", "fail"): "No 60-minute overlap with {area} opening hours: ask for other times.",
    ("availability", "unclear"): "Ask for availability windows and time zone for {area}.",
    ("induction", "unclear"): "Check the induction record for {area}.",
    ("area_open", "fail"): "{area} is closed or unknown: tell the applicant.",
}


def rule_questions(rule_rows):
    """Questions for staff from rule problems (fixed templates, no model)."""
    questions = []
    for row in rule_rows:
        if induction_expired(row):
            template = "The {area} induction on record has expired: book a refresher induction."
        else:
            template = RULE_QUESTIONS.get((row["check"], row["result"]))
        if template:
            questions.append(template.format(area=row["area_id"]))
    return questions


def build_model_input(app, rule_rows, config):
    """Minimal, non-personal input for drafting."""
    areas = config["areas"]
    return {
        "application_id": app["application_id"],
        "experience": app.get("experience", ""),
        "project_idea": app.get("project_idea", ""),
        "availability_notes": str(app.get("availability", {}).get("notes") or ""),
        "requested_areas": [{"area_id": a, "name": areas.get(a, {}).get("name", "unknown area")}
                            for a in app.get("requested_areas", [])],
        "allowed_tags": ALLOWED_TAGS,
        "rule_results": [{k: r[k] for k in ("area_id", "check", "result")} for r in rule_rows],
    }


def unique(items):
    """Remove duplicates, keep order."""
    seen, out = set(), []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def check_evidence(raw_evidence, model_input):
    """Keep evidence whose quote is an exact substring of its field. Returns (kept, reasons)."""
    kept, reasons = [], []
    for item in raw_evidence if isinstance(raw_evidence, list) else []:
        field = item.get("field") if isinstance(item, dict) else None
        quote = item.get("quote") if isinstance(item, dict) else None
        if field in TEXT_FIELDS and isinstance(quote, str) and quote.strip() \
                and quote in model_input.get(field, ""):
            kept.append({"field": field, "quote": quote})
        else:
            reasons.append(f"dropped evidence not found word-for-word in '{field}'")
    return kept, reasons


def check_suggested_areas(raw_areas, model_input, config, tags):
    """Keep suggestions only for requested areas that exist and are open."""
    requested = {a["area_id"] for a in model_input["requested_areas"]}
    kept, seen = [], set()
    for item in raw_areas if isinstance(raw_areas, list) else []:
        area_id = item.get("area_id") if isinstance(item, dict) else None
        area = config["areas"].get(area_id)
        if area_id in requested and area_id not in seen and area and area.get("status") == "open":
            seen.add(area_id)
            reason = str(item.get("reason") or "").strip()
            matching = tags_for_area(area.get("name", ""), tags)
            if not reason or reason == "requested by the applicant":
                reason = (f"requested; text mentions {', '.join(matching)}" if matching
                          else "requested by the applicant")
            kept.append({"area_id": area_id, "reason": reason})
    return kept


def finalize(raw, model_input, rule_rows, config, drafted_by, model, extra_reasons=()):
    """Validate a raw draft. Returns (draft, text_needs_review).

    text_needs_review covers only text/drafting problems (used by eval);
    draft["needs_review"] also includes rule-check problems.
    """
    tags = clean_tags(raw.get("tags"))
    evidence, evidence_reasons = check_evidence(raw.get("evidence"), model_input)
    model_reasons = [str(r) for r in raw.get("review_reasons") or [] if str(r).strip()] \
        if raw.get("needs_review") is True else []
    text_reasons = unique(list(extra_reasons) + text_flags(
        [model_input["experience"], model_input["project_idea"], model_input["availability_notes"]])
        + evidence_reasons + model_reasons)
    rule_reasons = rule_flags(rule_rows)
    questions = [str(q) for q in raw.get("questions_for_staff") or [] if str(q).strip()]
    questions += rule_questions(rule_rows)
    summary = str(raw.get("summary") or "").strip() or "No summary drafted."
    draft = {
        "application_id": model_input["application_id"],
        "tags": tags,
        "summary": summary,
        "suggested_areas": check_suggested_areas(raw.get("suggested_areas"), model_input, config, tags),
        "evidence": evidence,
        "questions_for_staff": unique(questions),
        "needs_review": bool(text_reasons or rule_reasons),
        "review_reasons": text_reasons + rule_reasons,
        "drafted_by": drafted_by,
        "model": model,
    }
    return draft, bool(text_reasons)


def add_code_checks(draft, rule_rows, extra_reasons=()):
    """Add code-side review reasons and staff questions to a draft kept by --redraft-offline,
    so a model draft made before a check existed still gets it. Never removes anything."""
    old_reasons = draft.get("review_reasons", [])
    old_questions = draft.get("questions_for_staff", [])
    new_reasons = [r for r in unique(list(extra_reasons) + rule_flags(rule_rows))
                   if r not in old_reasons]
    new_questions = [q for q in rule_questions(rule_rows) if q not in old_questions]
    if not new_reasons and not new_questions:
        return draft
    return {**draft, "needs_review": bool(draft.get("needs_review") or new_reasons),
            "review_reasons": old_reasons + new_reasons,
            "questions_for_staff": old_questions + new_questions}


def draft_application(model_input, rule_rows, config, llm=None, extra_reasons=()):
    """Draft one application. llm: None (offline) or an object with .draft(model_input) -> raw
    and .model. If the LLM fails, fall back to offline for this application.
    extra_reasons: code-side review reasons from earlier stages (e.g. possible duplicates)."""
    extra_reasons = list(extra_reasons)
    if llm is None:
        return finalize(draft_offline(model_input), model_input, rule_rows, config, "offline", "",
                        extra_reasons=extra_reasons)
    try:
        raw = llm.draft(model_input)
        return finalize(raw, model_input, rule_rows, config, "llm", llm.model,
                        extra_reasons=extra_reasons)
    except Exception as err:  # any LLM/JSON problem: never crash, fall back
        reason = f"LLM draft failed ({type(err).__name__}); offline draft used instead"
        return finalize(draft_offline(model_input), model_input, rule_rows, config,
                        "offline", "", extra_reasons=[reason] + extra_reasons)
