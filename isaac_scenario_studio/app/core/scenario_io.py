"""YAML load/save helpers for scenario files."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from isaac_scenario_studio.app.core.scenario_schema import ScenarioConfig


class ScenarioIOError(ValueError):
    """Raised when a scenario YAML file cannot be parsed or written."""


def load_scenario(path: str | Path) -> ScenarioConfig:
    """Load a scenario YAML file into a ScenarioConfig."""
    scenario_path = Path(path).expanduser()
    try:
        with scenario_path.open("r", encoding="utf-8") as stream:
            data: Any = yaml.safe_load(stream) or {}
    except OSError as exc:
        raise ScenarioIOError(f"Could not read scenario file {scenario_path}: {exc}") from exc
    except yaml.YAMLError as exc:
        raise ScenarioIOError(f"Invalid YAML in {scenario_path}: {exc}") from exc

    if not isinstance(data, dict):
        raise ScenarioIOError(f"Scenario YAML must contain a mapping at the top level: {scenario_path}")

    return ScenarioConfig.from_dict(data)


def save_scenario(scenario: ScenarioConfig, path: str | Path) -> None:
    """Save a ScenarioConfig as readable YAML."""
    scenario_path = Path(path).expanduser()
    scenario_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with scenario_path.open("w", encoding="utf-8") as stream:
            yaml.safe_dump(
                scenario.to_dict(),
                stream,
                sort_keys=False,
                default_flow_style=False,
                allow_unicode=False,
            )
    except OSError as exc:
        raise ScenarioIOError(f"Could not write scenario file {scenario_path}: {exc}") from exc
