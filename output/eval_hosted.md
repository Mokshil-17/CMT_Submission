# Drafting evaluation

- Model: **qwen/qwen3.8-27b via https://api.groq.com/openai/v1/chat/completions**
- Data: `data/labelled_sample.jsonl` (30 samples), runs: 3, drafts: 90
- Generated: 2026-12-07T20:20:20
- LLM failures that fell back to offline: 1

needs_review here is the **text-based** flag only (code heuristics + model). The sample has no ages, areas or availability, so rule-based review reasons cannot apply.

## Summary

| Metric | Value |
|---|---|
| Tag precision (micro) | 0.951 |
| Tag recall (micro) | 0.921 |
| Tag F1 (micro) | 0.935 |
| needs_review agreement | 0.989 (89/90) |
| Samples with identical tags in every run | 29/30 |
| Samples with identical needs_review in every run | 29/30 |
| Mean pairwise tag Jaccard across runs | 0.989 |
| Seconds per draft: mean / p50 / p95 | 8.26 / 8.03 / 15.05 |

## Tags per tag (pooled over runs)

| Tag | Precision | Recall | F1 | Expected (all runs) |
|---|---|---|---|---|
| woodworking | 1.000 | 1.000 | 1.000 | 15 |
| electronics | 1.000 | 1.000 | 1.000 | 18 |
| 3d_printing | 1.000 | 0.444 | 0.615 | 18 |
| laser_cutting | n/a | n/a | n/a | 0 (never expected or drafted) |
| textiles | 1.000 | 1.000 | 1.000 | 15 |
| metalwork | 1.000 | 1.000 | 1.000 | 18 |
| software | 1.000 | 1.000 | 1.000 | 15 |
| repair | 0.818 | 1.000 | 0.900 | 27 |

## needs_review vs staff label (pooled over runs)

| | staff: true | staff: false |
|---|---|---|
| draft: true | 12 | 1 |
| draft: false | 0 | 77 |

## Mismatched cases

| Sample | Run | Expected tags | Drafted tags | Expected review | Drafted review | Reasons |
|---|---|---|---|---|---|---|
| S12 | 1 | electronics, metalwork | electronics, metalwork, repair | False | False |  |
| S15 | 1 | 3d_printing, textiles | repair, textiles | False | False |  |
| S16 | 1 | 3d_printing, electronics | electronics | False | False |  |
| S18 | 1 | 3d_printing, metalwork | metalwork | False | False |  |
| S02 | 2 | 3d_printing, software | software | False | False |  |
| S12 | 2 | electronics, metalwork | electronics, metalwork, repair | False | False |  |
| S15 | 2 | 3d_printing, textiles | repair, textiles | False | False |  |
| S16 | 2 | 3d_printing, electronics | electronics | False | False |  |
| S18 | 2 | 3d_printing, metalwork | metalwork | False | False |  |
| S05 | 3 | software | software | False | True | LLM draft failed (HTTPError); offline draft used instead |
| S12 | 3 | electronics, metalwork | electronics, metalwork, repair | False | False |  |
| S15 | 3 | 3d_printing, textiles | repair, textiles | False | False |  |
| S16 | 3 | 3d_printing, electronics | electronics | False | False |  |
| S18 | 3 | 3d_printing, metalwork | metalwork | False | False |  |
