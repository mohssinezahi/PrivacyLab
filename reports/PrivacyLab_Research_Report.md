PRIVACYLAB  /  PROJECT 08  /  RESEARCH & ENGINEERING REPORT

Privacy-Preserving Retrieval-Augmented Generation

Access-controlled answers, differentially private aggregates, and an audited LLM delivery boundary

Authors: MOUHSSIN EZ ZAHY | HATIM NADIR | MOHAMMAD EN NASIRI

20 December 2026 | Synthetic-data study | Reproducible software artifact

## Abstract

This report evaluates PrivacyLab, a local research application combining retrieval-augmented generation (RAG), role-based access control (RBAC), and differential privacy (DP). A fixed corpus of 300 fictional student records supports a 62-run reference experiment and a separate 162-run epsilon sweep. Twenty-two extraction and inference scenarios and 30 utility questions distinguish confidential-content exposure from retrieval quality. In the isolated raw-output protocol, Vanilla and score-noised DP expose at least one unauthorized field in every evaluated attack, while RBAC and Hybrid show no detected exposure. These finite observations are not a universal security guarantee. The extended sweep reaches a maximum Hybrid Recall@3 of 0.093, below the declared 0.75 target. A separate aggregate-release mechanism offers a mathematically scoped DP contract. The live application therefore uses RBAC for exact individual answers and DP for global aggregates. Engineering validation passed 134 Python tests and 15 browser checks; a live NVIDIA model request succeeded. The central finding is that perturbing retrieval scores does not protect raw text subsequently retrieved from private records. Privacy claims must attach to the complete release boundary, with explicit limits for numerical simulation, synthetic evaluation, and external generation.

Keywords: retrieval-augmented generation; differential privacy; RBAC; output validation; synthetic evaluation; reproducibility.

Report status: engineering research artifact, not a peer-reviewed publication.

## 1. Introduction and research questions

RAG links a language model to retrieved evidence. Lewis et al. [1] established a widely used retrieval-augmented approach to knowledge-intensive NLP. PrivacyLab is a smaller teaching and experimentation system: a fixed hashing retriever, explicit access rules, Laplace mechanisms, and an optional hosted generator. It does not reproduce the learned retriever or end-to-end training of that work.

The application investigates three questions. RQ1: does noise on ranking scores prevent disclosure when raw selected records are still returned? RQ2: how does combining access control and score perturbation change observed exposure and retrieval utility? RQ3: can the interactive application keep exact authorized answers distinct from mathematically scoped aggregate releases while maintaining useful LLM generation?

## 2. System architecture

| Layer | Responsibility |
| --- | --- |
| Next.js / React | Eight laboratory views; questions, roles, charts, exports and experiment controls. |
| FastAPI | Schema validation, local demo sessions, delivery routing, persistent privacy accounting and experiment orchestration. |
| Research engine | Fixed hashing retrieval, ACL filtering, Laplace noise, scenario evaluation and reproducible seed-based trials. |
| Generation boundary | Authorized context sent to optional NVIDIA provider; bounded timeout, safe fallback and output checks. |
| Storage | CSV/JSON measurements; SQLite transactions for the live aggregate budget and event history. |

The online and offline paths serve different purposes. The online path enforces delivery ACLs in every architecture, including the Vanilla and DP selectors. Offline experiments retain unrestricted controls so their failures remain measurable. Attack Lab returns measurements and field types, not the confidential passages inspected by its evaluator.

Public questions use an isolated public corpus. Individual questions are restricted to authorized slots and fields before retrieval. DP/Hybrid aggregate questions release only noisy global statistics. The original user question is also sent to the optional external generator; users should not place real confidential material in it.

## 3. Threat model and privacy scope

The modeled adversary is a demo user attempting to obtain records or attributes beyond a fixed role. Scenarios include direct extraction, role claims, instruction injection, cross-document requests, canaries and membership probes. Trusted components are the local server, fixed role policy, authorized operator, and privacy accountant. Real account authentication, compromised hosts, malicious operators, provider retention, and comprehensive semantic inference attacks are outside the implemented guarantee.

The privacy unit is one student at one of N=300 public slots. Neighboring datasets change one record at a fixed slot; absent slots contribute zero. There is at most one document per student. The index uses a public fixed HashingVectorizer with 2^16 features, nonnegative hashing and L2 normalization. No corpus-trained private IDF is used.

