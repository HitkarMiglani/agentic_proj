from pathlib import Path

from apps.api.params_loader import load_params
from apps.api.taxonomy_sync import load_taxonomy
from eval.dataset import load_golden_dataset, load_or_compute_embeddings
from eval.harness import (
    build_evaluation_report,
    evaluate_retrieval,
    evaluate_rewrites,
    evaluate_selection,
)
from eval.run import run_evaluation
from eval.tune import BETA_GRID, MU_GRID, split_queries, tune_parameters


def test_golden_dataset_structure() -> None:
    dataset = load_golden_dataset()
    assert len(dataset.profiles) == 5
    assert len(dataset.jobs) == 5
    assert len(dataset.labels) == 650  # 65 facts x 10 benchmark requirements
    assert len(dataset.rewrites) == 5

    # Check profiles cover all 5 job families
    families = {p.family for p in dataset.profiles}
    assert families == {"backend", "frontend", "devops", "data", "ml"}

    # Check JDs cover all 5 job families
    jd_families = {j.family for j in dataset.jobs}
    assert jd_families == {"backend", "frontend", "devops", "data", "ml"}


def test_embeddings_cache_loaded() -> None:
    dataset = load_golden_dataset()
    fact_embs, req_embs = load_or_compute_embeddings(dataset)
    assert len(fact_embs) == 65
    assert len(req_embs) == 30
    for vec in fact_embs.values():
        assert vec.shape == (384,)
    for vec in req_embs.values():
        assert vec.shape == (384,)


def test_gate7_quality_metrics() -> None:
    params = load_params()
    taxonomy = load_taxonomy()
    dataset = load_golden_dataset()
    fact_embs, req_embs = load_or_compute_embeddings(dataset)

    retrieval = evaluate_retrieval(dataset, fact_embs, req_embs, taxonomy, params)
    assert retrieval.mean_ndcg8 >= 0.75
    assert retrieval.ndcg8_gain >= 0.05
    assert retrieval.mean_recall10 >= 0.85

    selection = evaluate_selection(dataset, fact_embs, req_embs, taxonomy, params)
    assert selection.must_have_coverage_rate >= 0.98
    assert selection.ilp_p95_ms < 50.0

    rewrites = evaluate_rewrites(dataset, taxonomy, params)
    assert rewrites.first_try_pass_rate >= 0.85
    assert rewrites.invented_numbers_passed == 0
    assert rewrites.invented_tools_passed == 0

    report = build_evaluation_report(retrieval, selection, rewrites)
    assert report.all_gates_passed


def test_tuning_grid_search() -> None:
    params = load_params()
    taxonomy = load_taxonomy()
    dataset = load_golden_dataset()
    fact_embs, req_embs = load_or_compute_embeddings(dataset)

    all_req_ids = sorted({item.requirement_id for item in dataset.labels})
    train_q, test_q = split_queries(all_req_ids, train_ratio=0.7)
    assert len(train_q) + len(test_q) == len(all_req_ids)
    assert not (train_q & test_q)

    res = tune_parameters(
        dataset,
        fact_embs,
        req_embs,
        taxonomy,
        params,
        beta_candidates=BETA_GRID,
        mu_candidates=MU_GRID,
    )
    assert res.best_beta in BETA_GRID
    assert res.best_mu in MU_GRID
    assert res.test_ndcg8 >= 0.75
    assert res.final_must_have_coverage_rate >= 0.98


def test_eval_run_cli_output(tmp_path: Path) -> None:
    report_file = tmp_path / "test_report.md"
    exit_code = run_evaluation(tune=False, freeze=False, report_path=report_file)
    assert exit_code == 0
    assert report_file.exists()
    content = report_file.read_text(encoding="utf-8")
    assert "**Overall Gate 7 Status:** PASSED" in content
    assert "NDCG@8" in content
    assert "Recall@10" in content
