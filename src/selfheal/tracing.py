"""JSONL tracing: one file per run (events, tool calls, LLM turns, supervisor decisions)."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Callable


class Tracer:
    def __init__(self, path: str | Path | None, meta: dict, echo: Callable[[str, dict], None] | None = None):
        self.path = Path(path) if path else None
        self.echo = echo
        self._f = None
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            if self.path.exists():  # a re-run of this run_id: keep the earlier attempt's trace
                n = 1
                while (old := self.path.with_name(f"{self.path.stem}.attempt{n}.jsonl")).exists():
                    n += 1
                self.path.rename(old)
            self._f = open(self.path, "w")
        self.log("run_start", **meta)

    def log(self, kind: str, **data) -> None:
        rec = {"t": time.time(), "kind": kind, **data}
        if self._f:
            self._f.write(json.dumps(rec, default=str) + "\n")
            self._f.flush()
        if self.echo:
            self.echo(kind, data)

    def close(self) -> None:
        if self._f:
            self._f.close()
            self._f = None
