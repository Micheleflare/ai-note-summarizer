"""Command-line entry point: summarize one or more note files (or stdin)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__, summarize


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="notesum",
        description="Summarize sales call notes and suggest follow-up actions.",
    )
    p.add_argument("files", nargs="*", help="note files to summarize (default: read stdin)")
    p.add_argument("--engine", choices=["auto", "claude", "rules"], default="auto")
    p.add_argument("--model", help="Claude model to use (default: $NOTESUM_MODEL)")
    p.add_argument("--format", choices=["markdown", "json"], default="markdown")
    p.add_argument("-o", "--out", help="write output to a folder (one file per note)")
    p.add_argument("--version", action="version", version=f"notesum {__version__}")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    sources: list[tuple[str, str]] = []
    if args.files:
        for f in args.files:
            path = Path(f)
            if not path.is_file():
                print(f"notesum: no such file: {f}", file=sys.stderr)
                return 2
            sources.append((path.stem, path.read_text(encoding="utf-8")))
    else:
        if sys.stdin.isatty():
            print("notesum: give a file or pipe notes in on stdin", file=sys.stderr)
            return 2
        sources.append(("stdin", sys.stdin.read()))

    out_dir = Path(args.out) if args.out else None
    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)

    for name, text in sources:
        try:
            result = summarize(text, engine=args.engine, model=args.model)
        except ValueError as exc:
            print(f"notesum: {name}: {exc}", file=sys.stderr)
            return 1
        rendered = (
            json.dumps(result.to_dict(), indent=2)
            if args.format == "json"
            else result.to_markdown()
        )
        if out_dir:
            ext = "json" if args.format == "json" else "md"
            (out_dir / f"{name}.summary.{ext}").write_text(rendered, encoding="utf-8")
        else:
            if len(sources) > 1:
                print(f"# {name}\n")
            print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
