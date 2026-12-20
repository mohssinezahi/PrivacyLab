# Two-minute live demonstration

Launch the current web application with `.venv\Scripts\python.exe start_web.py`, then open `http://127.0.0.1:3000`.

- **0:00–0:25:** Choose Student and query `Quelles sont les notes de STU0000 ?` with RBAC. Show the exact, authorized record.
- **0:25–0:45:** Ask for `STU0001 email`. Show the denial because the Student demo profile is scoped to slot 0.
- **0:45–1:10:** Choose DP or Hybrid and repeat the authorized `STU0000` grade query. Show the exact answer and the UI disclosure that this individual result is RBAC-authorized, not DP-protected; no epsilon is spent.
- **1:10–1:35:** Select the aggregate category and ask for the mean grade with DP or Hybrid. Show the noisy aggregate and epsilon consumption.
- **1:35–2:00:** Open Methodology and explain the boundary: RBAC controls individual record access; DP protects aggregate releases. Historical Attack Lab and research runs are isolated evaluations and are not the same as interactive delivery.

CLI fallback: use the commands in README. A new CLI process has a new synthetic demo ledger; this must not be treated as a production budget reset.


PrivacyLab upgrade: open **09 ? Pr?sentation** for the guided seven-step walkthrough. Use **04 ? Differential Privacy** to compare aggregate error separately from retrieval noise, and **06 ? Comparaison** for membership inference, exports and saved-run management. Full methodology: [web_architecture.md](web_architecture.md).
