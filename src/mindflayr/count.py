"""Step 1: count, no model (rule mindflayr-count/1).

Everything here is plain counting over the human's own text after code,
paths, URLs, traces and identifiers are stripped. Output layer `mf_counts`,
`origin: observed`, one annotation per human prompt or steer.
"""

from __future__ import annotations

import re
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path

from . import store as S

RULE = "mindflayr-count/1"
LAYER = "mf_counts"
LEXICON = Path(__file__).parent / "lexicon"

FENCE = re.compile(r"```.*?(?:```|\Z)", re.S)
INLINE = re.compile(r"`[^`\n]*`")
URL = re.compile(r"\b(?:https?|ssh|git|file|wss?)://\S+")
TRACE_LINE = re.compile(
    r"^\s*(?:at \S|File \"|Traceback|\w+(?:Error|Exception):|error(?:\[\w+\])?:|warning:|panicked at|\$ |>>> |\d+ (?:passed|failed))"
)
LETTERS = re.compile(r"[^\W\d_]+(?:[-'’][^\W\d_]+)*")
CAMEL = re.compile(r"[a-zäöå][A-ZÄÖÅ]")


def _words_file(name: str) -> list[str]:
    out = []
    for line in (LEXICON / name).read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        out += line.split()
    return out


@lru_cache(maxsize=1)
def lexicon() -> tuple[tuple[str, ...], frozenset[str]]:
    swears = tuple(sorted({w.lower() for f in ("swear-fi.txt", "swear-en.txt") for w in _words_file(f)}, key=len, reverse=True))
    return swears, frozenset(_words_file("acronyms.txt"))


def strip_code(text: str) -> tuple[str, int]:
    """The prose of a message, and how many characters of it were code, URLs or traces."""
    prose = FENCE.sub(" ", text)
    prose = INLINE.sub(" ", prose)
    prose = URL.sub(" ", prose)
    kept = [line for line in prose.split("\n") if not TRACE_LINE.match(line)]
    prose = "\n".join(kept)
    return prose, max(0, len(text) - len(prose))


def _is_identifier(token: str) -> bool:
    core = token.strip(".,:;!?()[]{}\"'«»")
    return (
        any(c in core for c in "/\\=_<>@#$%{}[]|")
        or "." in core.strip(".")
        or any(c.isdigit() for c in core)
        or bool(CAMEL.search(core))
    )


def words(prose: str) -> list[str]:
    out = []
    for token in prose.split():
        if _is_identifier(token):
            continue
        out += LETTERS.findall(token)
    return out


def swear_hits(ws: list[str]) -> list[str]:
    stems, _ = lexicon()
    hits = []
    for w in ws:
        lw = w.lower()
        for stem in stems:
            if lw.startswith(stem):
                hits.append(stem)
                break
    return hits


def caps_words(prose: str) -> list[str]:
    """Full-caps words that read as shouting: not acronyms, not LABELS: or HYPHEN-NAMES."""
    _, acronyms = lexicon()
    out = []
    for token in prose.split():
        if _is_identifier(token) or token.rstrip("\"')»").endswith(":") or "-" in token.strip("-"):
            continue
        out += [w for w in LETTERS.findall(token) if len(w) >= 2 and w.isupper() and w not in acronyms]
    return out


def prefix_key(text: str) -> str:
    return " ".join(text.lower().split())[:40]


def count_text(text: str, template: bool = False) -> dict:
    prose, code_chars = strip_code(text)
    ws = words(prose)
    lines = text.count("\n") + 1
    trace_lines = sum(1 for line in text.split("\n") if TRACE_LINE.match(line))
    code_share = round(code_chars / len(text), 2) if text else 0
    caps = caps_words(prose)
    first = next((c for c in prose if c.isalpha()), "")
    if template:
        source = "template"
    elif trace_lines >= 2 or code_share > 0.6 or lines >= 25:
        source = "pasted"
    elif code_share > 0.2 or trace_lines:
        source = "mixed"
    else:
        source = "typed"
    v = {
        "chars": len(text),
        "lines": lines,
        "words": len(ws),
        "caps": len(caps),
        "excl": prose.count("!"),
        "excl_runs": len(re.findall(r"!{2,}", prose)),
        "quest": prose.count("?"),
        "swears": len(swear_hits(ws)),
        "code_share": code_share,
        "lower_start": bool(first) and first.islower(),
        "source": source,
    }
    return v


