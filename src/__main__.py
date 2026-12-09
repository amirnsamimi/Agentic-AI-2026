"""Command line. Provided: do not edit.

    python -m src evaluate                       replay all cases, write evidence/results.csv
    python -m src live --prompt schema_guided    preview a live check: what is recorded, what is left (sends nothing)
    python -m src live --prompt schema_guided --confirm
                                                 send only the cases not recorded yet; stop at the first error
    python -m src recommend                      recommendation from the frozen profiles
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .config import DATA, PROMPT_VERSIONS


def _rel(path) -> str:
    """A path as the learner typed it: relative to the current folder when possible."""
    try:
        return str(Path(path).resolve().relative_to(Path.cwd().resolve()))
    except ValueError:
        return str(path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m src")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("evaluate", help="replay every case and write evidence/results.csv")
    live = sub.add_parser("live", help="send the live messages that are not recorded yet")
    live.add_argument("--prompt", choices=[v for v in PROMPT_VERSIONS if v != "baseline"], required=True)
    live.add_argument("--confirm", action="store_true")
    sub.add_parser("recommend", help="pick a model from data/model_profiles.json")
    args = parser.parse_args(argv)

    if args.command == "evaluate":
        from .runner import live_side_rows, replay_rows, summary_markdown, write_results

        rows = replay_rows() + live_side_rows()
        path = write_results(rows)
        print(f"wrote {len(rows)} rows to {_rel(path)}")
        print(summary_markdown(rows))
    elif args.command == "live":
        from .runner import run_live

        try:
            summary = run_live(args.prompt, args.confirm)
        except (ImportError, RuntimeError) as exc:
            print(f"live run stopped before sending anything: {exc}", file=sys.stderr)
            return 2
        return 1 if summary["failed"] else 0
    elif args.command == "recommend":
        from .recommend import recommend_model

        profiles = json.loads((DATA / "model_profiles.json").read_text(encoding="utf-8"))
        print(json.dumps(recommend_model(profiles["profiles"], profiles["constraints"]), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
