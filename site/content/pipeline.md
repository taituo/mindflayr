---
jp: 工程
title: Pipeline
sub: Count before classifying, build the vocabulary before labelling, and measure before trusting anything.
order: 2
---

<p class="lead">Seven steps. Steps 2 and 3 are two passes: first find the vocabulary in the data, then label with it. The same goes for tools.</p>

```
 0 record ─▶ 1 count ─▶ 2 vocabulary ─▶ 3 classify ─▶ 4 measure ─▶ 5 distill
                              ▲               │              │
                              └── human review┘   6 decisions ◀┘
```

## Record

`wadachi dump` covers what was asked, what the agent did and answered, how the human reacted, and the time and cost of each turn. Missing harnesses get converters in wadachi, not here.

## Count (no model)

Plain counting over the human's own text, with code blocks, paths, URLs, stack traces and identifiers stripped first.

- full-caps words that read as shouting (not acronyms, labels or HYPHEN-NAMES), exclamation marks, question marks
- swear words, from a short hand-written Finnish and English list
- **own typing, templates or pasted text:** an opening seen in three or more sessions is a template written by a program or an orchestrator. A pasted log has traces and many lines.
- typo candidates versus valid inflected Finnish (next), message length, time of day

Layer `mf_counts`, `observed`. Only "angry without swearing" needs a model.

## Vocabulary (pass 1)

The categories come from the data. A larger model proposes them from sampled turns, a human reviews the list, and it is versioned in `vocab/<axis>.yaml`.

- **reaction:** approve, refine, correct, redirect, vent, ask why
- **mistake:** misread the request, wrong scope, unverified claim, broke something, ignored a decision, wandered off
- **request quality:** valid, valid but vague, already answered, misaligned with a decision
- **work**, **action** and **tools**: what the turn was, what the agent did, what each tool call was for

## Classify (pass 2)

A System One decision model answers typed questions per turn: `choice`, `score` and `noul`, each with probabilities. Backends share the question format, so they can be measured against each other.

| Backend | Where | Note |
|---|---|---|
| `jev` | hosted, TypeSafe or OpenRouter | 32,000-token context |
| `laya` | local, open weights (Apache-2.0) | the `multilingual` checkpoint for Finnish |

A larger model re-checks a random sample plus every answer under the measured confidence threshold. Disagreements go to a human. Turns are classified in their original language, and translated only if the Finnish scores drop.

## Measure

About 50 hand-labelled turns per axis, a third in Finnish, kept as `human` annotations that never reach a prompt. Precision, recall, a confusion matrix and a calibration check per axis. An axis that misses its bar feeds nothing downstream.

## Distill

- **Skills:** repeated corrections become skill candidates, proven by forking a session before the correction and rerunning it
- **Flashbacks (muscle memory):** words that came just before a skill turned out to be needed, so the harness loads it by reflex
- **Déjà vu:** the same question asked again, meaning a fact was not kept
- **Forgotten threads:** offers nobody took up, spikes never followed
- **Time and money:** where the work went, per category, harness and model
- **Study the models:** which model gets corrected most, and for what, from real work rather than a benchmark

## Verify against decisions

ADRs, designs and studies record what was chosen and what was rejected. Every mistake, change and request is checked against them and marked `aligned`, `misaligned` or `asked before`, with a probability. The plans themselves are split into claims, followed through later sessions and commits, scored, and sent to a jury of models where they disagree. Code goes in chunks that fit the model: one file, one diff, one stretch of transcript.
