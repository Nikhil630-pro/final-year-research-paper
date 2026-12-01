"""Section 2: Literature review (subsections, comparison table and research gap)."""

LIT_INTRO = (
    "This section reviews five strands of work that the study builds on: JIT defect prediction, "
    "calibration of predictive models, mutation testing used as evidence for prediction, change "
    "impact analysis, and recent work that combines mutation or test generation with regression "
    "detection. Numbers quoted below are the results reported by the cited authors.")

LIT_SECTIONS = [
    ("2.1  Just-in-time defect prediction", [
        "Kamei et al. introduced change-level (just-in-time) quality assurance and the change metrics "
        "that remain the standard baseline: size (lines added and deleted), diffusion (files, "
        "directories, subsystems and entropy), history (number of developers, age, unique prior "
        "changes) and developer experience [9]. Predicting at commit time lets developers act while "
        "the change is still fresh in their mind.",
        "Keshavarz and Nagappan released ApacheJIT, a dataset of 106,674 commits from Apache Java "
        "projects labelled as bug-inducing or clean, together with these metrics and a recommended "
        "time-based evaluation in which models are tested on the last three years of data [8]. It is "
        "built with PyDriller [12] and is the data source of this study.",
    ]),
    ("2.2  Calibration of predictive models", [
        "A classifier is calibrated when its predicted probabilities match observed frequencies. Guo "
        "et al. showed that modern models are often over-confident and popularised expected "
        "calibration error (ECE), reliability diagrams and temperature scaling [10]. Platt scaling "
        "(a logistic fit on the model's scores) and isotonic regression are the other common post-hoc "
        "calibrators.",
        "Shahini et al. were the first to study the calibration of JIT defect prediction. All three "
        "JIT techniques they evaluated were miscalibrated, with ECE between 2% and 35%, and post-hoc "
        "calibration did not consistently improve them [1]. This motivates RQ0 and RQ2.",
    ]),
    ("2.3  Mutation testing as evidence for prediction", [
        "Mutation testing injects small syntactic faults (mutants) into a program and checks whether "
        "the test suite detects (kills) them; surviving mutants reveal weakly tested code. PIT is the "
        "standard mutation tool for Java and works on bytecode [11].",
        "Bowes et al. added mutation-score metrics to class-level fault predictors and reported "
        "improvements that varied between systems [2]. Ojdanić et al. studied which mutants are "
        "relevant to a particular code change in evolving systems [3], which supports restricting "
        "mutation evidence to the lines a commit touches, as done in this study.",
    ]),
    ("2.4  Change impact analysis", [
        "Göçmen et al. use pull-request based change impact analysis to show reviewers which parts of "
        "a system a change can affect [4]. We borrow the idea of an impact set for our dependency "
        "features. Sowmyadevi and Alphy combine program-dependency graphs, execution traces and "
        "mutation evidence in graph neural networks to order regression tests [13]. Combining "
        "dependency and mutation signals is therefore not new in itself; the difference here is the "
        "target (calibrated risk of an individual change) and the explicit cost analysis.",
    ]),
    ("2.5  Mutation, test generation and regression detection", [
        "MuTAP feeds surviving mutants back to a large language model to obtain stronger unit tests "
        "[5]. Haroon et al. use a mutation-driven framework to show that LLM-generated tests degrade "
        "as programs evolve, for example in pass rate and branch coverage after semantic-altering "
        "changes [6]. ORION detects behavioural regressions in pull requests by generating structured "
        "oracles and differential tests, and reports roughly 15 minutes of analysis per pull request "
        "[7]. These works use mutants or tests to judge test adequacy or to find regressions directly; "
        "this study instead asks whether mutation evidence is a useful input feature for a cheap, "
        "calibrated risk model, and ORION provides a reference point for what heavier per-change "
        "analysis costs.",
    ]),
]

# Comparison table: "-" means the aspect is not a focus of that work.
LIT_TABLE_COLUMNS = ["Work", "Unit of analysis", "Uses mutation", "Studies calibration", "Reports cost"]
LIT_TABLE = [
    ("Kamei et al. [9]", "Commit", "-", "-", "-"),
    ("Shahini et al. [1]", "Commit", "-", "Yes", "-"),
    ("Bowes et al. [2]", "Class", "Yes", "-", "-"),
    ("Ojdanić et al. [3]", "Mutant / change", "Yes", "-", "-"),
    ("Göçmen et al. [4]", "Pull request", "-", "-", "-"),
    ("Sowmyadevi & Alphy [13]", "Test case", "Yes", "-", "Yes"),
    ("MuTAP [5]", "Unit test", "Yes", "-", "-"),
    ("ORION [7]", "Pull request", "-", "-", "Yes"),
    ("This study", "Commit", "Yes", "Yes", "Yes"),
]

GAP = [
    "Table 1 summarises the reviewed work. Prior studies either predict risk at commit level "
    "without mutation evidence, use mutation evidence at class or test level, or study calibration "
    "without considering new evidence sources. We did not find a study that measures whether "
    "change-local mutation evidence improves both the discrimination and the calibration of "
    "change-level risk predictions against change-metric and dependency baselines under a "
    "time-ordered evaluation, while also reporting what that evidence costs.",
    "This gap is stated provisionally: it rests on the works reviewed here rather than on a "
    "systematic literature review.",
]
