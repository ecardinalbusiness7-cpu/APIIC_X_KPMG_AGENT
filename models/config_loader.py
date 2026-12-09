"""Configuration loader for parameters.yaml, weights.yaml, and agents_registry.yaml."""

import os
from pathlib import Path
from typing import Any
import yaml

ROOT_DIR = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT_DIR / "config"
DATA_DIR = ROOT_DIR / "data"

# Vercel serverless filesystem is read-only outside /tmp
if os.environ.get("VERCEL") or not os.access(ROOT_DIR, os.W_OK):
    OUTPUTS_DIR = Path("/tmp/apiic_outputs")
else:
    OUTPUTS_DIR = ROOT_DIR / "outputs"


def load_parameters(config_path: Path | None = None) -> dict[str, Any]:
    path = config_path or (CONFIG_DIR / "parameters.yaml")
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_weights(config_path: Path | None = None) -> dict[str, Any]:
    path = config_path or (CONFIG_DIR / "weights.yaml")
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_agents_registry(config_path: Path | None = None) -> dict[str, Any]:
    path = config_path or (CONFIG_DIR / "agents_registry.yaml")
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_financial_defaults(config_path: Path | None = None) -> dict[str, Any]:
    path = config_path or (CONFIG_DIR / "financial_defaults.yaml")
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)
