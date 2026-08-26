"""Command line entry point for diskrep."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from diskrep.report import collect, render_json, render_table

EXIT_OK = 0
EXIT_USAGE = 2


def build_parser() -> argparse.ArgumentParser:
    """Return the argument parser used by :func:`main`."""
    parser = argparse.ArgumentParser(
        prog="diskrep",
        description="Summarize disk usage for the direct children of a directory.",
    )
    parser.add_argument("root", nargs="?", default=".", help="directory to scan (default: .)")
    parser.add_argument("--top", type=int, default=15, help="keep the N largest entries (default: 15)")
    parser.add_argument(
        "--min-mb",
        type=float,
        default=100.0,
        help="ignore entries below this size in MiB (default: 100)",
    )
    parser.add_argument("--json", action="store_true", help="emit JSON instead of a table")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the reporter and return a process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.top <= 0:
        parser.error("--top must be greater than zero")
    if args.min_mb < 0:
        parser.error("--min-mb cannot be negative")
    root = Path(args.root)
    if not root.is_dir():
        print(f"diskrep: not a directory: {root}", file=sys.stderr)
        return EXIT_USAGE
    try:
        rows = collect(root, min_mb=args.min_mb, top=args.top)
    except OSError as exc:
        print(f"diskrep: {exc}", file=sys.stderr)
        return EXIT_USAGE
    if args.json:
        print(render_json(rows, root))
    else:
        print(render_table(rows, args.min_mb))
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