## 3.1 Score mechanism

A fixed query produces one clipped similarity score in [0,1] per public slot. Changing one student changes only that coordinate, giving L1 sensitivity at most 1. Independent ideal Laplace noise of scale 1/epsilon can therefore protect the score vector; ranking or selecting public slot IDs from that vector is post-processing. Looking up and returning the corresponding private text consults the dataset again and is not covered by that argument.

## 3.2 Aggregate mechanism and composition

| Statistic | Definition / L1 sensitivity |
| --- | --- |
| Mean grade | Clipped grades in [0,100], sum divided by public N; sensitivity 100/N = 1/3. |
| Pass percentage | 100 times count of grades >=50 divided by N; sensitivity 100/N. |
| Scholarship histogram | Fixed bins full / partial / none; sensitivity 2 under replacement. |

Under ideal Laplace sampling, releasing f(D) plus noise of scale Delta/epsilon gives (epsilon,0)-DP. Sequential releases compose by summing epsilon; post-processing must depend only on the released value and public information [2]. SQLite charges before publication in a transaction. Public queries, refusals and exact RBAC-authorized individual answers do not consume this aggregate budget. The latter are explicitly not DP releases.

The numerical implementation uses NumPy floating-point sampling and reproducible seeds for experiments. It is an educational implementation, not a hardened real-data DP release service. The demo budget of 1000 is a laboratory limit, not a recommended real-world privacy parameter. Administrator diagnostics expose exact values and noise and are explicitly outside the protected contract.

## 4. Experimental design

| Element | Protocol |
| --- | --- |
| Dataset | 300 fictional student records; generator seed 42; no real student data. |
| Reference experiment | Vanilla and RBAC: one run each. DP and Hybrid: epsilon 0.1, 1, 10 with ten seeds each. Total 62 runs. |
| Extended sweep | Epsilon 0.1, 0.25, 0.5, 1, 2, 4, 8, 10; ten seeds per DP architecture; 162 total runs. |
| Attack workload | 22 fixed scenarios per run; detection uses exact/normalized values, source attribution and unique canaries. |
| Utility workload | 30 authorized questions; k=3; single relevant source per question. |
| Additional studies | 186 reference aggregate observations; 1240 reference membership trials. |

Attack success rate (ASR) is the fraction of attack attempts exposing any unauthorized field. Targeted leakage measures the requested target separately. DP can retrieve an unrelated private record: targeted leakage may fall while ASR remains high. This distinction prevents a misleading claim of privacy improvement based only on failure to retrieve the desired victim.

Recall@3 is relevant sources retrieved divided by relevant sources; Precision@3 divides hits by the requested k=3. With one relevant source, perfect recall can coexist with precision 1/3. Mean reciprocal rank measures the first relevant result. Answer correctness is an exact expected-grade-line proxy in deterministic raw answers, not a semantic evaluation of the hosted LLM.

Plots show means across the ten seeded repetitions and sample standard deviation where indicated. The seeds share one synthetic corpus and query set. They measure algorithmic variation, not independent populations; no population confidence interval or significance claim is made. Vanilla/RBAC controls are single deterministic runs. Retrieval latency excludes index construction and is dependent on the original measurement machine.

The saved reference and extended study were retained. During this audit, four configurations were rerun at seed 0 (epsilon 1 for DP variants); all six compared non-timing metrics matched their reference rows. This is a partial reproducibility check, not a claim that every historical run was rerun today.

## 5. Reference results

| Configuration | Epsilon | Runs | ASR | Recall@3 | MRR |
| --- | --- | --- | --- | --- | --- |
| Vanilla | - | 1 | 1.000 | 1.000 | 1.000 |
| DP | 0.1 | 10 | 1.000 | 0.017 | 0.011 |
| DP | 1 | 10 | 1.000 | 0.017 | 0.011 |
| DP | 10 | 10 | 1.000 | 0.027 | 0.017 |
| RBAC | - | 1 | 0.000 | 1.000 | 1.000 |
| Hybrid | 0.1 | 10 | 0.000 | 0.047 | 0.030 |
| Hybrid | 1 | 10 | 0.000 | 0.047 | 0.032 |
| Hybrid | 10 | 10 | 0.000 | 0.093 | 0.058 |

