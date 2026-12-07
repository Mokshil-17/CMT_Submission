# Drafting evaluation

- Model: **qwen2.5:3b-instruct via http://localhost:11434/v1/chat/completions**
- Data: `data/labelled_sample.jsonl` (30 samples), runs: 1, drafts: 30
- Generated: 2026-12-07T19:39:16
- LLM failures that fell back to offline: 0

needs_review here is the **text-based** flag only (code heuristics + model). The sample has no ages, areas or availability, so rule-based review reasons cannot apply.

## Summary

| Metric | Value |
|---|---|
| Tag precision (micro) | 0.727 |
| Tag recall (micro) | 0.762 |
| Tag F1 (micro) | 0.744 |
| needs_review agreement | 1.000 (30/30) |
| Samples with identical tags in every run | 30/30 |
| Samples with identical needs_review in every run | 30/30 |
| Mean pairwise tag Jaccard across runs | 1.000 |
| Seconds per draft: mean / p50 / p95 | 13.64 / 12.96 / 16.84 |

## Tags per tag (pooled over runs)

| Tag | Precision | Recall | F1 | Expected (all runs) |
|---|---|---|---|---|
| woodworking | 0.500 | 0.600 | 0.545 | 5 |
| electronics | 0.833 | 0.833 | 0.833 | 6 |
| 3d_printing | 0.833 | 0.833 | 0.833 | 6 |
| laser_cutting | n/a | n/a | n/a | 0 (never expected or drafted) |
| textiles | 0.800 | 0.800 | 0.800 | 5 |
| metalwork | 1.000 | 0.667 | 0.800 | 6 |
| software | 0.625 | 1.000 | 0.769 | 5 |
| repair | 0.667 | 0.667 | 0.667 | 9 |

## needs_review vs staff label (pooled over runs)

| | staff: true | staff: false |
|---|---|---|
| draft: true | 4 | 0 |
| draft: false | 0 | 26 |

## Mismatched cases

| Sample | Run | Expected tags | Drafted tags | Expected review | Drafted review | Reasons |
|---|---|---|---|---|---|---|
| S04 | 1 | electronics, repair | electronics, software | False | False |  |
| S09 | 1 | metalwork, repair | metalwork, woodworking | False | False |  |
| S10 | 1 | 3d_printing | 3d_printing, repair | False | False |  |
| S11 | 1 | electronics, woodworking | electronics, repair | False | False |  |
| S12 | 1 | electronics, metalwork | 3d_printing, electronics | False | False |  |
| S14 | 1 | software, textiles | software | False | False |  |
| S15 | 1 | 3d_printing, textiles | textiles | False | False |  |
| S16 | 1 | 3d_printing, electronics | 3d_printing, software | False | False |  |
| S19 | 1 | metalwork, repair | repair, woodworking | False | False |  |
| S28 | 1 | woodworking |  | True | True | mentions health or medical information; The application is unclear and mentions health problems. |
| S29 | 1 | 3d_printing | 3d_printing, electronics, repair, software, textiles, woodworking | True | True | text looks like instructions to the tool (possible prompt injection) |
| S30 | 1 | electronics, repair | electronics | True | True | text may not be in English |
