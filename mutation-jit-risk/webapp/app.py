"""RiskLens - web front end for the change-risk study.

Company users register, upload a ZIP of a git repository, and get a dashboard with a calibrated
bug-risk score for every recent commit (plus optional targeted mutation testing).

Run:   python webapp/app.py            then open http://127.0.0.1:5000
"""
from __future__ import annotations

import json
import os
import secrets
import shutil
import sys
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from functools import wraps
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd  # noqa: E402
from flask import (Flask, abort, flash, jsonify, redirect, render_template, request,  # noqa: E402
                   send_file, session, url_for)

import analysis  # noqa: E402
from db import DB  # noqa: E402

DATA = Path(os.environ.get("RISKLENS_DATA", ROOT / "webapp_data"))
JOBS = DATA / "jobs"
JOBS.mkdir(parents=True, exist_ok=True)
SECRET_FILE = DATA / "secret_key"
if not SECRET_FILE.exists():
    SECRET_FILE.write_text(secrets.token_hex(32))

app = Flask(__name__)
app.config.update(SECRET_KEY=SECRET_FILE.read_text().strip(),
                  MAX_CONTENT_LENGTH=500 * 1024 * 1024,   # 500 MB upload limit
                  SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")
db = DB(DATA / "risklens.db")
pool = ThreadPoolExecutor(max_workers=int(os.environ.get("RISKLENS_WORKERS", "2")))
_lock = threading.Lock()


# --- helpers ----------------------------------------------------------------------------------
def login_required(f):
    @wraps(f)
    def wrapper(*a, **kw):
        if "uid" not in session:
            return redirect(url_for("login", next=request.path))
        return f(*a, **kw)
    return wrapper


def csrf_token() -> str:
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return session["csrf"]


@app.before_request
def check_csrf():
    if request.method == "POST" and request.form.get("csrf") != session.get("csrf"):
        abort(400, "Form expired - please reload the page and try again.")


app.jinja_env.globals["csrf_token"] = csrf_token


def current_user():
    return db.user(session["uid"]) if "uid" in session else None


app.jinja_env.globals["current_user"] = current_user


def job_info(row) -> dict:
    jdir = JOBS / row["id"]
    st = analysis.Job(jdir).status()
    summary = {}
    if (jdir / "summary.json").exists():
        summary = json.loads((jdir / "summary.json").read_text(encoding="utf-8"))
    return {"id": row["id"], "project": row["project"], "filename": row["filename"],
            "created": pd.to_datetime(row["created"], unit="s").strftime("%d %b %Y %H:%M"),
            "options": json.loads(row["options"]), "status": st, "summary": summary}


def own_job(jid: str):
    row = db.job(jid, session["uid"])
    if row is None:
        abort(404)
    return row


# --- auth ---------------------------------------------------------------------------------------
@app.route("/")
def index():
    return redirect(url_for("dashboard") if "uid" in session else url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        company = request.form.get("company", "").strip()
        pw = request.form.get("password", "")
        if "@" not in email or not company or len(pw) < 8:
            flash("Enter a valid email, your company name and a password of at least 8 characters.", "error")
        else:
            try:
                session.clear()
                session["uid"] = db.create_user(email, company, pw)
                return redirect(url_for("dashboard"))
            except Exception:
                flash("An account with this email already exists - please log in.", "error")
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = db.check_login(request.form.get("email", ""), request.form.get("password", ""))
        if u:
            session.clear()
            session["uid"] = u["id"]
            nxt = request.args.get("next", "")
            return redirect(nxt if nxt.startswith("/") and not nxt.startswith("//") else url_for("dashboard"))
        flash("Wrong email or password.", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# --- dashboard & upload -------------------------------------------------------------------------
@app.route("/dashboard")
@login_required
def dashboard():
    jobs = [job_info(r) for r in db.jobs_for(session["uid"])]
    done = [j for j in jobs if j["status"].get("state") == "done"]
    totals = {
        "projects": len({j["project"] for j in jobs}), "analyses": len(jobs),
        "commits": sum(j["summary"].get("commits_scored", 0) for j in done),
        "high": sum(j["summary"].get("high", 0) for j in done),
    }
    return render_template("dashboard.html", jobs=jobs, totals=totals)


@app.route("/upload", methods=["GET", "POST"])
@login_required
def upload():
    if request.method == "POST":
        f = request.files.get("repo_zip")
        project = (request.form.get("project") or "").strip()[:80]
        if not f or not f.filename.lower().endswith(".zip"):
            flash("Please choose a .zip file of your project (including the .git folder).", "error")
            return render_template("upload.html")
        jid = uuid.uuid4().hex[:12]
        jdir = JOBS / jid
        jdir.mkdir(parents=True)
        f.save(jdir / "upload.zip")
        opts = {
            "project": project or Path(f.filename).stem,
            "last_n": max(20, min(int(request.form.get("last_n") or 200), 2000)),
            "mutation": request.form.get("mutation") == "on",
            "mutation_top": max(1, min(int(request.form.get("mutation_top") or 3), 10)),
        }
        db.add_job(jid, session["uid"], opts["project"], Path(f.filename).name, json.dumps(opts))
        analysis.Job(jdir).set(state="queued", step="Waiting for a worker", progress=0)
        pool.submit(analysis.run, jdir, opts)
        return redirect(url_for("report", jid=jid))
    return render_template("upload.html")


@app.route("/report/<jid>")
@login_required
def report(jid):
    info = job_info(own_job(jid))
    rows, charts = [], {}
    if info["status"].get("state") == "done":
        df = pd.read_csv(JOBS / jid / "results.csv").sort_values("risk", ascending=False)
        rows = df.to_dict("records")
        by_day = df.sort_values("author_date")
        charts = {
            "timeline": {"labels": by_day.date.tolist(), "risk": by_day.risk.round(3).tolist(),
                         "band": by_day.band.tolist()},
            "hist": pd.cut(df.risk, bins=[i / 10 for i in range(11)], include_lowest=True)
                      .value_counts(sort=False).tolist(),
            "authors": df.groupby("author").risk.agg(["mean", "size"]).sort_values("size", ascending=False)
                         .head(10).reset_index().round(3).to_dict("records"),
        }
    return render_template("report.html", job=info, rows=rows, charts=charts)


@app.route("/api/status/<jid>")
@login_required
def status(jid):
    own_job(jid)
    return jsonify(analysis.Job(JOBS / jid).status())


@app.route("/report/<jid>/csv")
@login_required
def download_csv(jid):
    info = job_info(own_job(jid))
    path = JOBS / jid / "results.csv"
    if not path.exists():
        abort(404)
    return send_file(path, as_attachment=True, download_name=f"{info['project']}_risk_report.csv")


@app.route("/report/<jid>/delete", methods=["POST"])
@login_required
def delete(jid):
    own_job(jid)
    db.delete_job(jid, session["uid"])
    shutil.rmtree(JOBS / jid, ignore_errors=True)
    flash("Analysis deleted.", "ok")
    return redirect(url_for("dashboard"))


@app.route("/dashboard/delete-selected", methods=["POST"])
@login_required
def delete_selected():
    deleted = 0
    for jid in request.form.getlist("job_ids"):
        row = db.job(jid, session["uid"])
        if row is None:
            continue
        state = analysis.Job(JOBS / jid).status().get("state")
        if state in ("done", "failed"):
            db.delete_job(jid, session["uid"])
            shutil.rmtree(JOBS / jid, ignore_errors=True)
            deleted += 1
    flash(f"Deleted {deleted} selected analysis{'es' if deleted != 1 else ''}.",
          "ok" if deleted else "error")
    return redirect(url_for("dashboard"))


@app.route("/about")
def about():
    return render_template("about.html")


@app.errorhandler(413)
def too_large(_):
    flash("The file is larger than the 500 MB limit.", "error")
    return redirect(url_for("upload"))


if __name__ == "__main__":
    analysis.model()   # load / train the risk model once at start-up
    app.run(host=os.environ.get("RISKLENS_HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "5000")),
            debug=False, threaded=True)
