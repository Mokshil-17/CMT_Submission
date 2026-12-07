"""Offline drafter: keyword rules, no network. Returns the same raw shape as the LLM drafter.

Tagging works clause by clause:
  - a clause with a negation ("don't", "not", "never", ...) gives no tags;
  - in a sentence with "only", just the part from "only" onwards is used
    ("Software is my day job, so here I only want to weld" -> metalwork).
The clause that matched becomes the evidence quote, so it is always an exact substring.
"""
import re

TAG_PATTERNS = {
    "woodworking": r"\bwood|\bcarpent|\bshel(f|ves)\b|\bbookshel|\bfurniture|\bworkbench|\bchisel|\bjoinery",
    "electronics": r"\belectronic|\bsolder|\barduino|\bcircuit|(?-i:\bLEDs?\b)|\bsensors?\b|\bradios?\b"
                   r"|\bbatter(y|ies)\b|\braspberry pi|\bpcb",
    "3d_printing": r"\b3d\b|\bprint|\bcad\b|\bfilament",
    "laser_cutting": r"\blaser|\bengrav",
    "textiles": r"\bsew|\bknit|\bembroider|\bquilt|\bfabrics?\b|\btextile|\bpattern cutting|\bjacket"
                r"|\btote bags?|\bt-shirts?|\bcrochet|\bcloth",
    "metalwork": r"\bweld|\bmig\b|\btig\b|\bmetal|\bsteel|\bfabrication|\bforg(e|ing)\b|\bblacksmith",
    "software": r"\bpython|\bprogramm|\bcode\b|\bcoding|\bsoftware|\bscripts?\b|\bjavascript|\bdeveloper",
    "repair": r"\brepair|\bfix|\bbroken|\bmend|\bback to life",
}
NEGATION = re.compile(r"\b(don't|dont|do not|not|never|no|won't|without)\b", re.I)
TEXT_FIELDS = ["experience", "project_idea"]


def clauses(text):
    """Split text into clauses; each clause is an exact substring of text."""
    parts = []
    for sentence in re.findall(r"[^.!?]+[.!?]*", text):
        only = re.search(r"\bonly\b", sentence, re.I)
        if only:
            sentence = sentence[only.start():]
        for part in re.split(r"[,;]|\bbut\b", sentence):
            if part.strip():
                parts.append(part.strip())
    return parts


def find_tags(model_input):
    """Return (tags, evidence) from the free-text fields."""
    tags, evidence = [], []
    for field in TEXT_FIELDS:
        for clause in clauses(model_input.get(field, "")):
            if NEGATION.search(clause):
                continue
            for tag, pattern in TAG_PATTERNS.items():
                if tag not in tags and re.search(pattern, clause, re.I):
                    tags.append(tag)
                    quote = {"field": field, "quote": clause}
                    if quote not in evidence:
                        evidence.append(quote)
    return tags, evidence


def summarise(model_input, tags):
    """One or two plain sentences for the reviewer."""
    areas = ", ".join(a["name"] for a in model_input.get("requested_areas", [])) or "no listed area"
    skills = ", ".join(tags) if tags else "no clear skill area"
    project = model_input.get("project_idea", "").strip()
    project_text = f" Project: {project[:120]}" if project else " No project idea given."
    return f"Requests {areas}; text suggests {skills}.{project_text}"


def draft_offline(model_input):
    """Rule-based draft in the same raw shape the LLM is asked to return."""
    tags, evidence = find_tags(model_input)
    suggested = [{"area_id": a["area_id"], "reason": "requested by the applicant"}
                 for a in model_input.get("requested_areas", [])]
    return {"tags": tags, "summary": summarise(model_input, tags), "suggested_areas": suggested,
            "evidence": evidence, "questions_for_staff": [], "needs_review": False,
            "review_reasons": []}
