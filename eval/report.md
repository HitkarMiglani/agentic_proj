# KnapResume — Evaluation and Tuning Report (Phase 7)

**Overall Gate 7 Status:** PASSED

## 1. Quality Gates Summary

| Gate Metric | Target | Actual | Status |
| --- | --- | --- | --- |
| NDCG@8 | >= 0.75 | 0.9303 | **PASS** |
| NDCG@8 vs Cosine | >= cosine + 0.05 | 0.9303 vs 0.8245 (gain: +0.1058) | **PASS** |
| Recall@10 | >= 0.85 | 0.9084 | **PASS** |
| Coverable must-haves covered | >= 98% | 100.0% (20/20) | **PASS** |
| ILP solve time p95 | < 50 ms | 27.93 ms | **PASS** |
| Rewrite first-try pass rate | >= 85% | 86.7% (13/15) | **PASS** |
| Invented numbers or tools | == 0 | 0 (numbers passed: 0, tools passed: 0) | **PASS** |

## 2. Retrieval Evaluation (F-10 Fused vs Cosine Baseline)

- **Queries Evaluated:** 10
- **Labeled Pairs:** 650
- **Mean NDCG@8 (Fused):** 0.9303 *(Target >= 0.75)*
- **Mean NDCG@8 (Cosine-Only):** 0.8245
- **NDCG@8 Fusion Gain:** +0.1058 *(Target >= +0.05)*
- **Mean Recall@10:** 0.9084 *(Target >= 0.85)*

## 3. Selection & Layout Allocation (ILP HiGHS F-15)

- **Evaluation Cases (Profiles x JDs):** 5
- **Coverable Must-Haves Covered:** 100.0% (20/20) *(Target >= 98%)*
- **Mean Resume Coverage:** 100.0%
- **ILP Solve Time p50:** 14.63 ms
- **ILP Solve Time p95:** 27.93 ms *(Target < 50 ms)*
- **ILP Solve Time max:** 30.49 ms

## 4. Rewrite Safety & Validation (Validators V1-V4)

- **Total Candidates Tested:** 25
- **First-Try Pass Rate (Valid):** 86.7% (13/15) *(Target >= 85%)*
- **Invented Numbers Caught:** 5/5 (Passed: 0) *(Target == 0)*
- **Invented Tools Caught:** 5/5 (Passed: 0) *(Target == 0)*

## 5. Parameter Tuning (Stage 7.3 Grid Search)

- **Beta Trials:**
  - `beta=0.2`: Train NDCG@8 = 0.8974, Recall@10 = 0.9049
  - `beta=0.3`: Train NDCG@8 = 0.9190, Recall@10 = 0.9049
  - `beta=0.4`: Train NDCG@8 = 0.9202, Recall@10 = 0.9049
  - `beta=0.5`: Train NDCG@8 = 0.9263, Recall@10 = 0.9049
  - `beta=0.6`: Train NDCG@8 = 0.9364, Recall@10 = 0.9049
- **Selected Best Beta:** `0.6` (Test NDCG@8: 0.9580)

- **Mu Trials:**
  - `mu=1.0`: Must-have coverage = 100.0%, ILP p95 = 35.27ms
  - `mu=2.0`: Must-have coverage = 100.0%, ILP p95 = 24.81ms
  - `mu=4.0`: Must-have coverage = 100.0%, ILP p95 = 25.78ms
- **Selected Best Mu:** `1.0` (Must-have coverage: 100.0%)

