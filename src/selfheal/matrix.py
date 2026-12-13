"""Expand experiments/config.yaml into concrete run specs."""

from __future__ import annotations

from dataclasses import asdict, dataclass

from .config import resolve_policy


@dataclass(frozen=True)
class RunSpec:
    experiment: str
    config: str
    scenario: str
    task_index: int
    seed: int
    trigger_mode: str
    persistent: bool
    transport: str

    @property
    def invoice_id(self) -> str:
        return f"INV-{self.task_index + 1:04d}"

    @property
    def run_id(self) -> str:
        return (f"{self.experiment}.{self.config}.{self.trigger_mode}.{self.scenario}"
                f".t{self.task_index:02d}.s{self.seed}")

    def to_dict(self) -> dict:
        return {**asdict(self), "invoice_id": self.invoice_id, "run_id": self.run_id}


def build_runs(cfg: dict, experiment: str) -> list[RunSpec]:
    # follow-ups marked `in_all: false` run only by name, into their own results folder
    names = ([n for n, e in cfg["experiments"].items() if e.get("in_all", True)]
             if experiment == "all" else [experiment])
    specs: list[RunSpec] = []
    for name in names:
        e = cfg["experiments"][name]
        for config in e["configs"]:
            pol = resolve_policy(cfg, config)
            for mode in e.get("trigger_modes", [pol["pullback"]]):
                for t in range(e["tasks"]):
                    scen = ([e["scenarios"][t % len(e["scenarios"])]] if e.get("scenario_assignment") == "rotate"
                            else e["scenarios"])
                    for s in scen:
                        for seed in e["seeds"]:
                            specs.append(RunSpec(name, config, s, t, seed, mode, bool(e.get("persistent")),
                                                 pol["transport"]))
    return specs
