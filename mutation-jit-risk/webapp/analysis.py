"""Background analysis of an uploaded repository (runs in a worker thread).

Steps (progress is stored in the job's status.json so the dashboard can poll it):
  1. Safely unpack the ZIP (rejects path traversal, size limits) and locate the .git directory.
  2. Compute the 12 change metrics for the most recent commits (mjit.metrics).
  3. Score every commit with the pre-trained, calibrated risk model (mjit.risk).
  4. Optional: targeted mutation testing (PIT) on the top-N riskiest commits of a Maven project.
  5. Write results.csv + summary.json for the dashboard. The uploaded code is then deleted.
"""
from __future__ import annotations

import json
import shutil
import threading
import time
import traceback
import zipfile
from pathlib import Path

import pandas as pd

from mjit import metrics, risk
from mjit.dependency import dependency_features
from mjit.gitutil import git

MAX_UNPACKED_BYTES = 3 * 1024 * 1024 * 1024  # 3 GB unpacked (zip-bomb guard)
_model = None
_model_lock = threading.Lock()


def model():
    global _model
    with _model_lock:
        if _model is None:
            _model = risk.load()
        return _model


class Job:
    def __init__(self, job_dir: Path):
        self.dir = job_dir
        self.status_file = job_dir / "status.json"

    def status(self) -> dict:
        if self.status_file.exists():
            return json.loads(self.status_file.read_text(encoding="utf-8"))
        return {"state": "queued", "step": "Waiting", "progress": 0}

    def set(self, **kw) -> None:
        s = self.status()
        s.update(kw, updated=time.time())
        self.status_file.write_text(json.dumps(s), encoding="utf-8")


def safe_unzip(zip_path: Path, dest: Path) -> None:
    with zipfile.ZipFile(zip_path) as z:
        if sum(i.file_size for i in z.infolist()) > MAX_UNPACKED_BYTES:
            raise ValueError("The ZIP is too large when unpacked (limit 3 GB).")
        root = dest.resolve()
        for info in z.infolist():
            target = (dest / info.filename).resolve()
            if target != root and root not in target.parents:
                raise ValueError(f"Unsafe path in ZIP: {info.filename}")
        z.extractall(dest)


def find_repo(root: Path) -> tuple[Path, bool]:
    """Return (repo_path, has_git_history). If no .git exists, unwrap any single top folder."""
    candidates = [p.parent for p in root.rglob(".git") if p.is_dir()]
    if candidates:
        return min(candidates, key=lambda p: len(p.parts)), True
    top = [p for p in root.iterdir() if p.name != "__MACOSX"]
    repo = top[0] if len(top) == 1 and top[0].is_dir() else root
    if not any(p.is_file() for p in repo.rglob("*")):
        raise ValueError("The uploaded ZIP contains no files.")
    return repo, False


def _init_snapshot_git(repo: Path, max_groups: int = 100) -> None:
    """Create a synthetic git snapshot history so non-git ZIPs can still be scored per module/file."""
    from collections import defaultdict
    files = sorted(p for p in repo.rglob("*") if p.is_file() and ".git" not in p.parts)
    by_dir: dict[str, list[Path]] = defaultdict(list)
    for p in files:
        rel_dir = p.parent.relative_to(repo).as_posix()
        by_dir["(root)" if rel_dir == "." else rel_dir].append(p)
    # For flat or tiny folders, score individual files so the user gets a useful breakdown.
    if len(by_dir) < 5 and len(files) <= max_groups:
        groups = [(p.relative_to(repo).as_posix(), [p]) for p in files]
    else:
        ordered = sorted(by_dir.items(), key=lambda kv: sum(f.stat().st_size for f in kv[1]), reverse=True)
        groups = ordered[:max_groups - 1]
        rest = [f for _, fs in ordered[max_groups - 1:] for f in fs]
        if rest:
            groups.append(("other files", rest))

    git(repo, "init", "-q")
    git(repo, "config", "--local", "core.longpaths", "true", check=False)
    for idx, (label, paths) in enumerate(groups):
        rels = [p.relative_to(repo).as_posix() for p in paths]
        for i in range(0, len(rels), 200):
            git(repo, "add", "-f", "--", *rels[i:i + 200])
        ts = max(int(p.stat().st_mtime) for p in paths)
        git(repo, "-c", "user.email=snapshot@risklens.local", "-c", "user.name=snapshot",
            "commit", "-q", "--allow-empty-message", "--date", str(ts),
            "-m", f"Snapshot: {label[:100]}")


