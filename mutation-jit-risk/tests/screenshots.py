"""Log in as a fresh demo user, copy a finished job to it, and screenshot each page with headless Edge.

Usage: python tests/screenshots.py <job_id_to_copy> <out_dir>
(The web app must be running on 127.0.0.1:5000.)
"""
import re
import shutil
import sqlite3
import subprocess
import sys
import time
import uuid
from pathlib import Path

import requests

BASE = "http://127.0.0.1:5000"
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
ROOT = Path(__file__).resolve().parent.parent
src_job, out = sys.argv[1], Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)

s = requests.Session()
tok = re.search(r'name="csrf" value="([0-9a-f]+)"', s.get(BASE + "/register").text).group(1)
email = f"demo-{uuid.uuid4().hex[:6]}@acme.example"
s.post(BASE + "/register", data={"csrf": tok, "company": "Acme Software", "email": email,
                                 "password": "demo-password-1"})
# give the demo user a copy of the finished analysis
db = sqlite3.connect(ROOT / "webapp_data" / "risklens.db")
uid = db.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()[0]
row = db.execute("SELECT project, filename, options FROM jobs WHERE id=?", (src_job,)).fetchone()
new = uuid.uuid4().hex[:12]
db.execute("INSERT INTO jobs VALUES (?,?,?,?,?,?)", (new, uid, "payments-service", row[1], row[2], time.time()))
db.commit()
shutil.copytree(ROOT / "webapp_data" / "jobs" / src_job, ROOT / "webapp_data" / "jobs" / new)

cookie = s.cookies.get("session")
pages = {"login": "/login", "upload": "/upload", "dashboard": "/dashboard", "report": f"/report/{new}",
         "about": "/about"}
for name, path in pages.items():
    html = s.get(BASE + path).text if name != "login" else requests.get(BASE + path).text
    # save a static copy with absolute asset URLs so the headless browser can render it
    html = html.replace('href="/static/', f'href="{BASE}/static/').replace('src="/static/', f'src="{BASE}/static/')
    f = out / f"{name}.html"
    f.write_text(html, encoding="utf-8")
    subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                    "--window-size=1366,1500" if name == "report" else "--window-size=1366,860",
                    "--virtual-time-budget=6000", f"--screenshot={out / (name + '.png')}", f.as_uri()],
                   capture_output=True, timeout=90)
    print(name, (out / (name + ".png")).exists())
