"""End-to-end test of the running web app (start it first: python webapp/app.py).

Usage: python tests/e2e_webapp.py <zip-of-a-git-repo> [--mutation]
Registers a user, uploads the ZIP, waits for the analysis, checks the dashboard/report/CSV,
and checks that a second user cannot see the first user's report.
"""
import re
import sys
import time
import uuid

import requests

BASE = "http://127.0.0.1:5000"


def csrf(sess, path):
    html = sess.get(BASE + path).text
    return re.search(r'name="csrf" value="([0-9a-f]+)"', html).group(1)


def new_user(company):
    s = requests.Session()
    email = f"{uuid.uuid4().hex[:8]}@{company.lower()}.example"
    r = s.post(BASE + "/register", data={"csrf": csrf(s, "/register"), "company": company,
                                         "email": email, "password": "correct-horse-1"})
    assert r.url.endswith("/dashboard"), r.url
    return s


zip_path, mutation = sys.argv[1], "--mutation" in sys.argv
a = new_user("Acme")
form = {"csrf": csrf(a, "/upload"), "project": "demo-repo", "last_n": "100"}
if mutation:
    form.update(mutation="on", mutation_top="2")
with open(zip_path, "rb") as fh:
    r = a.post(BASE + "/upload", data=form, files={"repo_zip": ("repo.zip", fh, "application/zip")})
jid = r.url.rstrip("/").split("/")[-1]
print("upload ->", r.status_code, r.url)
t0 = time.time()
while True:
    st = a.get(f"{BASE}/api/status/{jid}").json()
    print(f"  {time.time() - t0:5.0f}s  {st['state']:8s} {st['progress']:3d}%  {st['step']}")
    if st["state"] in ("done", "failed"):
        break
    time.sleep(3)
assert st["state"] == "done", st.get("error")
rep = a.get(f"{BASE}/report/{jid}").text
assert "All commits (riskiest first)" in rep and "High risk" in rep
csv = a.get(f"{BASE}/report/{jid}/csv")
assert csv.status_code == 200 and csv.text.startswith("commit_id"), csv.text[:80]
print("report OK, CSV rows:", csv.text.count("\n") - 1)
dash = a.get(BASE + "/dashboard").text
assert "demo-repo" in dash

b = new_user("Other")
assert b.get(f"{BASE}/report/{jid}").status_code == 404, "tenant isolation broken"
assert b.get(f"{BASE}/report/{jid}/csv").status_code == 404
assert "demo-repo" not in b.get(BASE + "/dashboard").text
print("tenant isolation OK")
print("JOB", jid)
