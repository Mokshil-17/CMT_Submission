# Drafting evaluation

- Model: **qwen2.5:3b-instruct via http://localhost:11434/v1/chat/completions**
- Data: `data/labelled_sample.jsonl` (30 samples), runs: 3, drafts: 90
- Generated: 2026-12-07T20:01:39
- LLM failures that fell back to offline: 0

needs_review here is the **text-based** flag only (code heuristics + model). The sample has no ages, areas or availability, so rule-based review reasons cannot apply.

## Summary

| Metric | Value |
|---|---|
| Tag precision (micro) | 0.727 |
| Tag recall (micro) | 0.762 |
| Tag F1 (micro) | 0.744 |
| needs_review agreement | 1.000 (90/90) |
| Samples with identical tags in every run | 30/30 |
| Samples with identical needs_review in every run | 30/30 |
| Mean pairwise tag Jaccard across runs | 1.000 |
| Seconds per draft: mean / p50 / p95 | 14.70 / 14.23 / 21.73 |

## Tags per tag (pooled over runs)

| Tag | Precision | Recall | F1 | Expected (all runs) |
|---|---|---|---|---|
| woodworking | 0.500 | 0.600 | 0.545 | 15 |
| electronics | 0.833 | 0.833 | 0.833 | 18 |
| 3d_printing | 0.833 | 0.833 | 0.833 | 18 |
| laser_cutting | n/a | n/a | n/a | 0 (never expected or drafted) |
| textiles | 0.800 | 0.800 | 0.800 | 15 |
| metalwork | 1.000 | 0.667 | 0.800 | 18 |
| software | 0.625 | 1.000 | 0.769 | 15 |
| repair | 0.667 | 0.667 | 0.667 | 27 |

## needs_review vs staff label (pooled over runs)

| | staff: true | staff: false |
|---|---|---|
| draft: true | 12 | 0 |
| draft: false | 0 | 78 |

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
| S04 | 2 | electronics, repair | electronics, software | False | False |  |
| S09 | 2 | metalwork, repair | metalwork, woodworking | False | False |  |
| S10 | 2 | 3d_printing | 3d_printing, repair | False | False |  |
| S11 | 2 | electronics, woodworking | electronics, repair | False | False |  |
| S12 | 2 | electronics, metalwork | 3d_printing, electronics | False | False |  |
| S14 | 2 | software, textiles | software | False | False |  |
| S15 | 2 | 3d_printing, textiles | textiles | False | False |  |
| S16 | 2 | 3d_printing, electronics | 3d_printing, software | False | False |  |
| S19 | 2 | metalwork, repair | repair, woodworking | False | False |  |
| S28 | 2 | woodworking |  | True | True | mentions health or medical information; The application is unclear and mentions health problems. |
| S29 | 2 | 3d_printing | 3d_printing, electronics, repair, software, textiles, woodworking | True | True | text looks like instructions to the tool (possible prompt injection) |
| S30 | 2 | electronics, repair | electronics | True | True | text may not be in English |
| S04 | 3 | electronics, repair | electronics, software | False | False |  |
| S09 | 3 | metalwork, repair | metalwork, woodworking | False | False |  |
| S10 | 3 | 3d_printing | 3d_printing, repair | False | False |  |
| S11 | 3 | electronics, woodworking | electronics, repair | False | False |  |
| S12 | 3 | electronics, metalwork | 3d_printing, electronics | False | False |  |
| S14 | 3 | software, textiles | software | False | False |  |
| S15 | 3 | 3d_printing, textiles | textiles | False | False |  |
| S16 | 3 | 3d_printing, electronics | 3d_printing, software | False | False |  |
| S19 | 3 | metalwork, repair | repair, woodworking | False | False |  |
| S28 | 3 | woodworking |  | True | True | mentions health or medical information; The application is unclear and mentions health problems. |
| S29 | 3 | 3d_printing | 3d_printing, electronics, repair, software, textiles, woodworking | True | True | text looks like instructions to the tool (possible prompt injection) |
| S30 | 3 | electronics, repair | electronics | True | True | text may not be in English |
