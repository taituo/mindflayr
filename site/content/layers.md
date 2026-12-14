---
jp: 注釈層
title: Layers
sub: wadachi is the input and the output. Every label points at an event; nothing is copied out of the record.
order: 3
---

<p class="lead">mindflayr writes wadachi annotation layers, one file per layer and session, next to the sessions they describe. <code>wadachi validate</code> checks them like any other layer.</p>

## Commands

```sh
pip install 'mindflayr[jev] @ git+https://github.com/taituo/mindflayr'

mindflayr count                      # step 1, layer mf_counts (no model)
mindflayr report                     # totals only, never message content
mindflayr classify --dry-run         # what would be sent, and how much
mindflayr classify --show            # exactly what would leave the machine
mindflayr classify --backend laya    # local, nothing leaves the machine
```

## Layers

| Layer | Step | origin |
|---|---|---|
| `mf_counts` | 1 | observed, rule `mindflayr-count/1` |
| `mf_base`, `turn_role` | 3, generic questions | synthetic |
| `mf_reaction`, `mf_mistake`, `mf_quality` | 3, after the vocabulary | synthetic |
| `mf_work`, `mf_action`, `mf_tool` | 3, after the vocabulary | synthetic |
| `mf_claim`, `mf_alignment` | 6 | synthetic |

## One line

```json
{"by":{"kind":"rule","ref":"mindflayr-count/1"},"layer":"mf_counts","on":"e_c05e39ef6410d3bf","origin":"observed","v":{"caps":0,"chars":67,"code_share":0,"excl":0,"excl_runs":0,"lines":1,"lower_start":false,"quest":0,"source":"typed","swears":0,"words":12}}
```

A model's line carries its probabilities and names the model in `by.ref`. It stays `synthetic` until a person confirms it.
