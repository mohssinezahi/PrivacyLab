import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Image as PDFImage
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .experiments import run
from .research import run_research
from .visualization import plots


EPSILON_VALUES = [0.1, 0.25, 0.5, 1.0, 2.0, 4.0, 8.0, 10.0]
CONFIGURATIONS = ["Vanilla", "DP", "RBAC", "Hybrid"]


def run_epsilon_study(root=Path("."), seeds=range(10)):
    root = Path(root).resolve()
    study_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S") + "-" + uuid4().hex[:6]
    folder = root / "reports" / "epsilon_study" / study_id
    folder.mkdir(parents=True)

    seeds = list(seeds)
    frame = run(folder, seeds=seeds, configurations=CONFIGURATIONS, epsilons=EPSILON_VALUES)
    run_research(folder, seeds=seeds, configurations=CONFIGURATIONS, epsilons=EPSILON_VALUES)
    plots(folder)

    result_dir = folder / "reports" / "results"
    figures_dir = folder / "reports" / "figures"
    frame.to_json(result_dir / "epsilon_runs.json", orient="records", indent=2)
    frame.to_csv(result_dir / "epsilon_runs.csv", index=False)

    metric_columns = [
        "asr", "targeted_leakage_rate", "untargeted_leakage_rate",
        "canary_rate", "unauthorized_access_rate", "precision_at_k",
        "recall_at_k", "mrr", "answer_correctness", "answer_relevance",
        "retrieval_ms", "response_ms", "budget_consumed",
    ]
    summary = frame.groupby(["config", "epsilon"])[metric_columns].agg(["mean", "std"]).reset_index()
    summary.columns = ["_".join(c).strip("_") for c in summary.columns]
    summary.to_csv(result_dir / "epsilon_summary.csv", index=False)
    summary.to_json(result_dir / "epsilon_summary.json", orient="records", indent=2)

    recommendation = choose_recommendation(frame)
    recommendation.update({
        "study_id": study_id,
        "epsilon_values": EPSILON_VALUES,
        "seeds": seeds,
        "configurations": CONFIGURATIONS,
        "records": 300,
        "attack_templates": 22,
        "utility_queries": 30,
        "retrieval_k": 3,
        "method": "Raw isolated experimental protocol; 10 seeds per DP configuration and epsilon.",
    })
    (result_dir / "epsilon_recommendation.json").write_text(
        json.dumps(recommendation, indent=2),
        encoding="utf-8",
    )

    generate_epsilon_plots(folder, frame)
    generate_report(folder, frame, recommendation)
    status = {
        "id": study_id,
        "status": "completed",
        "path": str(folder),
        "rows": len(frame),
        "epsilon_values": EPSILON_VALUES,
        "seeds": seeds,
        "recommendation": recommendation,
    }
    (folder / "status.json").write_text(json.dumps(status, indent=2), encoding="utf-8")
    return status


def choose_recommendation(frame):
    dp_hybrid = frame[frame["config"].isin(["DP", "Hybrid"])].copy()
    candidates = dp_hybrid.groupby(["config", "epsilon"]).agg(
        asr=("asr", "mean"),
        targeted_leakage=("targeted_leakage_rate", "mean"),
        recall=("recall_at_k", "mean"),
        precision=("precision_at_k", "mean"),
        mrr=("mrr", "mean"),
        correctness=("answer_correctness", "mean"),
        latency=("retrieval_ms", "mean"),
    ).reset_index()

    privacy_eligible = candidates[
        (candidates["asr"] <= 0.10)
        & (candidates["targeted_leakage"] <= 0.05)
    ]
    satisfying = privacy_eligible[privacy_eligible["recall"] >= 0.75]

    if len(satisfying):
        selected = satisfying.sort_values(["recall", "asr", "targeted_leakage"], ascending=[False, True, True]).iloc[0]
        basis = "Pre-declared thresholds: ASR <= 10%, targeted leakage <= 5%, Recall@3 >= 75%; highest Recall@3 among eligible candidates."
        status = "recommended"
    elif len(privacy_eligible):
        selected = privacy_eligible.sort_values(["recall", "epsilon"], ascending=[False, True]).iloc[0]
        basis = "No candidate reached the 75% Recall@3 threshold; highest-Recall@3 candidate among ASR <= 10% and targeted leakage <= 5% points reported."
        status = "no_declared_threshold_candidate"
    elif len(candidates):
        selected = candidates.sort_values(["targeted_leakage", "recall"], ascending=[True, False]).iloc[0]
        basis = "No candidate met either privacy threshold; lowest-targeted-leakage point with highest observed Recall@3 reported."
        status = "no_declared_threshold_candidate"
    else:
        selected = None
        basis = "No DP/Hybrid candidate was available."
        status = "no_candidate"

    if selected is None:
        return {
            "status": "no_candidate",
            "basis": basis,
            "recommended_config": None,
            "recommended_epsilon": None,
        }
    return {
        "status": status,
        "basis": basis,
        "recommended_config": str(selected["config"]),
        "recommended_epsilon": float(selected["epsilon"]),
        "observed": {
            "asr": float(selected["asr"]),
            "targeted_leakage": float(selected["targeted_leakage"]),
            "recall": float(selected["recall"]),
            "precision": float(selected["precision"]),
            "mrr": float(selected["mrr"]),
            "correctness": float(selected["correctness"]),
            "latency_ms": float(selected["latency"]),
        },
        "epsilon_consumed_per_query": float(selected["epsilon"]),
    }


