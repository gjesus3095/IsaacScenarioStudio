#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

has_xcb_cursor() {
  if command -v dpkg-query >/dev/null 2>&1 && dpkg-query -W -f='${Status}' libxcb-cursor0 2>/dev/null | grep -q 'install ok installed'; then
    return 0
  fi
  ldconfig -p 2>/dev/null | grep -Eq 'libxcb-cursor\.so(\.0)?'
}

if [[ -n "${DISPLAY:-}" && -z "${WAYLAND_DISPLAY:-}" ]] && ! has_xcb_cursor; then
  echo "Qt/PySide6 needs libxcb-cursor0 on Ubuntu/X11."
  if command -v apt >/dev/null 2>&1; then
    echo "Installing missing system dependency with apt..."
    sudo apt update
    sudo apt install -y libxcb-cursor0
  else
    echo
    echo "Install it once with:"
    echo "  sudo apt update && sudo apt install libxcb-cursor0"
    echo
    echo "If you are on Wayland, try:"
    echo "  QT_QPA_PLATFORM=wayland ./scripts/run_gui.sh"
    exit 1
  fi
fi

if [[ -n "${WAYLAND_DISPLAY:-}" && -z "${QT_QPA_PLATFORM:-}" ]]; then
  export QT_QPA_PLATFORM=wayland
fi

uv run python scripts/run_gui.py
