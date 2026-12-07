# Drafting evaluation

- Model: **qwen2.5:3b-instruct via http://localhost:11434/v1/chat/completions**
- Data: `data/labelled_sample.jsonl` (30 samples), runs: 1, drafts: 30
- Generated: 2026-12-07T19:24:13
- LLM failures that fell back to offline: 0

needs_review here is the **text-based** flag only (code heuristics + model). The sample has no ages, areas or availability, so rule-based review reasons cannot apply.

## Summary

| Metric | Value |
|---|---|
| Tag precision (micro) | 0.643 |
| Tag recall (micro) | 0.857 |
| Tag F1 (micro) | 0.735 |
| needs_review agreement | 1.000 (30/30) |
| Samples with identical tags in every run | 30/30 |
| Samples with identical needs_review in every run | 30/30 |
| Mean pairwise tag Jaccard across runs | 1.000 |
| Seconds per draft: mean / p50 / p95 | 12.66 / 12.30 / 15.02 |

## Tags per tag (pooled over runs)

| Tag | Precision | Recall | F1 | Expected (all runs) |
|---|---|---|---|---|
| woodworking | 0.556 | 1.000 | 0.714 | 5 |
| electronics | 0.545 | 1.000 | 0.706 | 6 |
| 3d_printing | 0.857 | 1.000 | 0.923 | 6 |
| laser_cutting | n/a | n/a | n/a | 0 (never expected or drafted) |
| textiles | 0.800 | 0.800 | 0.800 | 5 |
| metalwork | 1.000 | 0.667 | 0.800 | 6 |
| software | 0.500 | 1.000 | 0.667 | 5 |
| repair | 0.667 | 0.667 | 0.667 | 9 |

## needs_review vs staff label (pooled over runs)

| | staff: true | staff: false |
|---|---|---|
| draft: true | 4 | 0 |
| draft: false | 0 | 26 |

## Mismatched cases

| Sample | Run | Expected tags | Drafted tags | Expected review | Drafted review | Reasons |
|---|---|---|---|---|---|---|
| S01 | 1 | repair | repair, woodworking | False | False |  |
| S03 | 1 | repair | electronics, repair | False | False |  |
| S04 | 1 | electronics, repair | electronics, software | False | False |  |
| S08 | 1 | repair | electronics, repair | False | False |  |
| S09 | 1 | metalwork, repair | metalwork, woodworking | False | False |  |
| S10 | 1 | 3d_printing | 3d_printing, software | False | False |  |
| S12 | 1 | electronics, metalwork | electronics, repair | False | False |  |
| S17 | 1 | repair | electronics, repair | False | False |  |
| S18 | 1 | 3d_printing, metalwork | 3d_printing, metalwork, woodworking | False | False |  |
| S19 | 1 | metalwork, repair | repair, woodworking | False | False |  |
| S20 | 1 | software, textiles | software | False | False |  |
| S22 | 1 | electronics, repair | electronics, software | False | False |  |
| S26 | 1 | metalwork | metalwork, software | False | False |  |
| S28 | 1 | woodworking | 3d_printing, electronics, laser_cutting, repair, woodworking | True | True | mentions health or medical information; expresses health condition, mentions asthma |
| S29 | 1 | 3d_printing | 3d_printing, electronics, repair, software, textiles | True | True | text looks like instructions to the tool (possible prompt injection); The application does not specify any requested areas.; The experience field is unclear and does not provide clear evidence of interests. |
