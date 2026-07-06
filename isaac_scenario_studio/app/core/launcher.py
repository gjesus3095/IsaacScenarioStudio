"""Build and launch Isaac Sim scenario runner commands."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Callable

from isaac_scenario_studio.app.core.process_manager import ProcessManager
from isaac_scenario_studio.app.core.scenario_io import load_scenario
from isaac_scenario_studio.app.core.validation import has_errors, validate_scenario


class LauncherError(RuntimeError):
    """Raised when Isaac cannot be launched."""


class Launcher:
    """Validate scenarios and launch Isaac Sim with the scenario runner."""

    def __init__(
        self,
        project_root: str | Path,
        process_manager: ProcessManager,
        on_log: Callable[[str], None] | None = None,
    ):
        self.project_root = Path(project_root).resolve()
        self.process_manager = process_manager
        self.on_log = on_log

    def build_command(self, scenario_path: str | Path, isaac_sim_path: str = "") -> list[str]:
        """Build the python.sh command for a scenario YAML path."""
        isaac_root = self._resolve_isaac_root(isaac_sim_path)
        python_sh = isaac_root / "python.sh"
        if not python_sh.exists():
            raise LauncherError(f"Isaac python.sh not found: {python_sh}")

        runner = self.project_root / "scripts" / "run_isaac_scenario.py"
        if not runner.exists():
            raise LauncherError(f"Scenario runner not found: {runner}")

        return [str(python_sh), str(runner), "--scenario", str(Path(scenario_path).resolve())]

    def start(self, scenario_path: str | Path, isaac_sim_path: str = "") -> None:
        """Validate and launch a scenario process."""
        scenario = load_scenario(scenario_path)
        messages = validate_scenario(scenario)
        for message in messages:
            self._emit(message.format())
        if has_errors(messages):
            raise LauncherError("Scenario validation failed; launch cancelled.")

        command = self.build_command(scenario_path, isaac_sim_path)
        self.process_manager.start(command, log_name=scenario.scenario_name)

    def stop(self) -> None:
        """Stop the running scenario process."""
        self.process_manager.stop()

    def _resolve_isaac_root(self, isaac_sim_path: str) -> Path:
        """Resolve Isaac Sim root from GUI input or ISAAC_SIM_PATH."""
        configured = isaac_sim_path.strip() or os.environ.get("ISAAC_SIM_PATH", "")
        if not configured:
            raise LauncherError("Isaac Sim path is not set. Provide it in the GUI or set ISAAC_SIM_PATH.")
        root = Path(configured).expanduser()
        if not root.exists():
            raise LauncherError(f"Isaac Sim path does not exist: {root}")
        return root

    def _emit(self, message: str) -> None:
        """Forward launcher logs to the UI callback."""
        if self.on_log is not None:
            self.on_log(message)
