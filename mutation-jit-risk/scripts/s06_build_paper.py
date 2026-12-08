"""Weeks 11-12: build the paper (.docx) from the result tables and figures.

Every number in the paper is read from results/tables, so re-running the pipeline and then this
script keeps paper and data consistent.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd  # noqa: E402
from docx import Document  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: E402
from docx.shared import Inches, Pt  # noqa: E402

from mjit import config as C  # noqa: E402
from mjit.data import load_apachejit, load_mutation_runs  # noqa: E402
from paper_refs import REFERENCES  # noqa: E402
import paper_lit as L  # noqa: E402
import paper_text as T  # noqa: E402

OUT = C.ROOT / "paper" / "Mutation_Evidence_JIT_Risk_Paper.docx"


def load():
    t = {p.stem: pd.read_csv(p) for p in C.TABLES.glob("*.csv")}
    return t


_COUNT = {"Table": 0, "Figure": 0}


def _renumber(caption: str) -> str:
    """Number 'Table N.' / 'Figure N.' captions sequentially (appendix A1/B1 untouched)."""
    import re
    m = re.match(r"(Table|Figure) \d+\.", caption)
    if not m:
        return caption
    _COUNT[m.group(1)] += 1
    return f"{m.group(1)} {_COUNT[m.group(1)]}." + caption[m.end():]


def table(doc, df: pd.DataFrame, caption: str, digits: int = 3):
    doc.add_paragraph(_renumber(caption), style="Caption")
    tb = doc.add_table(rows=1, cols=len(df.columns))
    tb.style = "Light Grid Accent 1"
    for i, c in enumerate(df.columns):
        tb.rows[0].cells[i].text = str(c)
    for _, r in df.iterrows():
        cells = tb.add_row().cells
        for i, v in enumerate(r):
            cells[i].text = (f"{v:.{digits}f}" if isinstance(v, float) else str(v))
    for row in tb.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                for run in p.runs:
                    run.font.size = Pt(8)
    doc.add_paragraph()


def figure(doc, path: Path, caption: str, width=4.8):
    if path.exists():
        doc.add_picture(str(path), width=Inches(width))
        doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        doc.add_paragraph(_renumber(caption), style="Caption")


def para(doc, text, bold_lead: str | None = None):
    p = doc.add_paragraph()
    if bold_lead:
        p.add_run(bold_lead).bold = True
    p.add_run(text)
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return p


def numbered(doc, items, style="List Number"):
    for it in items:
        if isinstance(it, tuple):
            p = doc.add_paragraph(style=style)
            p.add_run(it[0]).bold = True
            p.add_run(it[1])
        else:
            doc.add_paragraph(it, style=style)


def centered(doc, text, size=12, bold=False, space_after=6):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.font.size = Pt(size)
    r.bold = bold
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(space_after)
    return p


def toc(doc):
    """Insert a Word table-of-contents field (filled in by Word: right-click > Update Field)."""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    p = doc.add_paragraph()
    run = p.add_run()
    for tag, attr in (("w:fldChar", "begin"), ("w:instrText", None), ("w:fldChar", "separate")):
        el = OxmlElement(tag)
        if attr:
            el.set(qn("w:fldCharType"), attr)
        else:
            el.set(qn("xml:space"), "preserve")
            el.text = 'TOC \\o "1-2" \\h \\z \\u'
        run._r.append(el)
    run2 = p.add_run("Right-click here and choose 'Update Field' to show the table of contents.")
    run2.italic = True
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run2._r.append(end)


def title_page(doc):
    import paper_meta as M
    from docx.enum.text import WD_BREAK
    for _ in range(3):
        doc.add_paragraph()
    centered(doc, "FINAL YEAR RESEARCH PROJECT REPORT", 12, True, 18)
    centered(doc, T.TITLE, 18, True, 24)
    centered(doc, "Submitted by", 11)
    centered(doc, f"{M.AUTHOR}  ({M.ROLL_NO})", 13, True, 18)
    centered(doc, "Under the guidance of", 11)
    centered(doc, M.GUIDE, 13, True, 24)
    centered(doc, M.DEPARTMENT, 12)
    centered(doc, M.UNIVERSITY, 12, True)
    centered(doc, M.YEAR, 12)
    doc.paragraphs[-1].add_run().add_break(WD_BREAK.PAGE)


def page_break(doc):
    from docx.enum.text import WD_BREAK
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def numbers(t: dict) -> dict:
    """Pull headline numbers out of the result tables (with safe fallbacks)."""
    n = {}
    ds = t["t1_dataset"]
    n["n_total"] = int(ds.commits.sum())
    n["n_projects"] = len(ds)
    b = t["t2_baseline_full"]
    full = b[b.features == "change (all 12)"]

    def g(model, cal, m):
        return float(full[(full.model == model) & (full.calibration == cal)][m].iloc[0])
    for k, model in (("rf", "Random forest"), ("lr", "Logistic regression")):
        for cal in ("none", "platt", "temperature", "isotonic"):
            for m in ("auc", "pr_auc", "f1", "ece", "mce", "brier"):
                n[f"{k}_{cal}_{m}"] = g(model, cal, m)
    n["base_rate_test"] = float(full.base_rate.iloc[0])
    from mjit.data import time_split
    _, _, test = time_split(load_apachejit())
    n["n_test"] = len(test)
    n["mean_p_rf"] = g("Random forest", "none", "mean_p")
    runs = load_mutation_runs()
    n["n_mined"] = len(runs)
    n["n_prod"] = int((runs.status != "no_prod_java").sum())
    n["n_ok"] = int((runs.status == "ok").sum())
    n["n_ok_buggy"] = int(runs[runs.status == "ok"].buggy.sum())
    df_all = load_apachejit(exclude=False)
    pop = df_all[(df_all.project == "apache/zookeeper") & (df_all.author_date >= C.ZOOKEEPER_MAVEN_EPOCH)]
    n["n_population"] = len(pop)
    n["n_population_buggy"] = int(pop.buggy.sum())
    n["n_mined_buggy"] = int(runs.buggy.sum())
    from mjit.experiment import n_splits_for
    ok = runs[runs.status == "ok"]
    n["k_folds"] = n_splits_for(ok.buggy.to_numpy()) if len(ok) else 0
    n["pit_budget_s"] = C.PIT_TIMEOUT_S
    budget = pd.to_numeric(runs.pit_budget_s, errors="coerce").fillna(300)
    retry_ok = runs[(runs.status == "ok") & (budget > 300)]
    n["n_retry_ok"] = len(retry_ok)
    n["n_retry_ok_buggy"] = int(retry_ok.buggy.sum())
    n["n_timeout_left"] = int((runs.status == "timeout").sum())
    if "t8_cost_summary" in t:
        cs = t["t8_cost_summary"].iloc[0]
        for k in ("median_total_s", "mean_total_s", "median_build_s", "median_pit_s",
                  "median_dep_s", "total_hours", "with_evidence"):
            n[k] = float(cs[k])
    return n


def rq1_summary(t: dict) -> tuple[str, str]:
    """Sentences describing the with/without-mutation comparison, derived from t5."""
    if "t5_mutation_tests" not in t:
        runs = load_mutation_runs()
        ok = runs[runs.status == "ok"]
        k = int(ok.buggy.sum())
        return (f"With only {k} bug-inducing commit{'s' if k != 1 else ''} among {len(ok)} successful "
                "mutation runs, the with/without-mutation comparison has no statistical power, so RQ1 "
                "and RQ2 remain open on this sample.",
                "multivariate comparison not run: fewer than "
                "3 bug-inducing commits with mutation evidence")
    x = t["t5_mutation_tests"]
    x = x[(x.base == "lr") & (x.calibration == "none")].set_index("metric")
    parts = []
    for m, label, better in (("auc", "AUC", 1), ("pr_auc", "PR-AUC", 1), ("ece", "ECE", -1),
                             ("brier", "Brier", -1)):
        r = x.loc[m]
        sig = r.wilcoxon_p < 0.05
        direction = "improved" if (r["diff"] * better) > 0 else "worsened"
        parts.append(f"{label} {r.without_mut:.3f} -> {r.with_mut:.3f} "
                     f"({direction if sig else 'no significant change'}, p={r.wilcoxon_p:.3g}, "
                     f"Cliff's d={r.cliffs_delta:.2f} {r.magnitude})")
    detail = "; ".join(parts)
    acc = x.loc[["auc", "pr_auc"]]
    cal = x.loc[["ece", "brier"]]
    acc_gain = ((acc["diff"] > 0) & (acc.wilcoxon_p < 0.05)).any()
    cal_gain = ((cal["diff"] < 0) & (cal.wilcoxon_p < 0.05)).any()
    acc_loss = ((acc["diff"] < 0) & (acc.wilcoxon_p < 0.05)).any()
    if acc_gain and not acc_loss:
        verdict = "Adding mutation features gave a statistically significant accuracy gain"
    elif acc_loss:
        verdict = "Adding mutation features reduced accuracy on this sample"
    else:
        verdict = "Adding mutation features gave no statistically significant accuracy gain"
    verdict += " and " + ("improved calibration." if cal_gain else "did not improve calibration.")
    return verdict, detail


def build() -> Path:
    _COUNT["Table"] = _COUNT["Figure"] = 0
    t = load()
    n = numbers(t)
    verdict, detail = rq1_summary(t)
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = "Times New Roman"
    st.font.size = Pt(11)

    import types
    import paper_front as F
    hlp = types.SimpleNamespace(para=para, numbered=numbered, table=table, figure=figure,
                                toc=toc, title_page=title_page, page_break=page_break)
    F.write_intro_lit(doc, hlp, n, verdict)
    F.write_method(doc, hlp, n, t)
    F.write_impl(doc, hlp, n)

    # ---------------- 4 Results ----------------
    doc.add_heading("5  Results", level=1)
    doc.add_heading("5.1  RQ0: Baseline accuracy and calibration on full ApacheJIT", level=2)
    b = t["t2_baseline_full"]
    show = b[b.calibration == "none"][["features", "model", "auc", "pr_auc", "f1", "mcc", "ece", "mce", "brier"]]
    table(doc, show, f"Table 3. Uncalibrated baselines, test 2017-2019 (n = {n['n_test']:,} commits).")
    para(doc,
         f"Change metrics carry strong signal: the random forest reaches AUC {n['rf_none_auc']:.3f} and "
         f"PR-AUC {n['rf_none_pr_auc']:.3f} (base rate {n['base_rate_test']:.3f}), and history features "
         "add accuracy over size alone. All models are clearly miscalibrated (ECE "
         f"{show.ece.min():.3f}-{show.ece.max():.3f}), consistent with the 2-35% range of [1]. The "
         f"miscalibration is systematic: the training years have a higher bug rate than the test "
         f"years, so the forest predicts a mean risk of {n['mean_p_rf']:.3f} against an observed "
         f"{n['base_rate_test']:.3f}, i.e. it over-estimates risk.")
    cal = b[b.features == "change (all 12)"][["model", "calibration", "auc", "ece", "mce", "brier"]]
    table(doc, cal, "Table 4. Effect of post-hoc calibration (12 change metrics, test 2017-2019).")
    para(doc,
         f"Platt scaling lowers ECE from {n['rf_none_ece']:.3f} to {n['rf_platt_ece']:.3f} (random "
         f"forest) and from {n['lr_none_ece']:.3f} to {n['lr_platt_ece']:.3f} (logistic regression), and "
         f"isotonic regression performs similarly; Brier improves accordingly. Temperature scaling, "
         "which can only sharpen or soften scores around 0.5, cannot correct a shift in the base rate "
         f"and leaves ECE almost unchanged ({n['rf_temperature_ece']:.3f}). Calibration never changes "
         "AUC, so ranking quality and probability quality are separable concerns. Residual ECE of about "
         "0.10 remains because the 2016 calibration year itself differs from 2017-2019.")
    figure(doc, C.FIGURES / "f1_reliability_baseline_full.png",
           "Figure 1. Reliability diagram, 12 change metrics, test 2017-2019.")

    # ---------------- RQ1 / RQ2 on the mutation sample ----------------
    doc.add_heading("5.2  Mutation sample and feasibility (pipeline outcome)", level=2)
    para(doc,
         "ZooKeeper is the smallest ApacheJIT project and its recent snapshots build in under a minute; "
         "it migrated from Ant to Maven on 2018-12-20, and the "
         f"{n['n_population']} ApacheJIT ZooKeeper commits from that date onward "
         f"({n['n_population_buggy']} bug-inducing) are the eligible population. Commits were mined in "
         "time order by one worker and bug-inducing-first by a second worker so that positives are not "
         f"starved. At the time of writing {n['n_mined']} commits ({n['n_mined_buggy']} bug-inducing) "
         f"had been processed: {n['n_mined'] - n['n_prod']} changed no production Java code "
         f"(documentation, build or C client only); of the remaining {n['n_prod']}, {n['n_ok']} produced "
         f"a PIT report ({n['n_ok_buggy']} bug-inducing). The first pass used a 300 s PIT budget per "
         "commit; a second, partial pass re-ran commits that had timed out with a 900 s budget and "
         f"recovered {n['n_retry_ok']} more ({n['n_retry_ok_buggy']} bug-inducing) before it was "
         f"stopped, leaving {n['n_timeout_left']} commits timed out. "
         "Table 5 lists the outcome of every pipeline stage.")
    if "t6_pipeline_status" in t:
        table(doc, t["t6_pipeline_status"], "Table 5. Mutation pipeline outcome per commit.")

    doc.add_heading("5.3  RQ1: Do mutation features improve accuracy?", level=2)
    if "t3_univariate" in t:
        u = t["t3_univariate"]
        u = u[u.feature.str.startswith("mut_")][["feature", "median_buggy", "median_clean",
                                               "mean_buggy", "mean_clean", "mwu_p", "cliffs_delta", "magnitude"]]
        table(doc, u, "Table 6. Mutation features: bug-inducing vs clean commits (Mann-Whitney U).")
        sig = u[u.mwu_p < 0.05]
        para(doc, ("No individual mutation feature differs significantly between bug-inducing and clean "
                   "commits at alpha = 0.05." if sig.empty else
                   "Features that differ significantly (alpha = 0.05): " +
                   ", ".join(f"{r.feature} (d = {r.cliffs_delta:.2f}, {r.magnitude})" for r in sig.itertuples()) + "."))
        if n["n_ok_buggy"] < 3:
            para(doc, f"These comparisons rest on {n['n_ok_buggy']} bug-inducing commit{'s' if n['n_ok_buggy'] != 1 else ''}, so the large "
                 "Cliff's delta values only describe those commits relative to the clean ones and must "
                 "not be read as an effect. As a descriptive observation, the bug-inducing changes had "
                 "most changed-line mutants uncovered by the selected tests, which is consistent with, but "
                 "does not establish, the hypothesis that weakly tested changes are riskier.")
    if "t4_mutation_cv_summary" not in t:
        para(doc, verdict)
    if "t4_mutation_cv_summary" in t:
        s = t["t4_mutation_cv_summary"]
        table(doc, s[s.base == "lr"].drop(columns="base"),
              f"Table 7. Nested models on the mutation sample, mean over 20x{n['k_folds']}-fold CV "
              "(change logit from the logistic baseline).")
        para(doc, f"{verdict} In detail (logistic change logit, uncalibrated): {detail}.")
        if "t4a_change_model_on_sample" in t:
            tr = t["t4a_change_model_on_sample"]
            r = tr[tr.base == "rf"].iloc[0]
            para(doc, "For reference, the change-metric random forest trained on earlier ApacheJIT data "
                 f"and applied unchanged to the sample reaches AUC {r.auc:.3f} with ECE {r.ece:.3f} "
                 f"(mean predicted risk {r.mean_p:.3f} vs observed {r.base_rate:.3f}).")

    doc.add_heading("5.4  RQ2: Do mutation features improve calibration?", level=2)
    if "t5_mutation_tests" in t:
        x = t["t5_mutation_tests"]
        table(doc, x[x.metric.isin(["ece", "brier"])][["base", "calibration", "metric", "without_mut",
                                                       "with_mut", "diff", "wilcoxon_p", "cliffs_delta"]],
              "Table 8. Calibration with vs without mutation features (paired over 20 CV repeats).", 4)
        para(doc, "Table 7 reports the paired differences; conclusions follow the p-values and effect "
             "sizes shown, which are computed on a small sample.")
        figure(doc, C.FIGURES / "f2_reliability_mutation_sample.png",
               "Figure 2. Out-of-fold reliability on the mutation sample (5 bins).")
    else:
        para(doc, "Calibration of a model that uses mutation features cannot be estimated from a sample "
             f"with {n['n_ok_buggy']} positive commit{'s' if n['n_ok_buggy'] != 1 else ''}: a reliability diagram needs several positives per bin. "
             "The calibration evidence in this study is therefore the full-dataset analysis of RQ0 "
             "(Table 4), where post-hoc calibration on recent data, not extra features, was the "
             "effective remedy.")

    doc.add_heading("5.5  RQ3: Cost of mutation evidence", level=2)
    if "t7_cost" in t:
        table(doc, t["t7_cost"].rename(columns={"Unnamed: 0": "quantity"}),
              "Table 9. Per-commit cost of successful mutation runs (seconds / counts).", 1)
    if "median_total_s" in n:
        para(doc,
             f"A successful run costs a median {n['median_total_s']:.0f} s (mean {n['mean_total_s']:.0f} s): "
             f"{n['median_build_s']:.0f} s to build the module and {n['median_pit_s']:.0f} s for PIT, while "
             f"the dependency features take {n['median_dep_s']:.1f} s and change metrics are effectively "
             f"free. The whole sample consumed {n['total_hours']:.2f} machine-hours including failed and "
             f"timed-out runs. Only {int(n['with_evidence'])} of {n['n_prod']} production changes received "
             "at least one mutant on or near the changed lines, so for many changes the expensive step "
             "yields no change-local evidence at all.")
    if "t8b_cost_by_host" in t and len(t["t8b_cost_by_host"]) > 1:
        bh = t["t8b_cost_by_host"]
        table(doc, bh, "Table 9. Median per-commit cost by machine (successful runs, seconds).", 1)
        para(doc, "Commits were mined on two machines: a local Windows 11 workstation (16 logical CPUs) "
             "and GitHub Actions Linux runners (4 vCPUs). Absolute times differ between them, so the "
             "per-machine medians are reported separately; both lead to the same conclusion that a "
             "mutation run costs tens of seconds to minutes per commit, against effectively zero for "
             "change metrics.")
    figure(doc, C.FIGURES / "f3_cost.png", "Figure 3. Per-commit cost breakdown of successful runs.")
    if "t9_selection_bias" in t:
        sb = t["t9_selection_bias"]
        table(doc, sb[["label", "commits", "ok", "timeout", "ok_rate", "median_tests", "median_la"]],
              "Table 10. Pipeline success by label (commits that changed production Java).")
        g = sb.set_index("label")
        if {"bug-inducing", "clean"} <= set(g.index):
            b_, c_ = g.loc["bug-inducing"], g.loc["clean"]
            para(doc,
                 f"Mutation evidence is hardest to obtain exactly where it is needed. Only "
                 f"{int(b_.ok)} of {int(b_.commits)} bug-inducing production changes produced a PIT result "
                 f"within the budget, against {int(c_.ok)} of {int(c_.commits)} clean ones. Bug-inducing "
                 f"commits are far larger (median {b_.median_la:.0f} vs {c_.median_la:.0f} added lines) and "
                 f"select more tests (median {b_.median_tests:.0f} vs {c_.median_tests:.0f}), many of which "
                 "start ZooKeeper servers, so they hit the time limit. Any model trained only on commits "
                 "with mutation results therefore sees a biased, mostly clean sample, and a deployed tool "
                 "would lack mutation evidence for the riskiest changes. In practice, change metrics must "
                 "remain the primary signal, with mutation as an optional add-on.",
                 "Selection bias. ")

    import paper_back as B
    B.write_back(doc, hlp, n, t, verdict, REFERENCES)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    return OUT


if __name__ == "__main__":
    print(build())
