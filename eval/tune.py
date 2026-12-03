from dataclasses import dataclass
from pathlib import Path

import yaml

from apps.api.params_loader import DEFAULT_PARAMS_PATH
from engine.params import Params
from engine.taxonomy import Taxonomy
from eval.dataset import GoldenDataset
from eval.harness import evaluate_retrieval, evaluate_selection

BETA_GRID = (0.2, 0.3, 0.4, 0.5, 0.6)
MU_GRID = (1.0, 2.0, 4.0)


@dataclass(frozen=True)
class BetaTrial:
    beta: float
    train_ndcg8: float
    train_cosine_ndcg8: float
    train_recall10: float


@dataclass(frozen=True)
class MuTrial:
    mu: float
    must_have_coverage_rate: float
    mean_coverage_pct: float
    ilp_p95_ms: float


@dataclass(frozen=True)
class TuningResult:
    initial_beta: float
    initial_mu: float
    best_beta: float
    best_mu: float
    beta_trials: tuple[BetaTrial, ...]
    mu_trials: tuple[MuTrial, ...]
    test_ndcg8: float
    test_cosine_ndcg8: float
    test_recall10: float
    final_must_have_coverage_rate: float


def split_queries(req_ids: list[str], train_ratio: float = 0.7) -> tuple[set[str], set[str]]:
    """Deterministic 70% train / 30% test split based on sorted requirement IDs."""
    sorted_ids = sorted(req_ids)
    n_train = int(len(sorted_ids) * train_ratio)
    train_set = set(sorted_ids[:n_train])
    test_set = set(sorted_ids[n_train:])
    return train_set, test_set


def tune_parameters(
    dataset: GoldenDataset,
    fact_embeddings: dict[int, object],
    req_embeddings: dict[str, object],
    taxonomy: Taxonomy,
    base_params: Params,
    beta_candidates: tuple[float, ...] = BETA_GRID,
    mu_candidates: tuple[float, ...] = MU_GRID,
) -> TuningResult:
    all_req_ids = sorted({item.requirement_id for item in dataset.labels})
    train_queries, test_queries = split_queries(all_req_ids, train_ratio=0.7)

    # 1. Tune beta on train split
    beta_trials: list[BetaTrial] = []
    best_beta = base_params.beta
    best_train_ndcg = -1.0

    for b in beta_candidates:
        p = base_params.model_copy(update={"beta": b})
        res = evaluate_retrieval(
            dataset,
            fact_embeddings,  # type: ignore[arg-type]
            req_embeddings,  # type: ignore[arg-type]
            taxonomy,
            p,
            query_subset=train_queries,
        )
        trial = BetaTrial(
            beta=b,
            train_ndcg8=res.mean_ndcg8,
            train_cosine_ndcg8=res.mean_cosine_ndcg8,
            train_recall10=res.mean_recall10,
        )
        beta_trials.append(trial)
        if res.mean_ndcg8 > best_train_ndcg:
            best_train_ndcg = res.mean_ndcg8
            best_beta = b

    # Confirm best beta on test split
    p_best_beta = base_params.model_copy(update={"beta": best_beta})
    test_res = evaluate_retrieval(
        dataset,
        fact_embeddings,  # type: ignore[arg-type]
        req_embeddings,  # type: ignore[arg-type]
        taxonomy,
        p_best_beta,
        query_subset=test_queries,
    )

    # 2. Tune mu on selection with best_beta
    mu_trials: list[MuTrial] = []
    best_mu = base_params.mu
    found_acceptable_mu = False

    for m in mu_candidates:
        p_mu = p_best_beta.model_copy(update={"mu": m})
        sel = evaluate_selection(
            dataset,
            fact_embeddings,  # type: ignore[arg-type]
            req_embeddings,  # type: ignore[arg-type]
            taxonomy,
            p_mu,
        )
        trial = MuTrial(
            mu=m,
            must_have_coverage_rate=sel.must_have_coverage_rate,
            mean_coverage_pct=sel.mean_coverage_pct,
            ilp_p95_ms=sel.ilp_p95_ms,
        )
        mu_trials.append(trial)

        # Choose the smallest value of mu that covers coverable must-haves in >= 98% of cases
        if not found_acceptable_mu and sel.must_have_coverage_rate >= 0.98:
            best_mu = m
            found_acceptable_mu = True

    final_sel = evaluate_selection(
        dataset,
        fact_embeddings,  # type: ignore[arg-type]
        req_embeddings,  # type: ignore[arg-type]
        taxonomy,
        p_best_beta.model_copy(update={"mu": best_mu}),
    )

    return TuningResult(
        initial_beta=base_params.beta,
        initial_mu=base_params.mu,
        best_beta=best_beta,
        best_mu=best_mu,
        beta_trials=tuple(beta_trials),
        mu_trials=tuple(mu_trials),
        test_ndcg8=test_res.mean_ndcg8,
        test_cosine_ndcg8=test_res.mean_cosine_ndcg8,
        test_recall10=test_res.mean_recall10,
        final_must_have_coverage_rate=final_sel.must_have_coverage_rate,
    )


def freeze_params_yaml(
    tuned_beta: float,
    tuned_mu: float,
    path: Path = DEFAULT_PARAMS_PATH,
) -> None:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    data["beta"] = float(tuned_beta)
    data["mu"] = float(tuned_mu)
    path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
