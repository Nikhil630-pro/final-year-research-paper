"""Unit tests for the pure-logic parts of mjit (no Maven/PIT needed)."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mjit import calibration as cal  # noqa: E402
from mjit.dependency import class_name, is_test, package_of  # noqa: E402
from mjit.evaluation import all_metrics, cliffs_delta, delta_magnitude  # noqa: E402
from mjit.gitutil import parse_changed_lines  # noqa: E402
from mjit.mutation import Mutant, fqcn, mutation_features, parse_pit_xml  # noqa: E402

DIFF = """diff --git a/m/src/main/java/a/B.java b/m/src/main/java/a/B.java
--- a/m/src/main/java/a/B.java
+++ b/m/src/main/java/a/B.java
@@ -10,0 +11,2 @@ class B {
+    int x;
+    int y;
@@ -20 +22 @@ class B {
-    return 1;
+    return 2;
@@ -30,2 +31,0 @@ class B {
-    a();
-    b();
diff --git a/old.txt b/old.txt
--- a/old.txt
+++ /dev/null
@@ -1 +0,0 @@
-x
"""


def test_parse_changed_lines():
    res = parse_changed_lines(DIFF)
    assert set(res) == {"m/src/main/java/a/B.java"}
    assert res["m/src/main/java/a/B.java"] == {11, 12, 22, 31, 32}


def test_paths():
    p = "zookeeper-server/src/main/java/org/apache/zookeeper/server/Leader.java"
    assert fqcn("/" + p, "/src/main/java/") == "org.apache.zookeeper.server.Leader"
    assert class_name(p) == "Leader"
    assert package_of(p) == "org.apache.zookeeper.server"
    assert is_test("m/src/test/java/a/BTest.java")
    assert not is_test(p)


def test_mutation_features():
    lines = {"B.java": {10, 11}}
    muts = [Mutant("B.java", 10, "KILLED"), Mutant("B.java", 11, "SURVIVED"),
            Mutant("B.java", 11, "NO_COVERAGE"), Mutant("B.java", 14, "KILLED"),
            Mutant("B.java", 100, "SURVIVED")]
    f = mutation_features(muts, lines, window=5)
    assert f["mut_on_change"] == 3
    assert f["mut_on_change_killed"] == 1
    assert f["mut_on_change_survived"] == 1
    assert f["mut_on_change_nocov"] == 1
    assert f["mut_score_change"] == pytest.approx(1 / 3)
    assert f["mut_cov_change"] == pytest.approx(2 / 3)
    assert f["mut_near_change"] == 4
    assert f["mut_score_near"] == pytest.approx(0.5)
    assert f["mut_score_class"] == pytest.approx(0.4)
    assert f["mut_has_evidence"] == 1
    assert mutation_features([], lines)["mut_has_evidence"] == 0


def test_parse_pit_xml(tmp_path):
    xml = tmp_path / "mutations.xml"
    xml.write_text(
        "<?xml version='1.0'?><mutations>"
        "<mutation detected='true' status='KILLED'><sourceFile>B.java</sourceFile>"
        "<mutatedClass>a.B$Inner</mutatedClass><lineNumber>7</lineNumber></mutation>"
        "<mutation detected='false' status='SURVIVED'><sourceFile>C.java</sourceFile>"
        "<mutatedClass>a.C</mutatedClass><lineNumber>3</lineNumber></mutation>"
        "</mutations>")
    muts = parse_pit_xml(xml, {"a.B": "m/src/main/java/a/B.java"})
    assert muts == [Mutant("m/src/main/java/a/B.java", 7, "KILLED")]


def test_fan_ins_matches_per_class_fan_in(tmp_path):
    """The single-pass fan-in must equal the original one-grep-per-class definition."""
    import subprocess
    from mjit.dependency import fan_in, fan_ins
    r = tmp_path / "r"
    (r / "src/main/java/a").mkdir(parents=True)
    (r / "src/main/java/a/Foo.java").write_text("class Foo { Bar b; }")
    (r / "src/main/java/a/Bar.java").write_text("class Bar { }")
    (r / "src/main/java/a/Baz.java").write_text("class Baz { Foo f; Bar g; FooBar no; }")
    for cmd in (["init", "-q"], ["add", "."],
                ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "x"]):
        subprocess.run(["git", "-C", str(r), *cmd], check=True)
    prod = ["src/main/java/a/Foo.java", "src/main/java/a/Bar.java"]
    expected = [fan_in(r, "HEAD", "Foo", prod[0]), fan_in(r, "HEAD", "Bar", prod[1])]
    assert fan_ins(r, "HEAD", prod) == expected == [1, 2]


def test_metrics_compute_basic(tmp_path):
    import subprocess
    from mjit.metrics import compute
    r = tmp_path / "m"
    r.mkdir()
    env = ["-c", "user.email=a@x", "-c", "user.name=a"]
    subprocess.run(["git", "-C", str(r), "init", "-q"], check=True)
    (r / "x.txt").write_text("1\n2\n")
    subprocess.run(["git", "-C", str(r), "add", "."], check=True)
    subprocess.run(["git", "-C", str(r), *env, "commit", "-q", "-m", "one"], check=True)
    (r / "x.txt").write_text("1\n3\n4\n")
    (r / "y.txt").write_text("y\n")
    subprocess.run(["git", "-C", str(r), "add", "."], check=True)
    subprocess.run(["git", "-C", str(r), *env, "commit", "-q", "-m", "two"], check=True)
    df = compute(r)
    assert list(df.subject) == ["one", "two"]
    two = df.iloc[1]
    assert (two.la, two.ld, two.nf) == (3, 1, 2)
    assert two.aexp == 1 and two.nuc == 0.5 and two.ndev == 0.5
    assert two.ent > 0


def test_failing_test_classes():
    from mjit.mutation import failing_test_classes
    log = ("9:10:36 AM PIT >> SEVERE : Description [testClass=org.apache.zookeeper.test.FourLetterWordsTest, "
           "name=testFourLetterWords(org.apache.zookeeper.test.FourLetterWordsTest)] did not\n"
           "pass without mutation.\nother line\n"
           "SEVERE : Description [testClass=a.B$Inner, name=x(a.B)] did not pass without mutation.")
    assert failing_test_classes(log) == {"org.apache.zookeeper.test.FourLetterWordsTest", "a.B"}


def test_ece_perfect_and_bad():
    rng = np.random.default_rng(0)
    p = rng.uniform(0, 1, 200_000)
    y = (rng.uniform(0, 1, p.size) < p).astype(int)
    assert cal.ece(y, p) < 0.01
    assert cal.ece(np.zeros(100, int), np.full(100, 0.9)) == pytest.approx(0.9)
    assert cal.mce(np.zeros(100, int), np.full(100, 0.9)) == pytest.approx(0.9)
    assert cal.brier(np.array([1, 0]), np.array([1.0, 0.0])) == 0.0


@pytest.mark.parametrize("method", cal.CALIBRATION_METHODS)
def test_calibrators_reduce_ece(method):
    rng = np.random.default_rng(1)
    true_p = rng.uniform(0.05, 0.6, 20_000)
    y = (rng.uniform(size=true_p.size) < true_p).astype(int)
    over = np.clip(true_p * 1.5, 0, 0.99)             # overconfident scores
    c = cal.Calibrator(method).fit(over[:10_000], y[:10_000])
    out = c.transform(over[10_000:])
    assert ((out >= 0) & (out <= 1)).all()
    if method in ("platt", "isotonic"):
        assert cal.ece(y[10_000:], out) < cal.ece(y[10_000:], over[10_000:])
    elif method == "temperature":
        # one-parameter scaling minimises log-loss; it is not guaranteed to reduce ECE
        from sklearn.metrics import log_loss
        assert log_loss(y[10_000:], out) <= log_loss(y[10_000:], over[10_000:]) + 1e-9


def test_effect_sizes_and_metrics():
    assert cliffs_delta(np.array([3, 4]), np.array([1, 2])) == 1.0
    assert delta_magnitude(0.1) == "negligible" and delta_magnitude(-0.5) == "large"
    m = all_metrics(np.array([0, 0, 1, 1]), np.array([0.1, 0.2, 0.8, 0.9]))
    assert m["auc"] == 1.0 and m["f1"] == 1.0


def test_non_git_folder_snapshot(tmp_path):
    """A plain project ZIP without .git should still run cleanly in snapshot mode."""
    import json
    import zipfile
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "webapp"))
    import analysis
    proj = tmp_path / "plain_proj"
    (proj / "src").mkdir(parents=True)
    (proj / "src" / "main.py").write_text("print('hello')\n" * 10)
    (proj / "README.md").write_text("# Plain project\n")
    jdir = tmp_path / "job"
    jdir.mkdir()
    with zipfile.ZipFile(jdir / "upload.zip", "w") as z:
        for f in proj.rglob("*"):
            if f.is_file():
                z.write(f, f.relative_to(tmp_path).as_posix())
    analysis.run(jdir, {"project": "plain", "last_n": 100})
    st = json.loads((jdir / "status.json").read_text())
    summary = json.loads((jdir / "summary.json").read_text())
    assert st["state"] == "done", st
    assert summary["mode"] == "snapshot"
    assert summary["commits_scored"] == 2


def test_dashboard_select_and_delete_done_and_failed(tmp_path, monkeypatch):
    """Dashboard bulk delete removes selected done/failed jobs for the owner only."""
    import re
    webapp_dir = Path(__file__).resolve().parent.parent / "webapp"
    sys.path.insert(0, str(webapp_dir))
    import app as web
    from db import DB
    monkeypatch.setattr(web, "DATA", tmp_path)
    monkeypatch.setattr(web, "JOBS", tmp_path / "jobs")
    (tmp_path / "jobs").mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(web, "db", DB(tmp_path / "test.db"))
    uid = web.db.create_user("u@test.local", "TestCo", "pass12345")
    for jid, st in (("j_done", "done"), ("j_fail", "failed"), ("j_run", "running")):
        web.db.add_job(jid, uid, jid, "a.zip", "{}")
        jd = tmp_path / "jobs" / jid
        jd.mkdir()
        (jd / "status.json").write_text(f'{{"state": "{st}", "step": "{st}", "progress": 100}}')
    c = web.app.test_client()
    tok = re.search(r'name="csrf" value="([0-9a-f]+)"', c.get("/login").text).group(1)
    c.post("/login", data={"csrf": tok, "email": "u@test.local", "password": "pass12345"})
    dash = c.get("/dashboard").text
    assert "Delete selected" in dash and "Open →" in dash
    tok = re.search(r'name="csrf" value="([0-9a-f]+)"', dash).group(1)
    c.post("/dashboard/delete-selected",
           data={"csrf": tok, "job_ids": ["j_done", "j_fail", "j_run"]},
           follow_redirects=True)
    remaining = [r["id"] for r in web.db.jobs_for(uid)]
    assert remaining == ["j_run"]