def templates(store: Path, min_sessions: int = 3) -> set[str]:
    """Message openings seen in several sessions: written by a program or an orchestrating agent."""
    seen: dict[str, set[str]] = {}
    for sid, path in S.sessions(store):
        for e in S.human_messages(S.read_events(path)):
            key = prefix_key(S.text_of(e) or "")
            if len(key) >= 20:
                seen.setdefault(key, set()).add(sid)
    return {k for k, sids in seen.items() if len(sids) >= min_sessions}


def annotations(events: list[dict], tpl: frozenset[str] | set[str] = frozenset()) -> list[dict]:
    out = []
    for e in S.human_messages(events):
        text = S.text_of(e)
        if text is None:
            continue
        out.append({"on": e["id"], "layer": LAYER, "v": count_text(text, prefix_key(text) in tpl),
                    "by": {"kind": "rule", "ref": RULE}, "origin": "observed"})
    return out


def run(store: Path, only: list[str] | None = None) -> int:
    written = seen = 0
    tpl = templates(store)
    for sid, path in S.sessions(store, only):
        seen += 1
        events = S.clean(store, sid, S.read_events(path))
        if S.write_layer(store, LAYER, sid, annotations(events, tpl)):
            written += 1
    print(f"{seen} session(s) counted, {written} layer file(s) written or changed", file=sys.stderr)
    return 0


def report(store: Path, only: list[str] | None = None) -> str:
    """Totals only: no message content is printed. "Typed" means the human's own typing."""
    n = typed = 0
    total: Counter = Counter()
    with_all: Counter = Counter()
    with_typed: Counter = Counter()
    source: Counter = Counter()
    months: dict[str, Counter] = {}
    stems: Counter = Counter()
    for sid, path in S.sessions(store, only):
        anns = {a["on"]: a["v"] for a in S.read_layer(store, LAYER, sid)}
        if not anns:
            continue
        events = S.clean(store, sid, S.read_events(path))
        for e in S.human_messages(events):
            v = anns.get(e.get("id"))
            if v is None:
                continue
            n += 1
            own = v["source"] == "typed"
            typed += own
            source[v["source"]] += 1
            month = (e.get("t") or "unknown")[:7]
            m = months.setdefault(month, Counter())
            m["msgs"] += 1
            m["typed"] += own
            for k in ("caps", "excl", "swears", "excl_runs", "lower_start"):
                hit = bool(v[k])
                with_all[k] += hit
                if own:
                    with_typed[k] += hit
                    total[k] += int(v[k])
                    if hit and k in ("caps", "excl", "swears"):
                        m[k] += 1
            if own:
                total["words"] += v["words"]
                stems.update(swear_hits(words(strip_code(S.text_of(e) or "")[0])))

    def pct(x: int, of: int) -> str:
        return f"{100 * x / of:.1f} %" if of else "-"

    lines = [
        f"human messages: {n}, own typing: {typed}, words typed: {total['words']}",
        "source: " + ", ".join(f"{k} {c}" for k, c in source.most_common()),
        "",
        "| signal | all messages | own typing | share of own | total in own |",
        "|---|---|---|---|---|",
    ]
    for k, label in (("swears", "swearing"), ("caps", "shouting in caps"), ("excl", "exclamation marks"),
                     ("excl_runs", "!! or more"), ("lower_start", "starts lowercase")):
        tot = total[k] if k != "lower_start" else ""
        lines.append(f"| {label} | {with_all[k]} | {with_typed[k]} | {pct(with_typed[k], typed)} | {tot} |")
    lines += ["", "swear stems (own typing): " + (", ".join(f"{s} {c}" for s, c in stems.most_common()) or "none"), "",
              "| month | messages | own typing | swearing | caps | ! |", "|---|---|---|---|---|---|"]
    for month in sorted(months):
        m = months[month]
        lines.append(f"| {month} | {m['msgs']} | {m['typed']} | {m['swears']} | {m['caps']} | {m['excl']} |")
    return "\n".join(lines)
