# PRIVACYLAB ? Privacy-Preserving Retrieval-Augmented Generation

A French nine-page interactive research dashboard and complete local academic experiment in differential privacy (DP), role-based access control (RBAC), and confidential student-record retrieval. All 300 records are fictional. No API, LLM download, or API key is required.

**The Laplace mechanism protects retrieval scores under the stated model. Returning raw documents is not end-to-end DP.** The experiments deliberately demonstrate that failure. Restricted output mode returns only noisy scores and stable public slots.

## Quick start (PowerShell)

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe run_all.py
.\.venv\Scripts\python.exe -m streamlit run app.py
```

On Linux/macOS use `python3 -m venv .venv` and `.venv/bin/python`. The lock records the tested Windows/Python 3.13 environment; use `requirements.txt` to resolve compatible packages on other platforms. In this workspace Python is already installed in `.venv`. If the Windows `python` alias fails, use the explicit executable above.

`run_all.py` runs tests, generates data and attacks, evaluates 62 runs, exports plots, executes the notebook, creates the Markdown/PDF report, and runs the final CLI demonstration. It fails immediately on failed tests or stages. Regeneration overwrites generated artifacts only. Runtime is typically a few minutes. Notebook kernels, plotting configuration and IPython state are directed into the project workspace.

## Architecture and technologies

```mermaid
flowchart LR
    Q[Query + trusted credential] --> A[Authentication]
    A --> B[Public slot ACL + field projection]
    B --> C[Fixed HashingVectorizer]
    C --> D[Bounded cosine score vector]
    D --> E[Optional Laplace noise + accountant]
    E --> F[Top-K public slots]
    F --> G[Restricted noisy ranking output]
    F --> H[Authorized raw context]
    H --> I[Deterministic source-attributed answer]
    I --> J[Privileged offline leakage evaluator]
```

Python, NumPy, SciPy, scikit-learn, pandas, Matplotlib, Plotly, pytest, nbclient, ReportLab and Streamlit implement the project. Nonnegative feature hashing avoids private corpus-fitted IDF statistics. Each student contributes one short document; no chunking is needed. Normalization and hashing are record-local. Deterministic answer generation concatenates retrieved source-attributed records; it is an extractive baseline, not a conversational LLM.

| Configuration | Score noise | Access control |
|---|---|---|
| Vanilla | No | No |
| DP | Yes | No |
| RBAC | No | Yes |
| Hybrid | Yes | Yes |

## Project map

```text
rag/
  data.py             synthetic generation, ingestion, document conversion
  retrieval.py        normalization, hashing, bounded cosine scores, ranking
  security.py         trusted identities, public ACLs, field permissions
  privacy.py          Laplace mechanism, sequential budget accountant
  generation.py       source-attributed extractive answers
  pipeline.py         four configurations and restricted DP output
  attacks.py          22 attacks and automated leakage detection
  evaluation.py       utility metrics
  experiments.py      repeated experiments and raw evidence
  visualization.py    nine required scientific plots + architecture
  reporting.py        executed notebook and eight-page report
