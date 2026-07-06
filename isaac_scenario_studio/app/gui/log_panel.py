"""Read-only GUI log panel."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QPlainTextEdit, QVBoxLayout, QWidget


class LogPanel(QWidget):
    """Display launcher, validation, and process logs."""

    append_requested = Signal(str)

    def __init__(self):
        super().__init__()
        self._text = QPlainTextEdit()
        self._text.setReadOnly(True)
        self._text.setLineWrapMode(QPlainTextEdit.NoWrap)
        self._text.setMinimumHeight(180)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._text)

        self.append_requested.connect(self.append_message, Qt.QueuedConnection)

    def append_threadsafe(self, message: str) -> None:
        """Append a log message from any thread."""
        self.append_requested.emit(message)

    def append_message(self, message: str) -> None:
        """Append a timestamped log message."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self._text.appendPlainText(f"[{timestamp}] {message}")

    def clear(self) -> None:
        """Clear all displayed logs."""
        self._text.clear()
