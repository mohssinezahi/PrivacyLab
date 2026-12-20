# Ten-minute academic presentation

1. **0:00–1:00 — Problem.** Confidential retrieval can expose student records. State the research question: do score privacy and authorization solve the same problem?
2. **1:00–2:00 — Architecture.** Show `reports/figures/architecture.png`. Explain one student per public slot, fixed hashing and deterministic generation.
3. **2:00–3:30 — Differential privacy.** Define neighboring datasets, bounded coordinates and sensitivity ≤1. Give Laplace scales 10, 1, 0.1. Explain sequential epsilon composition and the ideal delta-zero guarantee.
4. **3:30–4:30 — RBAC.** Show the student/staff/administrator permission matrix. Explain why a prompt cannot grant permissions and why field projection precedes scoring.
5. **4:30–5:30 — Protocol.** 300 synthetic records, 22 attacks, 30 utility questions, ten DP seeds and 62 runs. Distinguish any-field attack success from targeted leakage.
6. **5:30–7:00 — Results.** Show attack_success, utility_epsilon and canary figures. Vanilla/raw DP ASR is 100%; RBAC/Hybrid observed ASR is 0%. Baseline recall is 100%; noisy retrieval loses utility. Read exact means and SD from summary.csv.
7. **7:00–8:00 — Interpretation.** Show tradeoff and budget. Raw DP may leak a different student even when it misses the attack target. Raw lookup is a new private-data access, not DP post-processing.
8. **8:00–9:00 — Recommendation.** RBAC for authorized raw records; restricted Hybrid mode when a noisy ranking is the intended release. Present epsilon 1 / total 10 as a teaching policy choice with low utility, not a universal optimum.
9. **9:00–10:00 — Limitations and conclusion.** Synthetic templates, exact matching, proxy answer metrics, fixed public ACLs, finite-precision sampling and in-memory budgets. Point to executed tests, notebook and report. Close with the distinct guarantees of access control and score DP.

Speaker preparation: open `reports/report.pdf`, `reports/results/summary.csv` and the local Streamlit app. Figures are actual exported experiment outputs. Do not describe raw Hybrid answers as DP.


PrivacyLab upgrade: open **09 ? Pr?sentation** for the guided seven-step walkthrough. Use **04 ? Differential Privacy** to compare aggregate error separately from retrieval noise, and **06 ? Comparaison** for membership inference, exports and saved-run management. Full methodology: [upgrade.md](upgrade.md).
