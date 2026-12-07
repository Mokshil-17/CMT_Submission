"""CLI: python -m pipeline --input DIR --output DIR [--offline] [--limit N] [--redraft-offline]"""
import argparse
import json
import os
import time

from pipeline.dedupe import dedupe, possible_duplicates
from pipeline.draft import add_code_checks, build_model_input, draft_application
from pipeline.flags import identity_flags
from pipeline.loader import load_applications
from pipeline.rules import canonical_area_ids, check_application, load_areas
from pipeline.writer import write_csv


def parse_args(argv=None):
    """Read command-line options."""
    parser = argparse.ArgumentParser(prog="python -m pipeline")
    parser.add_argument("--input", required=True, help="folder with applications.jsonl and areas.json")
    parser.add_argument("--output", required=True, help="folder to write results to")
    parser.add_argument("--offline", action="store_true", help="no network calls; rule-based drafts")
    parser.add_argument("--limit", type=int, default=None, help="dev: draft only the first N")
    parser.add_argument("--redraft-offline", action="store_true",
                        help="keep model drafts already in OUTPUT/drafts.jsonl; redraft only offline ones")
    return parser.parse_args(argv)


def make_llm(offline):
    """Return an LLM drafter, or None when offline. The LLM module is only imported online."""
    if offline:
        return None
    from pipeline.drafter_llm import LLMDrafter
    try:
        llm = LLMDrafter.from_env()
    except ValueError as err:
        print(f"warning: {err}; using offline drafts")
        return None
    print(f"drafting with {llm.model} at {llm.url} (timeout {llm.timeout:.0f} s)", flush=True)
    return llm


def read_model_drafts(path):
    """{application_id: draft} for drafts in an existing drafts.jsonl that a model made."""
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        drafts = [json.loads(line) for line in f if line.strip()]
    return {d["application_id"]: d for d in drafts if d.get("drafted_by") == "llm"}


def write_drafts(path, current, rules_by_app, config, llm, limit, keep=None, extra_reasons=None):
    """Draft each current application and write drafts.jsonl line by line.

    keep: drafts to reuse instead of drafting again (used by --redraft-offline); code-side
    review reasons and rule questions are still added to them.
    extra_reasons: {application_id: [review reasons]} from earlier stages.
    """
    keep, extra_reasons = keep or {}, extra_reasons or {}
    apps = current[:limit] if limit else current
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for number, app in enumerate(apps, start=1):
            extra = extra_reasons.get(app["application_id"], [])
            rows = rules_by_app.get(app["application_id"], [])
            if app["application_id"] in keep:
                kept = add_code_checks(keep[app["application_id"]], rows, extra)
                f.write(json.dumps(kept, ensure_ascii=False) + "\n")
                continue
            started = time.perf_counter()
            draft, _ = draft_application(build_model_input(app, rows, config), rows, config, llm,
                                         extra_reasons=extra)
            f.write(json.dumps(draft, ensure_ascii=False) + "\n")
            f.flush()
            if llm is not None:
                print(f"[{number}/{len(apps)}] {app['application_id']} "
                      f"{draft['drafted_by']} {time.perf_counter() - started:.1f}s", flush=True)
    return len(apps)


def main(argv=None):
    """Run every stage and write all output files."""
    args = parse_args(argv)
    os.makedirs(args.output, exist_ok=True)
    applications, rejected = load_applications(os.path.join(args.input, "applications.jsonl"))
    current, superseded = dedupe(applications)
    config = load_areas(os.path.join(args.input, "areas.json"))
    for app in current:
        app["requested_areas"] = canonical_area_ids(app["requested_areas"], config["areas"])
    code_reasons = possible_duplicates(current)
    for app in current:
        code_reasons.setdefault(app["application_id"], []).extend(identity_flags(app))
    rules_by_app = {app["application_id"]: check_application(app, config) for app in current}

    write_csv(os.path.join(args.output, "rejected.csv"),
              ["line_number", "application_id", "reason"], rejected)
    write_csv(os.path.join(args.output, "superseded.csv"),
              ["application_id", "replaced_by"], superseded)
    write_csv(os.path.join(args.output, "rule_checks.csv"),
              ["application_id", "area_id", "check", "result", "detail"],
              [row for rows in rules_by_app.values() for row in rows])
    llm = make_llm(args.offline)
    drafts_path = os.path.join(args.output, "drafts.jsonl")
    keep = read_model_drafts(drafts_path) if args.redraft_offline else {}
    if keep:
        print(f"keeping {len(keep)} existing model drafts; redrafting the rest")
    drafted = write_drafts(drafts_path, current, rules_by_app, config, llm, args.limit, keep,
                           code_reasons)
    print(f"loaded {len(applications)}, rejected {len(rejected)}, "
          f"superseded {len(superseded)}, current {len(current)}, drafted {drafted}")
    if llm is not None and llm.failures_in_a_row >= llm.max_failures_in_a_row:
        print("WARNING: the LLM was switched off during this run; see review_reasons in drafts.jsonl")


if __name__ == "__main__":
    main()