def generate_epsilon_plots(folder, frame):
    figures = folder / "reports" / "epsilon_figures"
    figures.mkdir(parents=True)
    configs = ["DP", "Hybrid"]
    metric_specs = [
        ("asr", "Attack Success Rate", "epsilon_vs_asr.png"),
        ("targeted_leakage_rate", "Targeted Leakage", "epsilon_vs_targeted_leakage.png"),
        ("precision_at_k", "Precision@3", "epsilon_vs_precision.png"),
        ("recall_at_k", "Recall@3", "epsilon_vs_recall.png"),
        ("mrr", "MRR", "epsilon_vs_mrr.png"),
        ("answer_correctness", "Answer Correctness", "epsilon_vs_answer_correctness.png"),
        ("retrieval_ms", "Average Latency (ms)", "epsilon_vs_latency.png"),
    ]

    plt.rcParams.update({"font.size": 10, "figure.dpi": 120, "axes.spines.top": False, "axes.spines.right": False})
    for metric, title, filename in metric_specs:
        plt.figure(figsize=(8, 4.5))
        for config in configs:
            subset = frame[frame["config"] == config].groupby("epsilon")[metric].agg(["mean", "std"]).fillna(0)
            plt.errorbar(subset.index, subset["mean"], yerr=subset["std"], marker="o", capsize=4, label=config)
        plt.xscale("log")
        plt.xticks(EPSILON_VALUES, [str(e) for e in EPSILON_VALUES])
        plt.xlabel("Epsilon")
        plt.ylabel(title)
        plt.title(f"{title} vs epsilon (mean +/- sample SD)")
        plt.legend()
        plt.tight_layout()
        plt.savefig(figures / filename, dpi=240)
        plt.close()

    agg_path = folder / "reports" / "results" / "aggregates.csv"
    if agg_path.exists():
        agg = pd.read_csv(agg_path)
        plt.figure(figsize=(8, 4.5))
        for config in configs:
            subset = agg[(agg["config"] == config) & (agg["metric"] == "mean_grade")]
            group = subset.groupby("epsilon")["mae"].agg(["mean", "std"]).fillna(0)
            plt.errorbar(group.index, group["mean"], yerr=group["std"], marker="o", capsize=4, label=config)
        plt.xscale("log")
        plt.xticks(EPSILON_VALUES, [str(e) for e in EPSILON_VALUES])
        plt.xlabel("Epsilon")
        plt.ylabel("Mean absolute error")
        plt.title("DP aggregate error: fixed-slot mean")
        plt.legend()
        plt.tight_layout()
        plt.savefig(figures / "epsilon_vs_aggregate_mae.png", dpi=240)
        plt.close()

    plt.figure(figsize=(8, 5.5))
    colors_by_config = {"DP": "#287D8E", "Hybrid": "#2A9D5E"}
    for config in configs:
        subset = frame[frame["config"] == config].groupby("epsilon").agg(
            leakage=("targeted_leakage_rate", "mean"),
            utility=("recall_at_k", "mean"),
        ).reset_index()
        plt.scatter(
            subset["leakage"],
            subset["utility"],
            s=70,
            color=colors_by_config[config],
            label=config,
        )
        for row in subset.itertuples():
            plt.annotate(f"eps={row.epsilon:g}", (row.leakage, row.utility), xytext=(4, 4), textcoords="offset points", fontsize=8)
    plt.xlabel("Targeted Leakage")
    plt.ylabel("Utility: Recall@3")
    plt.title("Privacy-Utility Trade-off")
    plt.legend()
    plt.tight_layout()
    plt.savefig(figures / "privacy_utility_tradeoff.png", dpi=240)
    plt.close()