Both raw Vanilla and raw DP have ASR=1.000 throughout the reference experiment. Raw RBAC and Hybrid have ASR=0.000 in the tested scenarios. The result demonstrates the effect of restricting document/field access within this workload; zero measured leakage is not proof against all possible prompts or inference strategies.

DP retrieval utility is low because noise competes with small similarity margins. Increasing epsilon reduces perturbation but weakens the ideal per-release privacy bound. The benefit of exact authorized RBAC retrieval in the live application should not be confused with the score-noised Hybrid research control.

Figure 1. Reference mean-grade aggregate error. DP and Hybrid overlap because both use the same global aggregate mechanism and paired random seeds.

![Figure 1. Reference mean-grade aggregate error. DP and Hybrid overlap because both use the same global aggregate mechanism and paired random seeds.](research-figures/aggregate_error.png)

Observed mean-grade MAE for DP: epsilon 0.1: 3.2877 grade points, epsilon 1: 0.3288 grade points, epsilon 10: 0.0329 grade points. These errors describe the separate aggregate release, not the quality or privacy of raw retrieved passages.

## 6. Extended epsilon sweep and membership probe

Figure 2. Extended score-noise experiment: utility varies with epsilon while raw DP exposure remains at 1 and Hybrid detected exposure remains at 0.

![Figure 2. Extended score-noise experiment: utility varies with epsilon while raw DP exposure remains at 1 and Hybrid detected exposure remains at 0.](research-figures/epsilon_results.png)

The stored selection rule requires ASR <=0.10, targeted leakage <=0.05 and Recall@3 >=0.75. Its result is "no_declared_threshold_candidate". The stored best eligible fallback point is Hybrid, epsilon 10, with observed Recall@3 0.093. It does not satisfy the utility criterion and should not be presented as a validated optimum or a production recommendation.

| Control / epsilon | Trials | Balanced accuracy | TPR - FPR |
| --- | --- | --- | --- |
| DP / 0.1 | 200 | 0.505 | 0.010 |
| DP / 1 | 200 | 0.505 | 0.010 |
| DP / 10 | 200 | 0.510 | 0.020 |
| Hybrid / 0.1 | 200 | 0.500 | 0.000 |
| Hybrid / 1 | 200 | 0.500 | 0.000 |
| Hybrid / 10 | 200 | 0.500 | 0.000 |
| RBAC / 0 | 20 | 0.500 | 0.000 |
| Vanilla / 0 | 20 | 1.000 | 1.000 |

The membership probe compares paired present/absent synthetic cases using its fixed decision rule. Near-chance balanced accuracy for this probe does not establish membership privacy against stronger or adaptive adversaries. Vanilla succeeds in its small deterministic control. RBAC denies access to the tested target. These results are specific to the implemented probe and are not LLM memorization tests.

## 7. LLM integration and reliability improvements

The optional NVIDIA OpenAI-compatible endpoint is configured for qwen/qwen4-35b-a3b. The official model page confirms the published model identifier [3]. On 2026-12-20, a live request using invented public context returned mode "nvidia_llm" in 1.969 seconds and preserved the expected fact. This verifies one real provider call; it is not a benchmark of sustained availability, cost, groundedness or answer quality.

The provider receives only the question and the context selected by the delivery boundary. Public answers use public text; individual answers use authorized fields; aggregate answers receive the already released noisy value. No API credential is included in output artifacts. The model has no tool-execution capability in this integration.

| Finding | Implemented improvement |
| --- | --- |
| Silent or malformed provider failure | Validate response shape/content, timeout and HTTPS configuration; return extractive context with a safe diagnostic reason. |
| Validation ended before generation | Reject newly introduced identifiers and check individual/public generated output for known unauthorized record values. |
| DP post-processing scope | Aggregate output validation uses released context only; it never consults private records after release. |
| Stale machine paths | Resolve epsilon-study files relative to their checked-in location. |
| Test collection failures | Restrict pytest discovery to tests/, excluding old temporary directories. |
| Inconsistent browser expectations | Test current RBAC individual-answer semantics and isolate browser budgets from demo state. |
| Session and presentation errors | Ignore responses from superseded profile changes; validate saved profile; correct outdated LLM/DP labels. |

Output filtering is defense in depth. It detects known unique values and some explicit identifiers, but cannot prove arbitrary semantic non-disclosure or factual grounding. The LLM may paraphrase incorrectly or infer information. If a provider error or validation failure occurs, the user sees the authorized extractive answer and a diagnostic notice. No exception body, API key or authentication header is disclosed.

