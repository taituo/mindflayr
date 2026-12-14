---
jp: 秘密
title: Privacy
sub: Transcripts are private. Every destination is named before anything is sent, and nothing derived from them goes to git.
order: 4
---

<p class="lead">Every step that calls a hosted model sends transcript text to that provider, so each destination is written down before it is used.</p>

## Destinations

| Destination | Allowed | For |
|---|---|---|
| OpenRouter → TypeSafe Jev | yes | step 3 fast pass |
| Anthropic API | decide before step 3 | vocabulary, escalation, jury |
| Laya, local | yes | step 3, nothing leaves the machine |
| Other local model on the Mac | yes | fallback for any of the above |

## Always

- apply wadachi's `secrets` layer and leave `noise` out
- never send tool output unless an axis needs it
- run `--show` to see exactly what will be sent
- keep stores, ground truth and reports out of git; the repository holds code, lexicons, vocabularies and scores
