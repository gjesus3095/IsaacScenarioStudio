"""Main PySide6 window for Isaac Scenario Studio."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import QFileDialog, QMainWindow, QSplitter, QVBoxLayout, QWidget

from isaac_scenario_studio.app.core.launcher import Launcher, LauncherError
from isaac_scenario_studio.app.core.process_manager import ProcessManager
from isaac_scenario_studio.app.core.scenario_io import ScenarioIOError, load_scenario, save_scenario
from isaac_scenario_studio.app.core.validation import has_errors, validate_scenario
from isaac_scenario_studio.app.gui.launch_panel import LaunchPanel
from isaac_scenario_studio.app.gui.log_panel import LogPanel
from isaac_scenario_studio.app.gui.scenario_editor import ScenarioEditor


class MainWindow(QMainWindow):
    """Coordinate editor, launcher controls, and process logs."""

    def __init__(self, project_root: str | Path):
        super().__init__()
        self.project_root = Path(project_root).resolve()
        self.current_scenario_path: Path | None = None

        self.editor = ScenarioEditor()
        self.launch_panel = LaunchPanel()
        self.log_panel = LogPanel()
        self.process_manager = ProcessManager(self.project_root / "logs", self.log_panel.append_threadsafe)
        self.launcher = Launcher(self.project_root, self.process_manager, self.log_panel.append_threadsafe)

        self.setWindowTitle("Isaac Scenario Studio")
        self.resize(1200, 850)
        self._build_layout()
        self._connect_signals()

    def closeEvent(self, event) -> None:
        """Stop any child process before closing the GUI."""
        if self.process_manager.is_running():
            self.process_manager.stop()
        event.accept()

    def _build_layout(self) -> None:
        splitter = QSplitter()
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.addWidget(self.editor)
        left_layout.addWidget(self.launch_panel)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.addWidget(self.log_panel)

        splitter.addWidget(left)
        splitter.addWidget(right)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)
        self.setCentralWidget(splitter)

    def _connect_signals(self) -> None:
        self.launch_panel.save_button.clicked.connect(self.save_scenario)
        self.launch_panel.load_button.clicked.connect(self.load_scenario)
        self.launch_panel.validate_button.clicked.connect(self.validate_scenario)
        self.launch_panel.start_button.clicked.connect(self.start_scenario)
        self.launch_panel.stop_button.clicked.connect(self.stop_scenario)
        self.launch_panel.pause_button.clicked.connect(lambda: self.log_panel.append_message("Pause is a placeholder until runtime transport is implemented."))
        self.launch_panel.reset_button.clicked.connect(lambda: self.log_panel.append_message("Reset Scene is a placeholder until runtime transport is implemented."))

    def save_scenario(self) -> None:
        """Save the current editor state to YAML."""
        if self.current_scenario_path is None:
            selected, _ = QFileDialog.getSaveFileName(
                self,
                "Save Scenario",
                str(self.project_root / "examples" / "scenarios" / "new_scenario.yaml"),
                "YAML files (*.yaml *.yml);;All files (*)",
            )
            if not selected:
                return
            self.current_scenario_path = Path(selected)

        try:
            save_scenario(self.editor.get_scenario(), self.current_scenario_path)
        except ScenarioIOError as exc:
            self.log_panel.append_message(str(exc))
            return
        self.launch_panel.set_scenario_path(str(self.current_scenario_path))
        self.log_panel.append_message(f"Saved scenario: {self.current_scenario_path}")

    def load_scenario(self) -> None:
        """Load a YAML scenario into the editor."""
        selected, _ = QFileDialog.getOpenFileName(
            self,
            "Load Scenario",
            str(self.project_root / "examples" / "scenarios"),
            "YAML files (*.yaml *.yml);;All files (*)",
        )
        if not selected:
            return
        try:
            scenario = load_scenario(selected)
        except ScenarioIOError as exc:
            self.log_panel.append_message(str(exc))
            return
        self.current_scenario_path = Path(selected)
        self.editor.set_scenario(scenario)
        self.launch_panel.set_scenario_path(str(self.current_scenario_path))
        self.log_panel.append_message(f"Loaded scenario: {self.current_scenario_path}")

    def validate_scenario(self) -> bool:
        """Validate the current editor state and log all messages."""
        scenario = self.editor.get_scenario()
        messages = validate_scenario(scenario)
        if not messages:
            self.log_panel.append_message("Scenario validation passed.")
            return True
        for message in messages:
            self.log_panel.append_message(message.format())
        return not has_errors(messages)

    def start_scenario(self) -> None:
        """Save, validate, and launch the active scenario."""
        if self.current_scenario_path is None:
            self.save_scenario()
        if self.current_scenario_path is None:
            return
        self.save_scenario()
        if not self.validate_scenario():
            self.log_panel.append_message("Launch cancelled due to validation errors.")
            return
        try:
            self.launcher.start(self.current_scenario_path, self.launch_panel.isaac_sim_path())
        except (LauncherError, ScenarioIOError, RuntimeError) as exc:
            self.log_panel.append_message(str(exc))

    def stop_scenario(self) -> None:
        """Stop the active Isaac process."""
        self.launcher.stop()
