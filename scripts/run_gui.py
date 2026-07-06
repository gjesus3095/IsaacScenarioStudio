"""Run the Isaac Scenario Studio GUI."""

import ctypes
import ctypes.util
import os
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def _configure_qt_platform() -> None:
    """Choose a Qt platform early and explain common Linux dependency issues."""
    if os.environ.get("QT_QPA_PLATFORM"):
        return

    if os.environ.get("WAYLAND_DISPLAY"):
        os.environ["QT_QPA_PLATFORM"] = "wayland"
        return

    if os.environ.get("DISPLAY") and not _has_xcb_cursor():
        print(
            "Isaac Scenario Studio needs the Qt xcb cursor library to start on X11.\n"
            "Install it with:\n"
            "  sudo apt update && sudo apt install libxcb-cursor0\n"
            "Then run:\n"
            "  uv run python scripts/run_gui.py\n\n"
            "If you are on Wayland, you can also try:\n"
            "  QT_QPA_PLATFORM=wayland uv run python scripts/run_gui.py",
            file=sys.stderr,
        )
        raise SystemExit(1)


def _has_xcb_cursor() -> bool:
    """Return True if the Qt xcb cursor runtime library is loadable."""
    if ctypes.util.find_library("xcb-cursor"):
        return True
    try:
        ctypes.CDLL("libxcb-cursor.so.0")
        return True
    except OSError:
        return False


_configure_qt_platform()

from isaac_scenario_studio.app.main import main


if __name__ == "__main__":
    raise SystemExit(main())
