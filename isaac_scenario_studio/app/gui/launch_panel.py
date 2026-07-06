"""Launch and runtime control buttons."""

from __future__ import annotations

import os

from PySide6.QtWidgets import (
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class LaunchPanel(QWidget):
    """Controls for scenario file actions and Isaac process lifecycle."""

    def __init__(self):
        super().__init__()

        self.isaac_path_edit = QLineEdit(os.environ.get("ISAAC_SIM_PATH", ""))
        self.scenario_path_label = QLabel("No scenario file selected")
        self.scenario_path_label.setWordWrap(True)

        self.start_button = QPushButton("Start")
        self.stop_button = QPushButton("Stop")
        self.pause_button = QPushButton("Pause")
        self.reset_button = QPushButton("Reset Scene")
        self.save_button = QPushButton("Save Scenario")
        self.load_button = QPushButton("Load Scenario")
        self.validate_button = QPushButton("Validate Scenario")

        form = QFormLayout()
        form.addRow("Isaac Sim path", self.isaac_path_edit)
        form.addRow("Scenario YAML", self.scenario_path_label)

        row_one = QHBoxLayout()
        row_one.addWidget(self.start_button)
        row_one.addWidget(self.stop_button)
        row_one.addWidget(self.pause_button)
        row_one.addWidget(self.reset_button)

        row_two = QHBoxLayout()
        row_two.addWidget(self.save_button)
        row_two.addWidget(self.load_button)
        row_two.addWidget(self.validate_button)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addLayout(row_one)
        layout.addLayout(row_two)

    def isaac_sim_path(self) -> str:
        """Return the configured Isaac Sim root path."""
        return self.isaac_path_edit.text().strip()

    def set_scenario_path(self, path: str) -> None:
        """Display the active scenario file path."""
        self.scenario_path_label.setText(path or "No scenario file selected")
