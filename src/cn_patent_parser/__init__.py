"""CN patent feed ingestion/parser (fixed-scope milestone).

Public API:
    from cn_patent_parser import build_patents, run
"""
from __future__ import annotations

from .merge import build_patents
from .pipeline import RunResult, run

__all__ = ["build_patents", "run", "RunResult", "__version__"]
__version__ = "0.1.0"
