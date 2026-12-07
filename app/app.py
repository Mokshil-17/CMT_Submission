"""Flask review app. Reads pipeline output; staff record decisions in SQLite.

Nothing here decides anything automatically: every decision comes from the form.
"""
import csv
import io
import json
import os
import secrets
from contextlib import closing

from flask import Flask, Response, abort, flash, redirect, render_template, request, url_for

from app import db
from pipeline.loader import load_applications

EXPORT_COLUMNS = ["application_id", "decision", "reason", "reviewer", "decided_at"]


def read_drafts(output_dir):
    """{application_id: draft} from drafts.jsonl (empty if the file is missing)."""
    path = os.path.join(output_dir, "drafts.jsonl")
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        drafts = [json.loads(line) for line in f if line.strip()]
    return {d["application_id"]: d for d in drafts}


def read_rule_checks(output_dir):
    """{application_id: [rows]} from rule_checks.csv."""
    path = os.path.join(output_dir, "rule_checks.csv")
    checks = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                checks.setdefault(row["application_id"], []).append(row)
    return checks


def matches(item, args):
    """True if one list item passes the filters in the query string."""
    status = args.get("status", "")
    if status == "undecided" and item["decision"]:
        return False
    if status and status != "undecided" and item["decision"] != status:
        return False
    if args.get("area") and args["area"] not in item["areas"]:
        return False
    if args.get("tag") and args["tag"] not in item["tags"]:
        return False
    if args.get("needs_review") in ("yes", "no") and \
            item["needs_review"] != (args["needs_review"] == "yes"):
        return False
    query = args.get("q", "").strip().lower()
    return not query or query in item["search_text"]


def create_app(input_dir="data", output_dir="output", db_path=None):
    """Build the Flask app for one input folder (applications) and output folder (drafts)."""
    app = Flask(__name__)
    app.secret_key = secrets.token_hex(16)
    db_path = db_path or os.path.join(output_dir, "decisions.db")
    applications, _ = load_applications(os.path.join(input_dir, "applications.jsonl"))
    apps_by_id = {a["application_id"]: a for a in applications}

    def conn():
        """A fresh connection; use it inside `with closing(conn()) as c:`."""
        return closing(db.connect(db_path))

    def load_items():
        """One row per drafted application, joined with its current decision."""
        with conn() as c:
            decisions = db.all_decisions(c)
        drafts = read_drafts(output_dir)
        items = []
        for app_id, draft in drafts.items():
            application = apps_by_id.get(app_id, {})
            decision = decisions.get(app_id)
            name = application.get("applicant", {}).get("name", "")
            text = " ".join([app_id, name, application.get("experience", ""),
                             application.get("project_idea", ""), draft.get("summary", "")])
            items.append({"id": app_id, "name": name, "areas": application.get("requested_areas", []),
                          "tags": draft.get("tags", []), "needs_review": draft.get("needs_review"),
                          "summary": draft.get("summary", ""),
                          "decision": decision["decision"] if decision else "",
                          "search_text": text.lower()})
        return items

    @app.route("/")
    def index():
        items = load_items()
        shown = [i for i in items if matches(i, request.args)]
        areas = sorted({a for i in items for a in i["areas"]})
        tags = sorted({t for i in items for t in i["tags"]})
        return render_template("list.html", items=shown, total=len(items), areas=areas,
                               tags=tags, args=request.args, decisions=db.DECISIONS)

    @app.route("/application/<app_id>")
    def detail(app_id):
        draft = read_drafts(output_dir).get(app_id)
        if draft is None:
            abort(404)
        with conn() as c:
            decision, changes = db.get_decision(c, app_id), db.history(c, app_id)
        return render_template("detail.html", app_id=app_id, application=apps_by_id.get(app_id),
                               draft=draft, checks=read_rule_checks(output_dir).get(app_id, []),
                               decision=decision, history=changes, decisions=db.DECISIONS)

    @app.route("/application/<app_id>/decide", methods=["POST"])
    def decide(app_id):
        if app_id not in read_drafts(output_dir):
            abort(404)
        decision = request.form.get("decision", "")
        reviewer = request.form.get("reviewer", "")
        reason = request.form.get("reason", "")
        error = db.validate(decision, reviewer, reason)
        if error:
            flash(error, "error")
        else:
            with conn() as c:
                db.record_decision(c, app_id, decision, reviewer, reason)
            flash(f"Saved: {db.DECISIONS[decision]}", "ok")
        return redirect(url_for("detail", app_id=app_id))

    @app.route("/export")
    def export():
        """Write output/decisions.csv and download it."""
        with conn() as c:
            rows = [dict(r) for r in db.all_decisions(c).values()]
        buffer = io.StringIO()
        writer = csv.DictWriter(buffer, fieldnames=EXPORT_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(sorted(rows, key=lambda r: r["application_id"]))
        with open(os.path.join(output_dir, "decisions.csv"), "w", encoding="utf-8",
                  newline="") as f:
            f.write(buffer.getvalue())
        return Response(buffer.getvalue(), mimetype="text/csv",
                        headers={"Content-Disposition": "attachment; filename=decisions.csv"})

    return app
