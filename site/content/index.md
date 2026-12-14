---
jp: 心を読む手
title: mindflayr
nav: Home
sub: Read the agents' minds instead of asking them. Learn skills, classify mistakes, and verify every change against the decisions you already made.
order: 1
---

<p class="lead">mindflayr reads coding-agent sessions recorded in <a href="https://github.com/taituo/wadachi">wadachi</a> format and sorts every turn, tool call and design claim with a fast decision model. The model only sorts. The human decides what matters. Nothing becomes truth without a check.</p>

## Three loops

<div class="cards" markdown="0">
  <a class="card" href="pipeline.html#distill"><div class="k">Loop 1 · 技</div><div class="v">Learn skills</div><div class="d">The same correction across sessions marks a missing skill. Fork just before it, rerun with the skill, and see whether the correction is still needed.</div></a>
  <a class="card" href="pipeline.html#vocabulary-pass-1"><div class="k">Loop 2 · 誤</div><div class="v">Classify mistakes</div><div class="d">Every correction sorted into what the agent got wrong, using a vocabulary that came from the data and was reviewed by a human.</div></a>
  <a class="card" href="pipeline.html#verify-against-decisions"><div class="k">Loop 3 · 決</div><div class="v">Verify against decisions</div><div class="d">Every request and change checked against the choices in your ADRs and studies: aligned, misaligned, or asked before.</div></a>
</div>

## What it reads

Every turn of every session, in any harness wadachi converts. Numbers from a private store stay on the machine that holds it.

<div class="cards" markdown="0">
  <div class="card"><div class="k">手 · Turn role</div><div class="v">Intent or correction</div><div class="d">Did the message start a task, let the agent go on, refine its work, or stop it?</div></div>
  <div class="card"><div class="k">結 · Outcome</div><div class="v">Done or partial</div><div class="d">How the turn ended: done, partial, failed, or the agent asked back.</div></div>
  <div class="card"><div class="k">声 · Own typing</div><div class="v">Typed or template</div><div class="d">The human's own words, told apart from orchestrator templates and pasted logs.</div></div>
  <div class="card"><div class="k">信 · Confidence</div><div class="v">Calibrated or not</div><div class="d">Every answer keeps its probabilities, and step 4 checks whether 0.8 really means 80 %.</div></div>
</div>

## What's in here

<div class="cards" markdown="0">
  <a class="card" href="pipeline.html"><div class="k">02 · 工程</div><div class="v">Pipeline</div><div class="d">Record, count, vocabulary, classify, measure, distill, verify against decisions.</div></a>
  <a class="card" href="layers.html"><div class="k">03 · 注釈層</div><div class="v">Layers</div><div class="d">What mindflayr writes into a wadachi store, and the commands that write it.</div></a>
  <a class="card" href="privacy.html"><div class="k">04 · 秘密</div><div class="v">Privacy</div><div class="d">Transcripts are private. Every destination is named before anything is sent.</div></a>
  <a class="card" href="roadmap.html"><div class="k">05 · 道標</div><div class="v">Roadmap</div><div class="d">Milestones from the first baseline to verifying an ADR, and the open questions.</div></a>
</div>
