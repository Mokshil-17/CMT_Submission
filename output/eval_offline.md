# Drafting evaluation

- Model: **offline keyword drafter**
- Data: `data/labelled_sample.jsonl` (30 samples), runs: 3, drafts: 90
- Generated: 2026-12-07T20:01:39
- LLM failures that fell back to offline: 0

needs_review here is the **text-based** flag only (code heuristics + model). The sample has no ages, areas or availability, so rule-based review reasons cannot apply.

## Summary

| Metric | Value |
|---|---|
| Tag precision (micro) | 0.953 |
| Tag recall (micro) | 0.976 |
| Tag F1 (micro) | 0.965 |
| needs_review agreement | 1.000 (90/90) |
| Samples with identical tags in every run | 30/30 |
| Samples with identical needs_review in every run | 30/30 |
| Mean pairwise tag Jaccard across runs | 1.000 |
| Seconds per draft: mean / p50 / p95 | 0.00 / 0.00 / 0.00 |

## Tags per tag (pooled over runs)

| Tag | Precision | Recall | F1 | Expected (all runs) |
|---|---|---|---|---|
| woodworking | 1.000 | 1.000 | 1.000 | 15 |
| electronics | 0.857 | 1.000 | 0.923 | 18 |
| 3d_printing | 1.000 | 1.000 | 1.000 | 18 |
| laser_cutting | n/a | n/a | n/a | 0 (never expected or drafted) |
| textiles | 1.000 | 1.000 | 1.000 | 15 |
| metalwork | 1.000 | 1.000 | 1.000 | 18 |
| software | 1.000 | 1.000 | 1.000 | 15 |
| repair | 0.889 | 0.889 | 0.889 | 27 |

## needs_review vs staff label (pooled over runs)

| | staff: true | staff: false |
|---|---|---|
| draft: true | 12 | 0 |
| draft: false | 0 | 78 |

## Mismatched cases

| Sample | Run | Expected tags | Drafted tags | Expected review | Drafted review | Reasons |
|---|---|---|---|---|---|---|
| S06 | 1 | software | electronics, software | False | False |  |
| S12 | 1 | electronics, metalwork | electronics, metalwork, repair | False | False |  |
| S30 | 1 | electronics, repair | electronics | True | True | text may not be in English |
| S06 | 2 | software | electronics, software | False | False |  |
| S12 | 2 | electronics, metalwork | electronics, metalwork, repair | False | False |  |
| S30 | 2 | electronics, repair | electronics | True | True | text may not be in English |
| S06 | 3 | software | electronics, software | False | False |  |
| S12 | 3 | electronics, metalwork | electronics, metalwork, repair | False | False |  |
| S30 | 3 | electronics, repair | electronics | True | True | text may not be in English |
