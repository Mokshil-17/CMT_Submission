"""Measure the drafting step on labelled_sample.jsonl and write a Markdown report.

Usage:
  python -m eval.run_eval --offline                 # keyword drafter
  python -m eval.run_eval --runs 3                  # LLM from LLM_* env vars / .env
  python -m eval.run_eval --output output/eval_hosted.md
Every number in the report is computed here.

The labelled sample has only free text (no ages, areas or availability), so drafts get
no rule checks and we compare only the TEXT-based needs_review flag with the staff label.
"""
import argparse
import json
import os
import statistics
import time
from datetime import datetime

from pipeline.draft import draft_application
from pipeline.tags import ALLOWED_TAGS


def parse_args(argv=None):
    """Command-line options."""
    parser = argparse.ArgumentParser(prog="python -m eval.run_eval")
    parser.add_argument("--input", default="data/labelled_sample.jsonl")
    parser.add_argument("--output", default="output/eval.md")
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--limit", type=int, default=None, help="dev: only the first N samples")
    return parser.parse_args(argv)


def load_samples(path, limit=None):
    """Read the labelled samples."""
    with open(path, encoding="utf-8") as f:
        samples = [json.loads(line) for line in f if line.strip()]
    return samples[:limit] if limit else samples


def model_input_for(sample):
    """Same shape the pipeline sends, built from a labelled sample."""
    return {"application_id": sample["sample_id"], "experience": sample.get("experience", ""),
            "project_idea": sample.get("project_idea", ""), "availability_notes": "",
            "requested_areas": [], "allowed_tags": ALLOWED_TAGS, "rule_results": []}


def run_once(samples, llm):
    """Draft every sample once. Returns a list of result dicts."""
    results = []
    for sample in samples:
        started = time.perf_counter()
        draft, text_flag = draft_application(model_input_for(sample), [], {"areas": {}}, llm)
        results.append({"sample_id": sample["sample_id"], "tags": set(draft["tags"]),
                        "needs_review": text_flag, "reasons": draft["review_reasons"],
                        "drafted_by": draft["drafted_by"],
                        "seconds": time.perf_counter() - started})
    return results


def prf(tp, fp, fn):
    """Precision, recall, F1 (0 when undefined)."""
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return precision, recall, f1


def tag_scores(samples, runs):
    """Per-tag and overall (micro) precision/recall/F1, pooled over all runs."""
    counts = {tag: [0, 0, 0] for tag in ALLOWED_TAGS}   # tp, fp, fn
    for results in runs:
        for sample, result in zip(samples, results):
            expected = set(sample["expected_tags"])
            for tag in ALLOWED_TAGS:
                got, want = tag in result["tags"], tag in expected
                counts[tag][0] += got and want
                counts[tag][1] += got and not want
                counts[tag][2] += want and not got
    per_tag = {tag: (*prf(*c), c[0] + c[2]) for tag, c in counts.items()}
    total = [sum(c[i] for c in counts.values()) for i in range(3)]
    return per_tag, prf(*total)


def review_scores(samples, runs):
    """needs_review confusion counts pooled over runs: (tp, fp, fn, tn)."""
    tp = fp = fn = tn = 0
    for results in runs:
        for sample, result in zip(samples, results):
            want, got = sample["expected_needs_review"], result["needs_review"]
            tp += got and want
            fp += got and not want
            fn += want and not got
            tn += not got and not want
    return tp, fp, fn, tn


def jaccard(a, b):
    """Similarity of two tag sets (1.0 when both are empty)."""
    return len(a & b) / len(a | b) if a | b else 1.0


def stability(runs):
    """Run-to-run agreement: identical tag sets, identical flags, mean pairwise Jaccard."""
    n = len(runs[0])
    same_tags = sum(all(r[i]["tags"] == runs[0][i]["tags"] for r in runs) for i in range(n))
    same_flag = sum(all(r[i]["needs_review"] == runs[0][i]["needs_review"] for r in runs)
                    for i in range(n))
    pairs = [jaccard(runs[a][i]["tags"], runs[b][i]["tags"])
             for i in range(n) for a in range(len(runs)) for b in range(a + 1, len(runs))]
    return same_tags, same_flag, (statistics.mean(pairs) if pairs else 1.0)


