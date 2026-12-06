"""Seeded fault injector. Plans are consumed by tool handlers (tools_impl.ToolService), so faults
reach the agent as real tool errors.

A plan is a list of specs: {"tool", "fault", "calls", "perturb_seed"}.
`calls` lists which invocation numbers of that tool are faulty (1-based); None = every call (persistent).
Seeds vary the fault *position* (which workflow step is hit) and the perturbation.
"""

from __future__ import annotations

import random

SCENARIOS = ("fault_free", "timeout", "malformed_json", "inconsistent")

# Which workflow step each fault type can hit.
FAULT_TOOLS = {
    "timeout": ["read_invoice", "validate_invoice", "write_record"],  # write = timeout AFTER commit
    "malformed_json": ["read_invoice", "validate_invoice"],
    "inconsistent": ["read_invoice"],
}

# Label used for the detector confusion matrix.
INJECTED_LABEL = {"fault_free": "NONE", "timeout": "TIMEOUT", "malformed_json": "PARSE", "inconsistent": "ARITH"}


def make_fault_plan(scenario: str, task_index: int, seed: int, persistent: bool = False) -> list[dict]:
    if scenario == "fault_free":
        return []
    if scenario not in FAULT_TOOLS:
        raise ValueError(f"unknown scenario {scenario!r}")
    rng = random.Random(f"{scenario}|{task_index}|{seed}")
    return [{
        "tool": rng.choice(FAULT_TOOLS[scenario]),
        "fault": scenario,
        "calls": None if persistent else [1],
        "perturb_seed": rng.randint(0, 10**6),
    }]
