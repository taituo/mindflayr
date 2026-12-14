# mindflayr

<p align="center"><img src="site/assets/img/mindflayr-400.png" alt="A dithered hand crawling over a transcript" width="320"></p>

Read the agents' minds instead of asking them. Docs:
[taituo.github.io/mindflayr](https://taituo.github.io/mindflayr/).

mindflayr reads coding-agent sessions recorded in [wadachi](https://github.com/taituo/wadachi)
format and runs three loops over them with a fast decision model:

1. **Learn skills:** repeated corrections become skill candidates, tested
   before they are kept.
2. **Classify mistakes:** every correction is sorted into what the agent got
   wrong, from a vocabulary built from the data.
3. **Verify against decisions:** every mistake, change and request is checked
   against the decision choices recorded in ADRs and studies.

Everything else (facts, dropped threads, time and money) is a by-product of
these three.

> The model only sorts. The human decides what matters. Nothing becomes truth
> without a check.

## Why

Every session is a record of what was asked, what the agent did, and how the
human reacted. Today that record is thrown away or squeezed into a summary. The
corrections, sidetracks, half-finished offers and repeated questions in it are
the most honest feedback an agent setup will ever get. mindflayr turns them
into numbers, rules and skills, and measures whether those are right.

## Principles

1. **wadachi is the input, wadachi is the output.** mindflayr reads a wadachi
   store and writes annotation layers back into it. Every label points to an
   event. Nothing is copied out of the record.
2. **Vocabulary before labels.** Categories come from the data, are reviewed by
   a human, and are versioned. No category is guessed up front.
3. **Count before classifying.** Anything a rule can count gets counted by a
   rule. A model is used only where meaning is needed.
4. **Measured or it does not exist.** Every label set has a hand-labelled
   ground truth and published scores. A threshold comes from a measurement,
   never from intuition.
5. **Synthetic stays synthetic.** Model output is marked `synthetic`, keeps its
   probabilities, and becomes `human` only when a person confirms it.
6. **Decide where transcripts may go before sending them anywhere.** See
   [Privacy](#privacy).

## First reading

The first pass ran the generic question set over a real store, with Jev via
OpenRouter. Many answers came back with low confidence: generic categories do
not fit real sessions well, which is why the vocabulary comes from the data
(step 2). Numbers from a private store stay in `reports/` and never go into
this repository.

## Pipeline

```
 0 record ─▶ 1 count ─▶ 2 vocabulary ─▶ 3 classify ─▶ 4 measure ─▶ 5 distill
                              ▲               │              │
                              └── human review┘   6 designs ◀┘
```

### 0. Record

`wadachi dump` covers what was asked, what the agent did and answered, the
human's reaction, and time and cost (`usage` events, digests). Missing
harnesses get converters in wadachi, not here.

### 1. Count (no model)

Plain counting over the human's own text, after stripping code blocks,
inline code, paths, URLs, stack traces and identifiers:

- full-caps words, exclamation marks, question marks
- swear words, from a short hand-written Finnish (and English) list in `lexicon/`
- tokens that are not real words: typo candidates versus valid inflected
  Finnish, checked with a Finnish word list or morphological analyser, plus
  a personal allow-list for project names and jargon
- **own typing versus pasted text:** typo rate, line structure, length,
  lowercase starts, paste markers. A pasted error log has no typos and many
  lines; a typed prompt is the reverse.
- message length, time of day, gaps between turns

Output layer: `mf_counts` (`origin: observed`, rule `mindflayr-count/1`).
Only "angry without swearing" needs a model, in step 3.

### 2. Vocabulary pass (pass 1)

The categories come from the data:

1. Sample turns across harnesses, projects and months.
2. A larger model proposes categories from the samples, for several axes:
   - **reaction:** how the human responded, e.g. approve, refine, correct,
     redirect, vent, ask why
   - **work:** what kind of work the turn was, e.g. feature, fix, review,
     research, ops, planning
   - **action:** what the agent did, e.g. built, explained, asked, refused,
     sidetracked
   - **mistake:** what the agent got wrong when the human corrected it, e.g.
     misread the request, wrong scope or file, unverified claim, broke
     something, ignored a decision, wandered off on a sidetrack
   - **request quality:** valid, valid but vague, already answered,
     misaligned with a decision (point 1)
   - **tools:** what each tool call was for, from `kind`, tool name and
     argument patterns
3. Merge, dedupe, and give each category a one-line definition and two
   examples.
4. **A human reviews the list.** It is saved as `vocab/<axis>.yaml`,
   versioned. A changed vocabulary means a new pass.

### 3. Classify (pass 2)

- **Fast model:** a System One decision model, one request per turn with the
  vocabulary as `Choice` criteria, plus `Noul` and `Score` questions for
  quality. Each answer keeps its probability distribution. Backends share the
  same question format, so step 4 measures them against each other:
  - `jev`: TypeSafe Jev, hosted (TypeSafe API, or OpenRouter)
  - `laya`: Laya, open weights (Apache-2.0), runs locally. Its `multilingual`
    checkpoint is the default, because the English one is the wrong choice for
    Finnish.
- **Escalation:** a larger model re-checks a random sample plus every answer
  whose confidence is below the measured threshold. Where the two disagree, the
  case goes to the review queue.
- **Language:** classify in the original language. The human does not mix
  languages within a turn, so Finnish turns stay Finnish. Translate only if the
  Finnish ground-truth scores drop.
- **Decision tree:** fit a small, readable tree over labels, counts and
  digest features to explain outcomes. For example, what predicts a correction
  or a `partial` ending, by harness, model, project and hour. Readable beats
  accurate here.

Output layers: `mf_reaction`, `mf_work`, `mf_action`, `mf_mistake`,
`mf_quality`, `mf_tool`, all `synthetic`, with `by.ref` naming the model and the
vocabulary version.

### 4. Measure

- **Ground truth:** about 50 turns labelled by hand for each axis, with at
  least a third in Finnish, stratified so rare classes appear. Stored as
  `human` annotations in the store, never shown to the model.
- **Known facts:** claims from your own ADRs, studies, test and system
  documentation that are verifiably true or false, used to test step 6.
- **Scores:** per-class precision and recall, confusion matrix, and a
  calibration check (does 0.8 mean right 80 % of the time?). Each published
  as `eval/<axis>-<vocab-version>.md`.
- **Gate:** an axis whose scores do not clear its bar feeds nothing
  downstream.

### 5. Distill

- **Facts to keep:** stable statements the human made or confirmed, with
  citations to events.
- **Rules for agent behaviour:** the same correction across sessions marks a
  missing skill. Each candidate is tested the wadachi way: fork a session just
  before the correction, rerun it with the skill, and see whether the
  correction is still needed. Held-out sessions are the proof.
- **Flashbacks (muscle memory):** trigger words and synonyms that came just
  before a skill turned out to be needed, learned from the record. The harness
  then loads the skill by reflex instead of hoping the model notices, and warns
  the human when a request looks misaligned.
- **Déjà vu:** the same question asked again across sessions, meaning a fact
  was not kept.
- **Forgotten threads:** offers the agent made that nobody took up ("want me
  to…"), spikes and sidetracks that were started and never followed, and how
  far each sidetrack went before it was dropped.
- **Time and money:** per category, per harness, per model. Where the work
  went, which categories end `partial`, and what each correction cost.
- **Study the models:** the same labels across harnesses and models show how
  each model behaves: which one gets corrected most, for which mistakes, which
  ones wander off, which ones ask too much. This is a model study built from real
  work, not from a benchmark.

### 6. Verify against decisions

Each ADR, design and study records decision choices: what was chosen, and
what was rejected. Every classified mistake, change and request is checked
against them. Did the agent do something a decision ruled out? Did the human
ask for something that contradicts a decision? Is a decision followed at all?
Each request and change is marked `aligned`, `misaligned` or `asked before`
(déjà vu), with a probability.

Code is just text to a decision model, but it goes in chunks that fit the
model's context (Jev: 32,000 tokens; Laya: 512 to 1,024): one file, one diff,
or one stretch of a transcript per request.

The same machinery is applied to the plans themselves:

1. Split each ADR, design and study into atomic claims.
2. Follow each claim forward through later sessions, commits and landmarks: was
   it followed, contradicted, or ignored?
3. Score each claim's alignment, with a probability.
4. **Jury for disputed claims:** several models vote independently, and a
   human decides the cases where they disagree.
5. Compare test documentation with system documentation: what is specified
   but untested, and what is tested but unspecified.

Output: `mf_claim` and `mf_alignment` layers, and an alignment report per
document.

## Use

```sh
pip install 'mindflayr[jev] @ git+https://github.com/taituo/mindflayr'   # or [laya]

mindflayr count                      # step 1, layer mf_counts (no model)
mindflayr report                     # totals only, never message content
mindflayr classify --dry-run         # what step 3 would send, and how much
mindflayr classify --show            # exactly what would leave the machine
mindflayr classify --backend jev     # OPENROUTER_API_KEY or TYPESAFE_API_KEY
mindflayr classify --backend laya    # local, nothing leaves the machine
```

The store defaults to `$WADACHI_STORE` or `~/.wadachi/store`. Every command
is idempotent and writes wadachi annotation layers
(`annotations/<layer>/<session-id>.jsonl`). `wadachi validate` checks them.

| Layer | Step | origin |
|---|---|---|
| `mf_counts` | 1 | observed (rule `mindflayr-count/1`) |
| `mf_base`, `turn_role` | 3, generic questions `mindflayr-base/1` | synthetic |
| `mf_reaction`, `mf_work`, `mf_action`, `mf_mistake`, `mf_quality`, `mf_tool` | 3, after step 2 | synthetic |
| `mf_claim`, `mf_alignment` | 6 | synthetic |

Planned commands: `vocab`, `eval`, `distill`, `claims`.

This repository holds code, lexicons, vocabularies and evaluation scores
only. Transcripts, stores, ground-truth labels and reports never go to git
(see `.gitignore`). Reports go to `reports/` as Markdown, which git ignores.

Planned: a skill (next to wadachi's and ksess's) that lets an agent ask the
labelled store things like "what did I correct most this week?" or "which
offers did I drop last week?".

## Privacy

Transcripts are private. Every step that calls a hosted model sends transcript
text to that provider, so each destination is named here before it is used:

| Destination | Allowed | For |
|---|---|---|
| OpenRouter → TypeSafe Jev | yes (2026-12-14) | step 3 fast pass |
| Anthropic API (Haiku or larger) | **decide before step 3** | vocabulary proposals, escalation, jury |
| Laya, local (CPU or Apple silicon) | yes | step 3 fast pass, nothing leaves the machine |
| Other local model | yes | fallback for any of the above |

Always: apply wadachi's `secrets` layer, leave `noise` out, never send tool
output unless an axis needs it, and use `--show` to see exactly what will be
sent before a run.

## Milestones

1. **M0, baseline:** generic questions over the store with Jev. Done
   2026-12-14, written by the wadachi-side prototype as layer `jev`. From now
   on mindflayr writes them as `mf_base`.
2. **M1, count:** `mf_counts` with lexicons, plus a first "how often angry,
   swearing, caps, own typing" report. Done 2026-12-14, including telling
   orchestrator templates apart from the human's own typing.
3. **M1b, Laya:** run `mf_base` with Laya locally and compare it with Jev on
   the same turns.
4. **M2, ground truth:** 50 hand-labelled turns, Finnish included. Measure M0
   against it.
5. **M3, vocabulary:** reaction, mistake and request-quality axes reviewed,
   pass 2 run, measured.
6. **M4, distill:** first repeated-correction skill candidate, tested by
   fork-and-rerun.
7. **M5, tools:** tools axis, and time and money per category.
8. **M6, designs:** one ADR split into claims and followed through
   the record, with the jury.

## Open questions

- Which larger model does the vocabulary and escalation work: hosted, or
  local?
- Is a turn the right unit for reactions, or a turn plus the next turn's
  prompt?
- How are Kiro sessions brought in: a wadachi converter, or ksess?
- Where does the ground truth live, so it never leaks into a prompt?
