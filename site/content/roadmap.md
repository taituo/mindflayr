---
jp: 道標
title: Roadmap
sub: From the first baseline to verifying an ADR against everything that happened after it.
order: 5
---

## Milestones

| | Milestone | Status |
|---|---|---|
| M0 | Baseline: generic questions over the store with Jev | done |
| M1 | Count: caps, swearing, own typing versus templates | done |
| M1b | Laya locally on the same turns, compared with Jev | next |
| M2 | Ground truth: 50 hand-labelled turns, Finnish included | |
| M3 | Vocabulary: reaction, mistake and request-quality axes | |
| M4 | Distill: first skill candidate, proven by fork-and-rerun | |
| M5 | Tools, and time and money per category | |
| M6 | One ADR split into claims and followed through the record | |

## Open questions

- Which larger model builds the vocabulary and escalates: hosted, or local on the Mac?
- Is a turn the right unit for reactions, or a turn plus the next prompt?
- Kiro sessions: a wadachi converter, or ksess?
- Where does the ground truth live, so it never leaks into a prompt?
