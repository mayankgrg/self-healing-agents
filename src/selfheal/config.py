"""Config loading, policy resolution, and provenance (Git commit + config hash)."""

from __future__ import annotations

import copy
import hashlib
import json
import os
import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = ROOT / "experiments" / "config.yaml"


def _merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in over.items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) and k != "experiments" else v
    return out


def load_config(path: str | Path | None = None) -> dict:
    """Load the YAML config and apply .env overrides (model, spend cap)."""
    try:
        from dotenv import load_dotenv

        load_dotenv(ROOT / ".env")
    except ImportError:
        pass
    path = Path(path or DEFAULT_CONFIG)
    with open(path) as f:
        cfg = yaml.safe_load(f)
    if "base" in cfg:  # a variant config: deep-merge it over its base file (sections it names replace keys)
        with open(path.parent / cfg.pop("base")) as f:
            cfg = _merge(yaml.safe_load(f), cfg)
    if os.getenv("SELFHEAL_MODEL"):
        cfg["llm"]["model"] = os.environ["SELFHEAL_MODEL"]
    if os.getenv("SELFHEAL_MAX_USD"):
        cfg["llm"]["max_usd"] = float(os.environ["SELFHEAL_MAX_USD"])
    return cfg


def resolve_policy(cfg: dict, name: str) -> dict:
    """Return a fully-resolved policy dict, following `inherit:` chains."""
    raw = copy.deepcopy(cfg["policies"][name])
    parent = raw.pop("inherit", None)
    base = resolve_policy(cfg, parent) if parent else {}
    base.update(raw)
    base["name"] = name
    return base


def config_hash(cfg: dict) -> str:
    return hashlib.sha256(json.dumps(cfg, sort_keys=True, default=str).encode()).hexdigest()[:12]


def git_commit() -> str:
    try:
        sha = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True
        ).stdout.strip()
        # Any change outside results/ (tracked or untracked) marks the code dirty; experiment output does not.
        dirty = subprocess.run(["git", "status", "--porcelain", "--", ".", ":(exclude)results"], cwd=ROOT,
                               capture_output=True, text=True).stdout
        return sha + ("-dirty" if dirty.strip() else "")
    except Exception:
        return "nogit"