def run(job_dir: Path, options: dict) -> None:
    job = Job(job_dir)
    t0 = time.time()
    try:
        job.set(state="running", step="Unpacking ZIP", progress=5)
        src = job_dir / "src"
        safe_unzip(job_dir / "upload.zip", src)
        (job_dir / "upload.zip").unlink(missing_ok=True)
        repo, has_git = find_repo(src)
        last_n = int(options.get("last_n", 200))
        if has_git:
            git(repo, "config", "--local", "core.longpaths", "true", check=False)
        else:
            job.set(step="No .git folder found — building snapshot of files/modules", progress=12)
            _init_snapshot_git(repo, max_groups=min(last_n, 100))
        n_total = int(git(repo, "rev-list", "--count", "--no-merges", "HEAD").strip() or 0)

        job.set(step=f"Computing change metrics ({n_total} {'commits in history' if has_git else 'snapshot modules'})",
                progress=20)
        df = metrics.compute(repo, last_n=last_n)
        if df.empty:
            raise ValueError("The uploaded project has no scorable files or commits.")

        job.set(step="Scoring risk with the calibrated model", progress=55)
        m = model()
        df["risk"] = m.predict(df)
        df["band"] = df["risk"].map(m.band)

        job.set(step="Computing dependency impact for the riskiest commits", progress=65)
        dep = {}
        for cid in df.sort_values("risk", ascending=False).head(25).commit_id:
            try:
                dep[cid] = dependency_features(repo, cid)
            except Exception:
                pass
        df["fanin_sum"] = df.commit_id.map(lambda c: dep.get(c, {}).get("dep_fanin_sum"))
        df["test_files"] = df.commit_id.map(lambda c: dep.get(c, {}).get("dep_test_files"))

        mut_note = "Not requested."
        if options.get("mutation"):
            if (repo / "pom.xml").exists():
                mut_note = run_mutation(job, repo, df, int(options.get("mutation_top", 3)))
            else:
                mut_note = "Skipped: no Maven pom.xml at the project root (PIT needs a Maven build)."

        job.set(step="Writing report", progress=95)
        df["date"] = pd.to_datetime(df.author_date, unit="s").dt.strftime("%Y-%m-%d")
        df.to_csv(job_dir / "results.csv", index=False)
        summary = {
            "repo_name": options.get("project") or repo.name, "commits_in_history": n_total,
            "commits_scored": len(df),
            "high": int((df.band == "High").sum()), "medium": int((df.band == "Medium").sum()),
            "low": int((df.band == "Low").sum()), "mean_risk": float(df.risk.mean()),
            "expected_buggy": float(df.risk.sum()), "authors": int(df.author.nunique()),
            "first_date": df.date.min(), "last_date": df.date.max(),
            "mutation_note": mut_note, "seconds": round(time.time() - t0, 1),
            "thresholds": m.thresholds, "mode": "git" if has_git else "snapshot",
        }
        (job_dir / "summary.json").write_text(json.dumps(summary), encoding="utf-8")
        job.set(state="done", step="Finished", progress=100)
    except Exception as e:  # report the failure on the dashboard
        job.set(state="failed", step="Failed", error=str(e)[:500],
                detail=traceback.format_exc()[-2000:])
    finally:
        shutil.rmtree(job_dir / "src", ignore_errors=True)   # never keep the customer's code


def mutation_candidates(repo: Path, df: pd.DataFrame, top_n: int) -> list[str]:
    """Riskiest commits that PIT can actually test: the commit changes production Java code with
    related tests, and its snapshot contains the Maven module holding that code (commits from
    before a project adopted Maven cannot be built)."""
    from mjit.gitutil import changed_lines
    from mjit.mutation import select_targets
    picks = []
    for cid in df.sort_values("risk", ascending=False).commit_id:
        try:
            sel = select_targets(repo, cid, changed_lines(repo, cid))
        except Exception:
            continue
        if not sel or not sel[2]:            # no production Java change, or no related tests
            continue
        module = sel[0]
        pom = f"{module}/pom.xml" if module else "pom.xml"
        if git(repo, "ls-tree", "--name-only", cid, "--", pom, check=False).strip() and \
                git(repo, "ls-tree", "--name-only", cid, "--", "pom.xml", check=False).strip():
            picks.append(cid)
        if len(picks) >= top_n:
            break
    return picks


def run_mutation(job: Job, repo: Path, df: pd.DataFrame, top_n: int) -> str:
    from mjit.mutation import run_commit
    head = git(repo, "rev-parse", "HEAD").strip()
    job.set(step="Choosing the riskiest commits that can be mutation-tested", progress=68)
    picks = pd.DataFrame({"commit_id": mutation_candidates(repo, df, top_n)})
    if picks.empty:
        return ("No high-risk commit could be mutation-tested (they do not change Java code with "
                "related tests, or predate the project's Maven build).")
    for k, cid in enumerate(picks.commit_id, 1):
        job.set(step=f"Mutation testing riskiest commit {k}/{len(picks)} (can take minutes)",
                progress=70 + int(20 * k / max(len(picks), 1)))
        rec = run_commit(repo, cid, job.dir / "pit" / cid[:12], offline=False)
        i = df.index[df.commit_id == cid][0]
        df.loc[i, "mut_status"] = rec.status
        df.loc[i, "mut_on_change"] = rec.features.get("mut_on_change", 0)
        df.loc[i, "mut_score_change"] = rec.features.get("mut_score_change", 0.0)
        df.loc[i, "mut_survived"] = rec.features.get("mut_on_change_survived", 0)
        df.loc[i, "mut_nocov"] = rec.features.get("mut_on_change_nocov", 0)
        df.loc[i, "mut_seconds"] = round(rec.build_s + rec.pit_s, 1)
    git(repo, "checkout", "-q", "-f", head, check=False)
    ok = int((df.mut_status == "ok").sum())
    return (f"Ran on the {len(picks)} riskiest testable commits ({ok} completed; the others timed "
            "out or failed to build).")
