"""GUI application entrypoint."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from isaac_scenario_studio.app.gui.main_window import MainWindow


def main() -> int:
    """Run the Isaac Scenario Studio GUI."""
    app = QApplication(sys.argv)
    project_root = Path(__file__).resolve().parents[2]
    window = MainWindow(project_root)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