def percentile(values, pct):
    """Nearest-rank percentile."""
    ordered = sorted(values)
    rank = max(1, -(-pct * len(ordered) // 100))
    return ordered[int(rank) - 1]


def report(samples, runs, model_name, args):
    """Build the Markdown report."""
    per_tag, (p, r, f1) = tag_scores(samples, runs)
    tp, fp, fn, tn = review_scores(samples, runs)
    same_tags, same_flag, mean_jaccard = stability(runs)
    seconds = [res["seconds"] for results in runs for res in results]
    fallbacks = sum(res["drafted_by"] == "offline" for results in runs for res in results) \
        if not args.offline else 0
    n, total = len(samples), len(samples) * len(runs)
    lines = [
        "# Drafting evaluation", "",
        f"- Model: **{model_name}**",
        f"- Data: `{args.input}` ({n} samples), runs: {len(runs)}, drafts: {total}",
        f"- Generated: {datetime.now().isoformat(timespec='seconds')}",
        f"- LLM failures that fell back to offline: {fallbacks}", "",
        "needs_review here is the **text-based** flag only (code heuristics + model). The sample "
        "has no ages, areas or availability, so rule-based review reasons cannot apply.", "",
        "## Summary", "",
        "| Metric | Value |", "|---|---|",
        f"| Tag precision (micro) | {p:.3f} |", f"| Tag recall (micro) | {r:.3f} |",
        f"| Tag F1 (micro) | {f1:.3f} |",
        f"| needs_review agreement | {(tp + tn) / total:.3f} ({tp + tn}/{total}) |",
        f"| Samples with identical tags in every run | {same_tags}/{n} |",
        f"| Samples with identical needs_review in every run | {same_flag}/{n} |",
        f"| Mean pairwise tag Jaccard across runs | {mean_jaccard:.3f} |",
        f"| Seconds per draft: mean / p50 / p95 | {statistics.mean(seconds):.2f} / "
        f"{percentile(seconds, 50):.2f} / {percentile(seconds, 95):.2f} |", "",
        "## Tags per tag (pooled over runs)", "",
        "| Tag | Precision | Recall | F1 | Expected (all runs) |", "|---|---|---|---|---|",
    ]
    for tag, (tag_p, tag_r, tag_f1, expected) in per_tag.items():
        if expected == 0 and tag_p == 0:
            lines.append(f"| {tag} | n/a | n/a | n/a | 0 (never expected or drafted) |")
        else:
            lines.append(f"| {tag} | {tag_p:.3f} | {tag_r:.3f} | {tag_f1:.3f} | {expected} |")
    lines += ["", "## needs_review vs staff label (pooled over runs)", "",
              "| | staff: true | staff: false |", "|---|---|---|",
              f"| draft: true | {tp} | {fp} |", f"| draft: false | {fn} | {tn} |", "",
              "## Mismatched cases", "",
              "| Sample | Run | Expected tags | Drafted tags | Expected review | Drafted review | Reasons |",
              "|---|---|---|---|---|---|---|"]
    mismatches = 0
    for run_no, results in enumerate(runs, start=1):
        for sample, res in zip(samples, results):
            if res["tags"] != set(sample["expected_tags"]) or \
                    res["needs_review"] != sample["expected_needs_review"]:
                mismatches += 1
                reasons = "; ".join(res["reasons"]).replace("|", "/")
                lines.append(f"| {sample['sample_id']} | {run_no} | {', '.join(sorted(sample['expected_tags']))}"
                             f" | {', '.join(sorted(res['tags']))} | {sample['expected_needs_review']}"
                             f" | {res['needs_review']} | {reasons} |")
    if not mismatches:
        lines.append("| (none) | | | | | | |")
    return "\n".join(lines) + "\n"


def main(argv=None):
    """Run the evaluation and write the report."""
    args = parse_args(argv)
    samples = load_samples(args.input, args.limit)
    llm, model_name = None, "offline keyword drafter"
    if not args.offline:
        from pipeline.drafter_llm import LLMDrafter
        llm = LLMDrafter.from_env()
        model_name = f"{llm.model} via {llm.url}"
    runs = []
    for run_no in range(1, args.runs + 1):
        print(f"run {run_no}/{args.runs} ...")
        runs.append(run_once(samples, llm))
    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    with open(args.output, "w", encoding="utf-8", newline="\n") as f:
        f.write(report(samples, runs, model_name, args))
    print(f"wrote {args.output}")


if __name__ == "__main__":
    main()
