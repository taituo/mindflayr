"""Step 3: classify turns with a System One decision model.

One request per turn. Backends share one question format (choice, score,
noul), so the same questions run on any of them and step 4 can compare:

    jev   TypeSafe Jev, hosted: TYPESAFE_API_KEY, or OPENROUTER_API_KEY via OpenRouter
    laya  Laya, open weights (Apache-2.0), local; `multilingual` checkpoint for Finnish

Layers written, all `synthetic`: `mf_base` (every answer with its
probabilities) and wadachi's `turn_role`. The secrets layer is applied and
noise is left out first. Tool output is never sent.
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
import time
from pathlib import Path

from wadachi.canonical import dumps
from wadachi.digest import digests

from . import store as S

QSET = "mindflayr-base/1"
LAYER = "mf_base"
MAX_PROMPT = 4000
MAX_AGENT = 1500

QUESTIONS: dict[str, dict] = {
    "turn_role": {
        "type": "choice",
        "instructions": "What the human's message does in the conversation with the coding agent.",
        "criteria": {
            "intent": "Starts a new goal or task.",
            "continue": "Lets the agent go on: approval, 'yes', 'go ahead', or an answer to the agent's question that keeps the direction.",
            "refine": "Adjusts or adds to what the agent just did, without saying it was wrong.",
            "interrupt": "Stops or redirects the agent because it went wrong or misunderstood.",
        },
    },
    "correction": {
        "type": "noul",
        "instructions": "The human says or implies that the agent did something wrong or misunderstood them, in the message or in messages sent while it worked.",
    },
    "venting": {
        "type": "noul",
        "instructions": "The human's message contains frustration, swearing or venting, not only instructions.",
    },
    "clarity": {
        "type": "score",
        "instructions": "How fully the human's message specifies what the agent should do, given the previous agent message.",
        "criteria": [
            "Unclear: the agent has to guess what is wanted.",
            "Partly specified: the goal is clear, important details are missing.",
            "Clear: the goal and the key details are given.",
            "Exact: precise and checkable, nothing left to guess.",
        ],
    },
    "outcome": {
        "type": "choice",
        "instructions": "How the turn ended, judged from the agent's last message and the activity line (letters count tool calls, '!' failures, 'x' an interrupt).",
        "criteria": {
            "done": "The agent finished what was asked.",
            "partial": "The agent did part of it.",
            "failed": "The agent hit errors it did not resolve, or gave up.",
            "asked": "The agent ended by asking the human a question or for a decision.",
            "interrupted": "The human cut the turn off.",
            "unclear": "The record does not show how it ended.",
        },
    },
}


def _cut(text: str | None, limit: int, tail: bool = False) -> str | None:
    if text is None or len(text) <= limit:
        return text
    return "…" + text[-limit:] if tail else text[:limit] + "…"


def turn_states(events: list[dict]) -> list[tuple[str, dict]]:
    """(prompt event id, state) for every turn started by a prompt."""
    lines = dict(digests(events))
    turns: dict[int, list[dict]] = {}
    for e in events:
        if isinstance(e.get("turn"), int):
            turns.setdefault(e["turn"], []).append(e)
    out = []
    last_agent: str | None = None
    for n in sorted(turns):
        turn = turns[n]
        said = [S.text_of(e) for e in turn if e.get("type") == "assistant_text" and S.text_of(e)]
        if n >= 1 and turn[0].get("type") == "prompt":
            prompt = turn[0]
            out.append((prompt["id"], {
                "sender": prompt.get("actor"),
                "previous_agent_message": last_agent,
                "message": _cut(S.text_of(prompt), MAX_PROMPT),
                "sent_while_working": [_cut(S.text_of(e), MAX_PROMPT) for e in turn if e.get("type") == "steer"],
                "agent_last_message": _cut(said[-1], MAX_AGENT, tail=True) if said else None,
                "activity": lines.get(prompt["id"]),
            }))
        if said:
            last_agent = _cut(said[-1], MAX_AGENT, tail=True)
    return out


# --- answers, normalised across backends -------------------------------------

def _get(a: object, *names: str):
    for name in names:
        if isinstance(a, dict) and name in a:
            return a[name]
        if hasattr(a, name):
            return getattr(a, name)
    return None


def _r(x) -> float | None:
    return None if x is None else round(float(x), 3)


def normalise(kind: str, a: object) -> dict:
    if kind == "noul":
        return {"p": _r(_get(a, "noul", "probability", "p", "p_true"))}
    probs = _get(a, "probabilities") or {}
    out = {"confidence": _r(_get(a, "confidence")), "p": {str(k): _r(v) for k, v in dict(probs).items()}}
    if kind == "choice":
        out["choice"] = _get(a, "choice")
    else:
        out["score"] = _r(_get(a, "score"))
    return {k: v for k, v in out.items() if v is not None}


def annotate(on: str, model_ref: str, answers: dict) -> list[tuple[str, dict]]:
    by = {"kind": "model", "ref": model_ref}
    at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    clean = {name: normalise(QUESTIONS[name]["type"], a) for name, a in answers.items() if name in QUESTIONS}
    out = [(LAYER, {"on": on, "layer": LAYER, "v": {"q": QSET, "answers": clean}, "by": by, "origin": "synthetic", "at": at})]
    role = clean.get("turn_role", {}).get("choice")
    if role in QUESTIONS["turn_role"]["criteria"]:
        out.append(("turn_role", {"on": on, "layer": "turn_role", "v": role, "by": by, "origin": "synthetic", "at": at}))
    return out


# --- backends -------------------------------------------------------------------

class JevBackend:
    def __init__(self, model: str | None = None):
        from typesafe_sdk import AsyncTypeSafeClient

        kwargs: dict = {}
        if not os.environ.get("TYPESAFE_API_KEY"):
            key = os.environ.get("OPENROUTER_API_KEY")
            if not key:
                raise RuntimeError("set TYPESAFE_API_KEY or OPENROUTER_API_KEY")
            kwargs = {"api_key": key, "base_url": "https://openrouter.ai/api"}
        self.client = AsyncTypeSafeClient(**kwargs)
        self.model = model

    async def ask(self, state: dict) -> tuple[str, dict]:
        r = await self.client.system_one(state=state, questions=QUESTIONS, model=self.model)
        return r.model, r.answers

    async def close(self) -> None:
        await self.client.__aexit__(None, None, None)


class LayaBackend:
    """Local and synchronous; runs in a worker thread. Defaults to the multilingual checkpoint."""

    def __init__(self, model: str | None = None):
        from laya import Router

        self.router = Router()
        self.model = model or "multilingual"
        self.lock = asyncio.Lock()

    async def ask(self, state: dict) -> tuple[str, dict]:
        async with self.lock:
            res = await asyncio.to_thread(self.router.predict, state, QUESTIONS, model=self.model)
        routed = (res.get("routing") or {}).get("model", self.model)
        return f"laya/{routed}", res["answers"]

    async def close(self) -> None:
        return None


BACKENDS = {"jev": JevBackend, "laya": LayaBackend}


# --- running ----------------------------------------------------------------------

def plan(store: Path, only: list[str] | None, force: bool) -> list[tuple[str, list[tuple[str, dict]]]]:
    todo = []
    for sid, path in S.sessions(store, only):
        if not force and S.has_layer(store, LAYER, sid):
            continue
        states = turn_states(S.clean(store, sid, S.read_events(path)))
        if states:
            todo.append((sid, states))
    return todo


async def run(store: Path, todo, backend, jobs: int) -> tuple[int, int]:
    sem = asyncio.Semaphore(jobs)

    async def ask(state: dict):
        async with sem:
            return await backend.ask(state)

    done = failed = 0
    for sid, states in todo:
        results = await asyncio.gather(*(ask(s) for _, s in states), return_exceptions=True)
        bad = [r for r in results if isinstance(r, BaseException)]
        if bad:
            failed += len(bad)
            print(f"{sid}: not written, {len(bad)} turn(s) failed: {type(bad[0]).__name__}: {bad[0]}", file=sys.stderr)
            continue
        layers: dict[str, list[dict]] = {LAYER: [], "turn_role": []}
        for (on, _), (model_ref, answers) in zip(states, results):
            for layer, line in annotate(on, model_ref, answers):
                layers[layer].append(line)
        for layer, lines in layers.items():
            S.write_layer(store, layer, sid, lines)
        done += 1
        print(f"{sid}\t{len(states)} turns", file=sys.stderr)
    return done, failed


def main(store: Path, only: list[str], backend: str, model: str | None, force: bool,
         dry_run: bool, show: bool, jobs: int, instance=None) -> int:
    todo = plan(store, only, force)
    turns = sum(len(s) for _, s in todo)
    chars = sum(len(json.dumps(st, ensure_ascii=False)) for _, s in todo for _, st in s)
    print(f"{len(todo)} session(s), {turns} turn(s), {chars} characters of state", file=sys.stderr)
    if show:
        for sid, states in todo:
            for on, st in states:
                print(dumps({"session": sid, "on": on, "state": st}))
    if dry_run or show or not todo:
        return 0

    async def go():
        b = instance or BACKENDS[backend](model)
        try:
            return await run(store, todo, b, jobs)
        finally:
            await b.close()

    try:
        done, failed = asyncio.run(go())
    except (ImportError, RuntimeError) as err:
        print(f"{backend}: {err}  (pip install 'mindflayr[{backend}]')", file=sys.stderr)
        return 2
    print(f"{done} session(s) written, {failed} turn(s) failed", file=sys.stderr)
    return 1 if failed else 0
