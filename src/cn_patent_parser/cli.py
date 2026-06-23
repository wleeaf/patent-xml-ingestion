"""Command-line entry point.

    python -m cn_patent_parser parse --input data --out output
    python -m cn_patent_parser inspect --input data
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .datasets import classify_zip
from .ingest import find_create_zips
from .pipeline import run


def _cmd_parse(args: argparse.Namespace) -> int:
    result = run(
        input_dir=Path(args.input),
        out_dir=Path(args.out),
        formats=[f.strip() for f in args.format.split(",") if f.strip()],
    )
    print(f"Parsed {len(result.patents)} patent documents from {args.input}")
    print("Row counts:")
    for table, n in result.counts.items():
        print(f"  {table:<22} {n}")
    print("Wrote:")
    for path in result.outputs:
        print(f"  {path}")
    if not result.patents:
        print("WARNING: no patents parsed - check that --input points at the extracted feed.", file=sys.stderr)
        return 1
    return 0


def _cmd_inspect(args: argparse.Namespace) -> int:
    root = Path(args.input)
    zips = find_create_zips(root)
    if not zips:
        print(f"No CREATE_*.ZIP found under {root}", file=sys.stderr)
        return 1
    from collections import Counter

    by_kind: Counter = Counter()
    for z in zips:
        info = classify_zip(z)
        by_kind[(info.kind, info.lang, info.stage)] += 1
    print(f"Found {len(zips)} delivery archives under {root}:")
    for (kind, lang, stage), n in sorted(by_kind.items()):
        print(f"  {kind:<14} lang={lang} stage={stage or '-':<12} archives={n}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="cn_patent_parser", description="CN patent feed ingestion/parser")
    sub = p.add_subparsers(dest="command", required=True)

    pp = sub.add_parser("parse", help="parse the feed and write structured tables")
    pp.add_argument("--input", "-i", default="data", help="extracted feed root (default: data)")
    pp.add_argument("--out", "-o", default="output", help="output directory (default: output)")
    pp.add_argument("--format", "-f", default="csv,jsonl", help="comma list: csv,jsonl")
    pp.set_defaults(func=_cmd_parse)

    pi = sub.add_parser("inspect", help="summarise the datasets found under --input")
    pi.add_argument("--input", "-i", default="data", help="extracted feed root (default: data)")
    pi.set_defaults(func=_cmd_inspect)

    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
