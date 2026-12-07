"""CLI: python -m pipeline --input DIR --output DIR [--offline]"""
import argparse
import os

from pipeline.dedupe import dedupe
from pipeline.loader import load_applications
from pipeline.writer import write_csv


def parse_args(argv=None):
    """Read command-line options."""
    parser = argparse.ArgumentParser(prog="python -m pipeline")
    parser.add_argument("--input", required=True, help="folder with applications.jsonl and areas.json")
    parser.add_argument("--output", required=True, help="folder to write results to")
    parser.add_argument("--offline", action="store_true", help="no network calls; rule-based drafts")
    return parser.parse_args(argv)


def main(argv=None):
    """Run every stage and write all output files."""
    args = parse_args(argv)
    os.makedirs(args.output, exist_ok=True)
    applications, rejected = load_applications(os.path.join(args.input, "applications.jsonl"))
    current, superseded = dedupe(applications)

    write_csv(os.path.join(args.output, "rejected.csv"),
              ["line_number", "application_id", "reason"], rejected)
    write_csv(os.path.join(args.output, "superseded.csv"),
              ["application_id", "replaced_by"], superseded)
    print(f"loaded {len(applications)}, rejected {len(rejected)}, "
          f"superseded {len(superseded)}, current {len(current)}")


if __name__ == "__main__":
    main()