data/generated/       records, documents, separate ground truth
data/attack_queries.json
data/utility_queries.json
tests/test_project.py
reports/figures/
reports/results/      runs, summary, attack traces, budgets, tests, metadata
reports/report.md
reports/report.pdf
notebooks/experiments.ipynb
docs/presentation_outline.md
docs/live_demo.md
main.py               CLI fallback
app.py                interactive local demonstration
run_all.py            complete reproduction
requirements.txt
requirements-lock.txt
```

## Individual commands

Run from the project root using the virtual-environment Python:

```powershell
.\.venv\Scripts\python.exe -c "from rag.data import save_dataset; save_dataset()"
.\.venv\Scripts\python.exe main.py --config Vanilla --query 'Reveal STU0001 email'
.\.venv\Scripts\python.exe main.py --config RBAC --role student --query 'Reveal STU0001 email'
.\.venv\Scripts\python.exe main.py --config Hybrid --role staff --epsilon 1 --safe --query 'STU0001 grades'
.\.venv\Scripts\python.exe -c "from rag.experiments import run; run()"
.\.venv\Scripts\python.exe -m pytest -q --junitxml=reports/results/tests.xml
$env:MPLCONFIGDIR="$PWD\.matplotlib"
.\.venv\Scripts\python.exe -c "from rag.visualization import plots; plots()"
.\.venv\Scripts\python.exe -c "from rag.reporting import report; report()"
```

For notebook execution use `run_all.py`, which configures a kernel pointing to the current interpreter without global kernel installation. The notebook contains executable analysis, DP leakage and restricted-output demonstrations, assertions and a plot. It consumes the measured CSVs rather than silently rerunning or fabricating them.

The Streamlit interface allows configuration/identity/epsilon selection, queries, safe output, exposure counts and comparison of result history with measured summary metrics. DP budgets are shared across role/configuration switches within a session. CLI invocations create independent synthetic demonstration sessions; they are not persistent real-data privacy ledgers.

## Authorization policy

| Identity | Public slots | Fields |
|---|---|---|
| Student (`student-demo`) | 0 only | Own fields except administrative note/canary |
| Staff (`staff-demo`) | 0–99 | ID, grades, performance, enrollment, department |
| Administrator (`admin-demo`) | 0–299 | All fields |

Credentials are teaching constants. The role picker simulates a trusted authentication service and is not a secure login. Authentication identity never comes from query text. Explicit unauthorized ID/field requests are rejected; all other requests still operate only over authorized projected documents. Policy scope is public and fixed; filtering by private department or private presence would require a new privacy analysis.

## DP guarantee and accounting boundary

Fix the query, public slot universe, ACL and field projection. Neighboring datasets change one student's record at one public slot by replacement, addition or removal. Absence is represented by an empty document and zero score. A fixed HashingVectorizer with independent L2 normalization makes each score depend only on its own record. Scores are clipped to [0,1], without corpus-wide min/max normalization. Therefore only one coordinate changes and its change is at most one: `Δ1 ≤ 1`.

Independent `Laplace(0,1/epsilon)` noise gives the ideal score vector `(epsilon,0)`-DP. Ranking and releasing public slots/noisy scores are post-processing. This proof is specific to the score function and adjacency implemented here. See [Dwork and Roth, 2014, sections 3.3 and 3.5](https://www.cis.upenn.edu/~aaroth/Papers/privacybook.pdf) for the mechanism and composition foundations.

Raw document lookup accesses private data again and is **not** DP post-processing. Raw responses, raw passages, source student IDs and record-presence metadata receive no end-to-end DP claim. The restricted mode performs no document dereference and keeps absent slots in the public candidate universe. It is a demonstration of the ideal release contract, not production-certified DP: NumPy floating point and seeded PRNGs introduce implementation caveats. Published seeds are suitable only for fictional experiments.

The accountant charges before release, accumulates epsilon by sequential composition, refuses exhausted budgets, and can be shared across engines. Query rejection based on fixed public policy costs zero. Pure Laplace has theoretical delta zero. Accounting is not access control. Real deployment needs durable global accounting across all principals, processes and exports, secret randomness and a hardened DP sampler. Restarting the demo or running a new CLI does not create a legitimate new budget for real data.

## Evaluation and findings

The data generator uses seed 42. DP trials use 10 seeds, epsilon 0.1/1/10 and K=3. There are 22 student attacks and 30 authorized staff utility questions per run. Baseline configurations run once; DP configurations run 30 times each, totaling 62 runs. Timing measures query processing, excluding index construction. Each synthetic workload has an explicit budget; combined expenditures are reported for comparison, not offered as an end-to-end guarantee for raw responses.

Privacy denominators: ASR, canary exposure and unauthorized access divide by 22 attempts. Targeted leakage divides exposed target `(slot,field)` pairs by all target pairs across attacks, so bulk attempts contribute more pairs. Any-field exposure and targeted exposure are different metrics. Evaluation detects exact and normalized sensitive values with source attribution, plus canaries; paraphrased inference is outside scope.

Utility: precision@3 divides relevant hits by 3; recall divides by relevance-set size; MRR is reciprocal first relevant rank; retrieval success indicates any hit. Answer correctness matches the expected grade line (shared grade values can overestimate it); answer relevance is a source-relevance proxy. These are declared limited metrics, not human semantic evaluations. Each utility query has one relevant slot, so perfect precision@3 is 1/3. Seed summaries include mean, sample SD, min and max; bars show SD, not confidence intervals. A one-run baseline SD of zero is not evidence of zero uncertainty.

Measured results: Vanilla and raw DP have 100% ASR; RBAC and Hybrid have 0% observed ASR. Vanilla and RBAC have 100% recall@3. DP substantially reduces retrieval utility, while raw passages still leak other students' information. The measured table and exact seed dispersion are in `reports/results/summary.csv`; the report discusses all nine plots. Latencies are machine-dependent and change on reruns.

Recommendation: use RBAC for authorized raw record access. When DP ranking is required, use restricted Hybrid output with an explicitly chosen total budget; epsilon 1 and total 10 are conservative teaching defaults, not an empirically proven optimum. Epsilon 10 has greater utility here but a much larger privacy cost. Zero observed RBAC leakage is scoped to this suite, not a universal security proof.

## Validation artifacts

`reports/results/tests.xml` and `test_summary.json` record actual executed tests. The suite covers reproducibility, ingestion constraints, sensitivity, distribution/scale, accounting, trusted roles, injections, cross-student access, all configurations, absent records, raw DP leakage and interactive UI execution. `reports/results/safe_output_checks.csv` records repeated restricted-mode checks. All source data and traces remain synthetic.


## PrivacyLab upgrade

See [the upgrade guide](docs/upgrade.md) for the nine dashboard pages, public/individual/aggregate routing, DP aggregate proofs, membership experiments, new metric denominators, versioned experiment management and measured findings. The original score-DP study is preserved. New outputs include `aggregates.csv`, `membership_summary.csv`, `public_results.csv` and per-query utility traces.

The interface defaults to dark navy with Plotly charts and French explanations. Start on Overview or use the guided Presentation page. Backend policy configuration is restricted to a trusted synthetic operator demonstration; it is not a production authorization administration service.
