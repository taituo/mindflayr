"""Reading a wadachi store and writing annotation layers back into it."""

from __future__ import annotations

import copy
import json
import os
from collections.abc import Iterator
from pathlib import Path

from wadachi.canonical import dumps


def default_store() -> Path:
    return Path(os.environ.get("WADACHI_STORE") or Path.home() / ".wadachi" / "store")


def sessions(store: Path, only: list[str] | None = None) -> Iterator[tuple[str, Path]]:
    for path in sorted((store / "sessions").glob("s_*.jsonl")):
        sid = path.name.split(".")[0]
        if not only or sid in only:
            yield sid, path


def read_events(path: Path) -> list[dict]:
    """The session's events, without its header. Plain JSON: the store was validated when dumped."""
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f][1:]


def read_layer(store: Path, layer: str, sid: str) -> list[dict]:
    path = store / "annotations" / layer / f"{sid}.jsonl"
    if not path.is_file():
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def has_layer(store: Path, layer: str, sid: str) -> bool:
    return (store / "annotations" / layer / f"{sid}.jsonl").is_file()


def write_layer(store: Path, layer: str, sid: str, lines: list[dict]) -> bool:
    """Write one layer file canonically and atomically. Returns False if nothing changed."""
    d = store / "annotations" / layer
    target = d / f"{sid}.jsonl"
    data = "".join(dumps(x) + "\n" for x in lines)
    if not lines and not target.exists():
        return False
    if target.is_file() and target.read_text(encoding="utf-8") == data:
        return False
    d.mkdir(parents=True, exist_ok=True)
    if not lines:
        target.unlink()
        return True
    tmp = d / f".{sid}.jsonl.tmp"
    tmp.write_text(data, encoding="utf-8")
    tmp.replace(target)
    return True


def _pointer_set(obj: object, pointer: str, value: object) -> None:
    parts = [p.replace("~1", "/").replace("~0", "~") for p in pointer.split("/")[1:]]
    for i, part in enumerate(parts):
        last = i == len(parts) - 1
        if isinstance(obj, dict) and part in obj:
            if last:
                obj[part] = value
            obj = obj[part]
        elif isinstance(obj, list) and part.isdigit() and int(part) < len(obj):
            if last:
                obj[int(part)] = value
            obj = obj[int(part)]
        else:
            return


def clean(store: Path, sid: str, events: list[dict]) -> list[dict]:
    """Events with wadachi's secrets layer applied and noise text left out (SPEC.md section 13)."""
    masks = {a["on"]: a["v"] for a in read_layer(store, "secrets", sid)}
    noise = {a["on"] for a in read_layer(store, "noise", sid) if a.get("v") is True}
    out = []
    for e in events:
        if e.get("id") in masks or e.get("id") in noise:
            e = copy.deepcopy(e)
            for pointer in masks.get(e["id"], []):
                _pointer_set(e, pointer, "[masked]")
            if e["id"] in noise and isinstance(e.get("data"), dict) and "text" in e["data"]:
                e["data"]["text"] = "[left out: marked noise]"
        out.append(e)
    return out


def text_of(e: dict) -> str | None:
    text = (e.get("data") or {}).get("text")
    return text if isinstance(text, str) else None


def human_messages(events: list[dict]) -> list[dict]:
    """Prompts and steers the human typed or pasted (not a caller program or a parent agent)."""
    return [e for e in events if e.get("type") in ("prompt", "steer") and e.get("actor") == "human"]