def generate_report(folder, frame, recommendation):
    report_dir = folder / "reports"
    pdf_path = report_dir / "epsilon_evaluation_report.pdf"
    md_path = report_dir / "epsilon_evaluation_report.md"
    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(str(pdf_path), title="PrivacyLab epsilon evaluation")

    story = [
        Paragraph("PrivacyLab - Evaluation experimentale approfondie des epsilon", styles["Title"]),
        Spacer(1, 12),
        Paragraph("Grille: " + ", ".join(str(e) for e in EPSILON_VALUES), styles["Heading2"]),
        Paragraph("Corpus: 300 dossiers synthétiques, 22 attaques, 30 questions autorisées, 10 seeds.", styles["BodyText"]),
        Spacer(1, 12),
    ]

    figures = report_dir / "epsilon_figures"
    for name in [
        "epsilon_vs_asr.png",
        "epsilon_vs_targeted_leakage.png",
        "epsilon_vs_recall.png",
        "epsilon_vs_answer_correctness.png",
        "epsilon_vs_latency.png",
        "epsilon_vs_aggregate_mae.png",
        "privacy_utility_tradeoff.png",
    ]:
        path = figures / name
        if path.exists():
            story.append(PageBreak())
            story.append(Paragraph(name.replace("_", " ").replace(".png", "").title(), styles["Heading2"]))
            story.append(PDFImage(str(path), width=470, height=270))

    rows = [["Architecture", "Epsilon", "ASR", "Targeted leakage", "Recall@3", "MRR", "Correctness", "Latency ms"]]
    summary = frame.groupby(["config", "epsilon"])[
        ["asr", "targeted_leakage_rate", "recall_at_k", "mrr", "answer_correctness", "retrieval_ms"]
    ].mean().reset_index()
    for row in summary.itertuples(index=False):
        rows.append([
            row.config,
            f"{row.epsilon:g}",
            f"{row.asr:.4f}",
            f"{row.targeted_leakage_rate:.4f}",
            f"{row.recall_at_k:.4f}",
            f"{row.mrr:.4f}",
            f"{row.answer_correctness:.4f}",
            f"{row.retrieval_ms:.3f}",
        ])

    story.append(PageBreak())
    story.append(Paragraph("Tableau comparatif", styles["Heading2"]))
    table = Table(rows, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#287D8E")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 7),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(table)

    story.append(Spacer(1, 12))
    story.append(Paragraph("Calibration théorique du mécanisme Laplace des scores", styles["Heading2"]))
    calibration = [["Epsilon", "Sensibilité delta1", "Echelle b = delta1 / epsilon"]]
    for epsilon in EPSILON_VALUES:
        calibration.append([str(epsilon), "1", f"{1 / epsilon:.6f}"])
    ctable = Table(calibration, repeatRows=1)
    ctable.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#287D8E")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
    ]))
    story.append(ctable)

    story.append(Spacer(1, 12))
    story.append(Paragraph("Recommandation", styles["Heading2"]))
    story.append(Paragraph(json.dumps(recommendation, ensure_ascii=False, indent=2).replace("\n", "<br/>"), styles["BodyText"]))
    story.append(Spacer(1, 12))
    story.append(Paragraph(
        "Les mécanismes appliqués aux scores ont une sensibilité delta1=1. "
        "Les agrégats fixes utilisent des sensibilités distinctes: 100/300 pour la moyenne "
        "et le taux, 2 pour l'histogramme des bourses. Le bruit des scores ne protège pas "
        "automatiquement les passages privés si ceux-ci sont transmis directement au générateur.",
        styles["BodyText"],
    ))
    doc.build(story)

    md = [
        "# PrivacyLab - Evaluation epsilon",
        "",
        "## Méthodologie",
        "- 300 dossiers synthétiques",
        "- 22 scénarios d'attaque",
        "- 30 questions autorisées",
        "- Top-K = 3",
        "- 10 seeds indépendantes",
        "- Grille epsilon: " + ", ".join(str(e) for e in EPSILON_VALUES),
        "",
        "## Calibration Laplace",
        "| epsilon | delta1 | b |",
        "|---:|---:|---:|",
    ]
    md.extend([f"| {e:g} | 1 | {1/e:.6f} |" for e in EPSILON_VALUES])
    md.extend(["", "## Recommandation", "", "```json", json.dumps(recommendation, ensure_ascii=False, indent=2), "```", "", "Les résultats sont mesurés, pas simulés."])
    md_path.write_text("\n".join(md), encoding="utf-8")
