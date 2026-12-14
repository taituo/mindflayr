"""The `mindflayr` command.

    mindflayr count  [--store DIR] [SESSION_ID...]   step 1: counting layer mf_counts
    mindflayr report [--store DIR] [SESSION_ID...]   totals from mf_counts; never prints content
    mindflayr classify [--backend jev|laya] [--dry-run | --show] [SESSION_ID...]
                                                     step 3: mf_base and turn_role layers
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .store import default_store


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="mindflayr", description="Read coding agents' minds from wadachi records.")
    parser.add_argument("--version", action="version", version=f"mindflayr {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    def common(p: argparse.ArgumentParser) -> None:
        p.add_argument("sessions", nargs="*", help="session ids; default all in the store")
        p.add_argument("--store", type=Path, default=default_store())

    p = sub.add_parser("count", help="step 1: count caps, !, swearing, code share, typed or pasted")
    common(p)
    p = sub.add_parser("report", help="totals from the counting layer")
    common(p)
    p = sub.add_parser("classify", help="step 3: classify turns with a System One model")
    common(p)
    p.add_argument("--backend", choices=["jev", "laya"], default="jev")
    p.add_argument("--model", help="jev: model id (default jev-latest); laya: checkpoint (default multilingual)")
    p.add_argument("--jobs", type=int, default=8)
    p.add_argument("--force", action="store_true", help="classify sessions that already have the layer")
    p.add_argument("--dry-run", action="store_true", help="count what would be sent, send nothing")
    p.add_argument("--show", action="store_true", help="print what would be sent, send nothing")

    args = parser.parse_args(argv)
    if args.command == "count":
        from .count import run

        return run(args.store, args.sessions)
    if args.command == "report":
        from .count import report

        print(report(args.store, args.sessions))
        return 0
    from .classify import main as classify

    return classify(args.store, args.sessions, args.backend, args.model, args.force,
                    args.dry_run, args.show, args.jobs)


if __name__ == "__main__":
    sys.exit(main())
