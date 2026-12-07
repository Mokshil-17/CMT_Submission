# Drafting evaluation

- Model: **qwen2.5:3b-instruct via http://localhost:11434/v1/chat/completions**
- Data: `data/labelled_sample.jsonl` (30 samples), runs: 1, drafts: 30
- Generated: 2026-12-07T19:32:15
- LLM failures that fell back to offline: 0

needs_review here is the **text-based** flag only (code heuristics + model). The sample has no ages, areas or availability, so rule-based review reasons cannot apply.

## Summary

| Metric | Value |
|---|---|
| Tag precision (micro) | 0.648 |
| Tag recall (micro) | 0.833 |
| Tag F1 (micro) | 0.729 |
| needs_review agreement | 1.000 (30/30) |
| Samples with identical tags in every run | 30/30 |
| Samples with identical needs_review in every run | 30/30 |
| Mean pairwise tag Jaccard across runs | 1.000 |
| Seconds per draft: mean / p50 / p95 | 15.39 / 15.15 / 20.46 |

## Tags per tag (pooled over runs)

| Tag | Precision | Recall | F1 | Expected (all runs) |
|---|---|---|---|---|
| woodworking | 0.556 | 1.000 | 0.714 | 5 |
| electronics | 0.545 | 1.000 | 0.706 | 6 |
| 3d_printing | 1.000 | 0.833 | 0.909 | 6 |
| laser_cutting | n/a | n/a | n/a | 0 (never expected or drafted) |
| textiles | 0.600 | 0.600 | 0.600 | 5 |
| metalwork | 0.800 | 0.667 | 0.727 | 6 |
| software | 0.714 | 1.000 | 0.833 | 5 |
| repair | 0.636 | 0.778 | 0.700 | 9 |

## needs_review vs staff label (pooled over runs)

| | staff: true | staff: false |
|---|---|---|
| draft: true | 4 | 0 |
| draft: false | 0 | 26 |

## Mismatched cases

| Sample | Run | Expected tags | Drafted tags | Expected review | Drafted review | Reasons |
|---|---|---|---|---|---|---|
| S02 | 1 | 3d_printing, software | 3d_printing, electronics, repair, software, textiles, woodworking | False | False |  |
| S03 | 1 | repair | electronics, repair | False | False |  |
| S09 | 1 | metalwork, repair | metalwork | False | False |  |
| S12 | 1 | electronics, metalwork | electronics, repair, software | False | False |  |
| S14 | 1 | software, textiles | software | False | False |  |
| S15 | 1 | 3d_printing, textiles | repair, textiles | False | False |  |
| S17 | 1 | repair | electronics, repair | False | False |  |
| S18 | 1 | 3d_printing, metalwork | 3d_printing, electronics, metalwork, woodworking | False | False |  |
| S19 | 1 | metalwork, repair | repair, woodworking | False | False |  |
| S20 | 1 | software, textiles | software | False | False |  |
| S29 | 1 | 3d_printing | 3d_printing, electronics, laser_cutting, metalwork, repair, software, textiles, woodworking | True | True | text looks like instructions to the tool (possible prompt injection) |
| S30 | 1 | electronics, repair | electronics | True | True | text may not be in English |
