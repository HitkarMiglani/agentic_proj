import argparse
import sys
from pathlib import Path

from apps.api.params_loader import load_params
from apps.api.taxonomy_sync import load_taxonomy
from eval.dataset import EVAL_DIR, load_golden_dataset, load_or_compute_embeddings
from eval.harness import (
    EvaluationReport,
    build_evaluation_report,
    evaluate_retrieval,
    evaluate_rewrites,
    evaluate_selection,
)
from eval.tune import freeze_params_yaml, tune_parameters


def format_markdown_report(report: EvaluationReport, tuning_info: str | None = None) -> str:
    lines = [
        "# KnapResume — Evaluation and Tuning Report (Phase 7)",
        "",
        f"**Overall Gate 7 Status:** {'PASSED' if report.all_gates_passed else 'FAILED'}",
        "",
        "## 1. Quality Gates Summary",
        "",
        "| Gate Metric | Target | Actual | Status |",
        "| --- | --- | --- | --- |",
    ]
    for g in report.gates:
        status_str = "PASS" if g.passed else "FAIL"
        lines.append(f"| {g.metric} | {g.target} | {g.actual} | **{status_str}** |")

    lines.extend([
        "",
        "## 2. Retrieval Evaluation (F-10 Fused vs Cosine Baseline)",
        "",
        f"- **Queries Evaluated:** {report.retrieval.queries_evaluated}",
        f"- **Labeled Pairs:** {report.retrieval.pairs_evaluated}",
        f"- **Mean NDCG@8 (Fused):** {report.retrieval.mean_ndcg8:.4f} *(Target >= 0.75)*",
        f"- **Mean NDCG@8 (Cosine-Only):** {report.retrieval.mean_cosine_ndcg8:.4f}",
        f"- **NDCG@8 Fusion Gain:** +{report.retrieval.ndcg8_gain:.4f} *(Target >= +0.05)*",
        f"- **Mean Recall@10:** {report.retrieval.mean_recall10:.4f} *(Target >= 0.85)*",
        "",
        "## 3. Selection & Layout Allocation (ILP HiGHS F-15)",
        "",
        f"- **Evaluation Cases (Profiles x JDs):** {report.selection.cases_evaluated}",
        f"- **Coverable Must-Haves Covered:** {report.selection.must_have_coverage_rate * 100:.1f}% ({report.selection.coverable_must_haves_covered}/{report.selection.coverable_must_haves_total}) *(Target >= 98%)*",
        f"- **Mean Resume Coverage:** {report.selection.mean_coverage_pct:.1f}%",
        f"- **ILP Solve Time p50:** {report.selection.ilp_p50_ms:.2f} ms",
        f"- **ILP Solve Time p95:** {report.selection.ilp_p95_ms:.2f} ms *(Target < 50 ms)*",
        f"- **ILP Solve Time max:** {report.selection.ilp_max_ms:.2f} ms",
        "",
        "## 4. Rewrite Safety & Validation (Validators V1-V4)",
        "",
        f"- **Total Candidates Tested:** {report.rewrites.total_candidates}",
        f"- **First-Try Pass Rate (Valid):** {report.rewrites.first_try_pass_rate * 100:.1f}% ({report.rewrites.valid_candidates_passed}/{report.rewrites.valid_candidates_total}) *(Target >= 85%)*",
        f"- **Invented Numbers Caught:** {report.rewrites.invented_numbers_tested - report.rewrites.invented_numbers_passed}/{report.rewrites.invented_numbers_tested} (Passed: {report.rewrites.invented_numbers_passed}) *(Target == 0)*",
        f"- **Invented Tools Caught:** {report.rewrites.invented_tools_tested - report.rewrites.invented_tools_passed}/{report.rewrites.invented_tools_tested} (Passed: {report.rewrites.invented_tools_passed}) *(Target == 0)*",
        "",
    ])

    if tuning_info:
        lines.extend([
            "## 5. Parameter Tuning (Stage 7.3 Grid Search)",
            "",
            tuning_info,
            "",
        ])

    return "\n".join(lines)


