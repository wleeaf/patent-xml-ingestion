"""End-to-end orchestration: feed directory in, structured tables out."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Sequence

from .datasets import PARSED_KINDS
from .merge import build_patents
from .model import Patent
from .writers import write_csv, write_jsonl, write_manifest_csv


@dataclass
class RunResult:
    patents: Dict[str, Patent]
    counts: Dict[str, int] = field(default_factory=dict)
    outputs: List[str] = field(default_factory=list)


def run(
    input_dir: Path,
    out_dir: Path,
    formats: Sequence[str] = ("csv", "jsonl"),
    kinds: Sequence[str] = PARSED_KINDS,
    write_manifest: bool = True,
) -> RunResult:
    input_dir = Path(input_dir)
    out_dir = Path(out_dir)

    patents = build_patents(input_dir, kinds=kinds)
    result = RunResult(patents=patents)

    if "csv" in formats:
        counts = write_csv(patents, out_dir)
        result.counts.update(counts)
        result.outputs.extend(str(out_dir / f"{t}.csv") for t in counts)

    if "jsonl" in formats:
        n = write_jsonl(patents, out_dir)
        result.counts["patents_jsonl"] = n
        result.outputs.append(str(out_dir / "patents.jsonl"))

    if write_manifest:
        n = write_manifest_csv(input_dir, out_dir)
        result.counts["manifest"] = n
        result.outputs.append(str(out_dir / "manifest.csv"))

    return result
