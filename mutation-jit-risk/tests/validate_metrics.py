"""Manual check: our git-derived change metrics vs. ApacheJIT's published metrics (ZooKeeper).

Run:  python tests/validate_metrics.py <path-to-zookeeper-clone>
Not a pytest test (needs a network clone); prints the per-metric agreement.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mjit import config as C  # noqa: E402
from mjit import metrics  # noqa: E402
from mjit.data import load_apachejit  # noqa: E402

repo = Path(sys.argv[1])
aj = load_apachejit(exclude=False)
aj = aj[aj.project == "apache/zookeeper"].set_index("commit_id")
ours = metrics.compute(repo, last_n=10**6).set_index("commit_id")
j = ours.join(aj, rsuffix="_aj", how="inner")
print(f"commits matched: {len(j)} of {len(aj)} ApacheJIT ZooKeeper commits")
for c in C.CHANGE_FEATURES:
    r = j[c].corr(j[c + "_aj"], method="spearman")
    print(f"{c:6s} spearman={r:6.3f}   median ours={j[c].median():10.2f}   apachejit={j[c + '_aj'].median():10.2f}")

# End-to-end check: does the web app's model rank ZooKeeper commits equally well when fed OUR
# git-derived metrics instead of ApacheJIT's published ones?
from sklearn.metrics import roc_auc_score  # noqa: E402
from mjit import risk  # noqa: E402
from mjit.calibration import ece  # noqa: E402

m = risk.load()
y = j["buggy"].astype(int).to_numpy()
aj_X = j[[c + "_aj" for c in C.CHANGE_FEATURES]].copy()
aj_X.columns = C.CHANGE_FEATURES
for name, X in (("ApacheJIT metrics", aj_X), ("our git metrics", j[C.CHANGE_FEATURES])):
    p = m.predict(X)
    print(f"{name:18s} AUC={roc_auc_score(y, p):.3f}  ECE={ece(y, p):.3f}  mean p={p.mean():.3f}  "
          f"base rate={y.mean():.3f}")