def run_evaluation(
    tune: bool = False,
    freeze: bool = False,
    report_path: Path = EVAL_DIR / "report.md",
    recompute_embeddings: bool = False,
) -> int:
    params = load_params()
    taxonomy = load_taxonomy()
    dataset = load_golden_dataset()
    fact_embs, req_embs = load_or_compute_embeddings(dataset, force_recompute=recompute_embeddings)

    print("=" * 60)
    print(" KnapResume Evaluation Harness (Phase 7)")
    print(f" Golden dataset: {len(dataset.profiles)} profiles, {len(dataset.jobs)} JDs, {len(dataset.labels)} labels")
    print("=" * 60)

    tuning_summary = None
    if tune:
        print("\n[Stage 7.3] Running grid search tuning for beta and mu...")
        tune_res = tune_parameters(dataset, fact_embs, req_embs, taxonomy, params)
        print(f"  Beta Grid: {[t.beta for t in tune_res.beta_trials]}")
        for t in tune_res.beta_trials:
            print(f"    beta={t.beta:.1f} -> Train NDCG@8={t.train_ndcg8:.4f}, Recall@10={t.train_recall10:.4f}")
        print(f"  Selected Beta: {tune_res.best_beta} (Test NDCG@8: {tune_res.test_ndcg8:.4f})")

        print(f"  Mu Grid: {[t.mu for t in tune_res.mu_trials]}")
        for m in tune_res.mu_trials:
            print(f"    mu={m.mu:.1f} -> Must-have coverage={m.must_have_coverage_rate*100:.1f}%, ILP p95={m.ilp_p95_ms:.2f}ms")
        print(f"  Selected Mu: {tune_res.best_mu} (Must-have coverage: {tune_res.final_must_have_coverage_rate*100:.1f}%)")

        if freeze:
            freeze_params_yaml(tune_res.best_beta, tune_res.best_mu)
            print(f"  [Frozen] Saved beta={tune_res.best_beta} and mu={tune_res.best_mu} to params.yaml")

        tuning_summary = (
            "- **Beta Trials:**\n"
            + "\n".join(f"  - `beta={t.beta:.1f}`: Train NDCG@8 = {t.train_ndcg8:.4f}, Recall@10 = {t.train_recall10:.4f}" for t in tune_res.beta_trials)
            + f"\n- **Selected Best Beta:** `{tune_res.best_beta}` (Test NDCG@8: {tune_res.test_ndcg8:.4f})\n\n"
            + "- **Mu Trials:**\n"
            + "\n".join(f"  - `mu={m.mu:.1f}`: Must-have coverage = {m.must_have_coverage_rate*100:.1f}%, ILP p95 = {m.ilp_p95_ms:.2f}ms" for m in tune_res.mu_trials)
            + f"\n- **Selected Best Mu:** `{tune_res.best_mu}` (Must-have coverage: {tune_res.final_must_have_coverage_rate*100:.1f}%)\n"
        )
        params = load_params()

    retrieval = evaluate_retrieval(dataset, fact_embs, req_embs, taxonomy, params)
    selection = evaluate_selection(dataset, fact_embs, req_embs, taxonomy, params)
    rewrites = evaluate_rewrites(dataset, taxonomy, params)
    report = build_evaluation_report(retrieval, selection, rewrites)

    print("\n--- Gate 7 Evaluation Results ---")
    for g in report.gates:
        mark = "[PASS]" if g.passed else "[FAIL]"
        print(f"  {mark:6} {g.metric:30} Target: {g.target:20} Actual: {g.actual}")

    print("-" * 60)
    verdict = "PASS" if report.all_gates_passed else "FAIL"
    print(f"OVERALL GATE 7 VERDICT: {verdict}")
    print("=" * 60)

    md_content = format_markdown_report(report, tuning_summary)
    report_path.write_text(md_content, encoding="utf-8")
    print(f"Report written to: {report_path.resolve()}\n")

    return 0 if report.all_gates_passed else 1


def main() -> None:
    parser = argparse.ArgumentParser(description="KnapResume Phase 7 Evaluation & Tuning")
    parser.add_argument("--tune", action="store_true", help="Run grid search for beta and mu")
    parser.add_argument("--freeze", action="store_true", help="Freeze tuned parameters into params.yaml")
    parser.add_argument("--report", type=Path, default=EVAL_DIR / "report.md", help="Output report path")
    parser.add_argument("--recompute-embeddings", action="store_true", help="Force recomputation of embeddings")
    args = parser.parse_args()

    exit_code = run_evaluation(
        tune=args.tune,
        freeze=args.freeze,
        report_path=args.report,
        recompute_embeddings=args.recompute_embeddings,
    )
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
