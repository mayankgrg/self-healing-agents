"""Typed events, the in-process event bus, and the detectors that publish to it.

Codes are checked in a fixed precedence so types are not confused:
TIMEOUT > PARSE > SCHEMA > ARITH > CONSIST > BUDGET > NO_PROGRESS
"""

from __future__ import annotations

import hashlib
import json
import time
from collections import deque
from dataclasses import asdict, dataclass, field
from typing import Callable

PRECEDENCE = ["TIMEOUT", "PARSE", "SCHEMA", "ARITH", "CONSIST", "BUDGET", "NO_PROGRESS"]
_RANK = {c: i for i, c in enumerate(PRECEDENCE)}


@dataclass
class Event:
    code: str
    source: str            # tool name or "monitor"
    detail: str = ""
    step: int = 0          # agent-visible tool call index within the run
    ts: float = field(default_factory=time.time)


class EventBus:
    def __init__(self):
        self.history: list[Event] = []
        self._subs: list[Callable[[Event], None]] = []

    def subscribe(self, fn: Callable[[Event], None]) -> None:
        self._subs.append(fn)

    def publish(self, evt: Event) -> None:
        self.history.append(evt)
        for fn in self._subs:
            fn(evt)

    @staticmethod
    def top(events: list[Event]) -> str | None:
        ranked = [e.code for e in events if e.code in _RANK]
        return min(ranked, key=_RANK.__getitem__) if ranked else None

    def codes(self) -> list[str]:
        return [e.code for e in self.history]

    def dump(self) -> list[dict]:
        return [asdict(e) for e in self.history]


class Detectors:
    """Map tool outcomes / run state to typed events. Deterministic; the LLM never classifies failures."""

    TYPED = {"PARSE", "SCHEMA", "ARITH", "CONSIST"}

    def __init__(self, no_progress_window: int = 3):
        self.window: deque = deque(maxlen=no_progress_window)

    def inspect(self, out, step: int) -> list[Event]:
        if out.ok:
            self.window.clear()
            return []
        evs = []
        if out.timed_out or out.error_code == "TIMEOUT":
            evs.append(Event("TIMEOUT", out.name, out.error_message, step))
        elif out.error_code in self.TYPED:
            evs.append(Event(out.error_code, out.name, out.error_message, step))
        # NO_PROGRESS: same failing call signature (tool, code, args hash) repeated `window` times in a row
        sig = (out.name, out.error_code, hashlib.sha1(json.dumps(out.args, sort_keys=True, default=str).encode()).hexdigest())
        self.window.append(sig)
        if len(self.window) == self.window.maxlen and len(set(self.window)) == 1:
            evs.append(Event("NO_PROGRESS", "monitor", f"{out.name} failed with {out.error_code} "
                                                       f"{self.window.maxlen}x in a row", step))
        return evs

    def reset(self) -> None:
        self.window.clear()
