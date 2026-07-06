"""Subprocess lifecycle and log streaming for Isaac launches."""

from __future__ import annotations

import subprocess
import threading
from datetime import datetime
from pathlib import Path
from typing import Callable


LogCallback = Callable[[str], None]


class ProcessManager:
    """Start, stream, stop, and log one child process."""

    def __init__(self, log_dir: str | Path = "logs", on_log: LogCallback | None = None):
        self.log_dir = Path(log_dir)
        self.on_log = on_log
        self._process: subprocess.Popen[str] | None = None
        self._log_file = None
        self._threads: list[threading.Thread] = []

    def start(self, command: list[str], log_name: str = "scenario") -> None:
        """Start a child process and begin streaming stdout/stderr."""
        if self.is_running():
            raise RuntimeError("A scenario process is already running.")

        self.log_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in log_name) or "scenario"
        log_path = self.log_dir / f"{timestamp}_{safe_name}.log"
        self._log_file = log_path.open("a", encoding="utf-8")

        self._emit(f"Launcher command: {' '.join(command)}")
        self._emit(f"Writing process log: {log_path}")
        self._process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )
        self._threads = [
            self._start_stream_thread(self._process.stdout, "stdout"),
            self._start_stream_thread(self._process.stderr, "stderr"),
        ]

    def stop(self, timeout_seconds: float = 5.0) -> None:
        """Terminate the child process, force-killing it if needed."""
        if self._process is None:
            self._emit("No scenario process is running.")
            self._close_log_file()
            return

        if self._process.poll() is None:
            self._emit("Stopping Isaac process...")
            self._process.terminate()
            try:
                self._process.wait(timeout=timeout_seconds)
                self._emit(f"Isaac process exited with code {self._process.returncode}.")
            except subprocess.TimeoutExpired:
                self._emit("Isaac process did not stop cleanly; killing it.")
                self._process.kill()
                self._process.wait()
                self._emit(f"Isaac process killed with code {self._process.returncode}.")
        else:
            self._emit(f"Isaac process already exited with code {self._process.returncode}.")

        self._process = None
        self._close_log_file()

    def is_running(self) -> bool:
        """Return True if a child process exists and has not exited."""
        return self._process is not None and self._process.poll() is None

    def _start_stream_thread(self, stream, label: str) -> threading.Thread:
        """Start a daemon thread that forwards one process stream."""
        thread = threading.Thread(target=self._stream_lines, args=(stream, label), daemon=True)
        thread.start()
        return thread

    def _stream_lines(self, stream, label: str) -> None:
        """Forward process output lines to callbacks and the log file."""
        if stream is None:
            return
        for line in iter(stream.readline, ""):
            line = line.rstrip("\n")
            if line:
                self._emit(f"[{label}] {line}")
        stream.close()

    def _emit(self, message: str) -> None:
        """Write a log message to callback and disk."""
        if self.on_log is not None:
            self.on_log(message)
        if self._log_file is not None:
            self._log_file.write(message + "\n")
            self._log_file.flush()

    def _close_log_file(self) -> None:
        """Close the process log file if one is open."""
        if self._log_file is not None:
            self._log_file.close()
            self._log_file = None
