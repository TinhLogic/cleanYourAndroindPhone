#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "[INFO] Checking Python 3..."
if ! command -v python3 >/dev/null 2>&1; then
  echo "[ERROR] python3 not found. Please install Python 3.10+."
  exit 1
fi
python3 --version

echo "[INFO] Checking ADB..."
ADB_BIN=""
if [[ -n "${ADB_PATH:-}" ]] && [[ -x "${ADB_PATH}" ]]; then
  ADB_BIN="${ADB_PATH}"
elif command -v adb >/dev/null 2>&1; then
  ADB_BIN="$(command -v adb)"
elif [[ -x "/opt/homebrew/bin/adb" ]]; then
  ADB_BIN="/opt/homebrew/bin/adb"
elif [[ -x "/usr/local/bin/adb" ]]; then
  ADB_BIN="/usr/local/bin/adb"
fi

if [[ -z "${ADB_BIN}" ]]; then
  echo "[WARN] adb not found."
  if command -v brew >/dev/null 2>&1; then
    echo "[INFO] Installing android-platform-tools via Homebrew..."
    brew install --cask android-platform-tools
    ADB_BIN="$(command -v adb || echo '/opt/homebrew/bin/adb')"
  else
    echo "[ERROR] Homebrew not found. Install Android SDK Platform-Tools manually or set ADB_PATH."
    exit 1
  fi
fi

echo "[OK] Using adb: ${ADB_BIN}"
"${ADB_BIN}" version | head -n 2

if [[ "${1:-}" == "--setup-venv" ]]; then
  echo "[INFO] Setting up .venv for automated tests..."
  python3 -m venv "${ROOT_DIR}/.venv"
  "${ROOT_DIR}/.venv/bin/pip" install -r "${ROOT_DIR}/requirements-dev.txt"
  echo "[OK] .venv ready."
fi