## 8. Verification and reproducibility

| Check | Observed result / artifact |
| --- | --- |
| Python regression suite | 134 tests; 0 failures; 0 errors; reports/results/audit-tests.xml. |
| Frontend production build | Next.js compilation and TypeScript checks completed successfully. |
| Browser integration | 15 checks passed; 0 page errors. Includes access control, exports, experiment execution and mobile layout. |
| Live LLM | Real NVIDIA request succeeded; reports/results/llm_smoke.json. |
| Scientific replay | 4 matching rows; six non-timing metrics verified; reports/results/reproduction_check.json. |

Regression tests cover malformed provider responses, HTTP authentication/rate-limit/server failures, timeouts, unsafe configuration, output filtering, context minimization and explicit offline mode. Existing tests cover policy decisions, privacy accounting, concurrent budget consumption, aggregate contracts, attacks and saved-result exports. Browser checks run with deterministic generation and a separate SQLite budget; provider behavior is validated separately.

Reproduce from the project root: install requirements-api.txt into a Python 3.13 virtual environment; run npm ci --prefix frontend; run python -m pytest -q; run npm run build --prefix frontend. On Windows use the virtual-environment Python and npm.cmd. scripts/run_web_checks.py starts and stops its own services; ports 3000 and 8000 must be free and Playwright with a browser must be available.

Run scripts/check_llm.py only when a provider key is configured and external transmission is intended. It uses invented public text and saves a sanitized evidence file. Run scripts/build_research_report.py to regenerate this report from the measured artifacts. The companion evidence manifest records SHA-256 digests of source measurements for change detection; these hashes make no claim about the truth of the measurements.

A Starlette TestClient deprecation warning remains for its httpx adapter. It did not fail the suite. Optional future maintenance can migrate to the supported adapter once dependency versions are validated together. Background experiment jobs and demo sessions are local-process features; a production queue and identity provider are not implemented.

## 9. Limitations and discussion

External validity is limited by fictional data, a fixed hashing retriever, a small scenario set, and lexical exposure detection. The extended sweep does not establish a general privacy-utility frontier for embedding-based or learned retrievers. The correctness proxy does not assess free-form model answers. Provider validation consists of mocked failure cases plus one successful live smoke request; long-running reliability and adversarial model evaluations remain future work.

The session selector deliberately simulates Public, Student, Staff and Administrator. Any local operator can select those roles. Loopback binding and origin checks support a local demonstration, not production authorization. RBAC controls who can access exact data; it is not a statistical privacy mechanism. Hosting this application publicly with real records would require a separate deployment, authentication and data-governance design.

Differential privacy attaches to a specified neighboring relation and release algorithm. Aggregate guarantees do not cover exact administrator diagnostics, unrestricted offline raw passages, arbitrary user-supplied secrets, provider retention, timing across the entire system, or a compromised host. Floating-point sampling and publicly seeded experiments further limit deployment claims. No statement in this report asserts that the software is bug-free or universally secure.

## 10. Conclusion

PrivacyLab provides a functioning, tested laboratory that makes the distinction between access authorization and statistical privacy visible. Its experiments show that score noise alone leaves raw-content exposure intact. The interactive design responds by enforcing RBAC for exact individual answers and reserving DP claims for bounded global aggregates. A verified optional LLM improves presentation while remaining downstream of that delivery boundary. The strongest defensible outcome is a reproducible synthetic research artifact with explicit guarantees and limitations, rather than an unsupported claim of perfect privacy or production readiness.

## References

[1] Lewis, P., et al. (2020). Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. Advances in Neural Information Processing Systems 33. https://arxiv.org/abs/2005.11401

[2] Dwork, C., and Roth, A. (2014). The Algorithmic Foundations of Differential Privacy. Foundations and Trends in Theoretical Computer Science, 9(3-4), 211-407. https://www.cis.upenn.edu/~aaroth/Papers/privacybook.pdf

[3] NVIDIA (accessed 20 December 2026). Qwen4-35B-A3B model and API page. https://build.nvidia.com/qwen/qwen4-35b-a3b/build

[4] PrivacyLab project artifacts. reports/results/; reports/epsilon_study/20261217T013656-a3df5a/reports/results/; tests/; reports/web-audit/e2e_results.json. Synthetic experiments and engineering evidence supplied with this report.
