# Contributing Guide

> **Read in:** [Tiếng Việt](./CONTRIBUTING.md) | **English** *(automatically translated by AI from [CONTRIBUTING.md](./CONTRIBUTING.md))*

Thank you for your interest in contributing to **cleanYourAndroidPhone**! This project aims to provide a **safe, transparent, and easily reversible** Android debloating tool over ADB, combining an **AI Chat-First** workflow (`.agents/skills/clean-android-device/SKILL.md` and `GEMINI.md`, compatible with any AI client) with a **Python stdlib CLI** (`src/cli.py`).

---

## Table of Contents

- [1. Immutable Safety Principles](#1-immutable-safety-principles)
- [2. Development Environment Setup](#2-development-environment-setup)
- [3. Common Ways to Contribute](#3-common-ways-to-contribute)
  - [A. Adding or Updating Package Rules (`rules/packages_rules.json`)](#a-adding-or-updating-package-rules-rulespackages_rulesjson)
  - [B. Improving the Python Source Code (`src/`)](#b-improving-the-python-source-code-src)
  - [C. Reporting Bugs or Requesting New Device Support](#c-reporting-bugs-or-requesting-new-device-support)
- [4. Pull Request Workflow](#4-pull-request-workflow)

---

## 1. Immutable Safety Principles

All code and ruleset contributions must respect the core boundaries defined in [GEMINI.md](./GEMINI.md):

1. **Never modify physical system partitions:** Never add logic that mounts `/system`, `/product`, or `/oem` as read-write or runs `rm -rf` on system APKs.
2. **Never generate Magisk modules or `.replace` files:** On rooted devices, the tool only uses `root_direct` (`am force-stop`, `pm clear`, `pm disable`, falling back to `pm uninstall --user 0` for `/oem` packages).
3. **Protect core packages (`protected_core`) & Quickstep:** Never list critical packages (framework, SystemUI, Settings, Phone/Telecom, vendor camera/color/DRM, Qualcomm services) as removal/disable candidates. On Android 9+ (`sdk_int >= 28`), system launchers must remain locked in `non_root_user0` mode to avoid breaking Recents UI.
4. **Dry-run by default:** Any state-changing command (`action`, `rollback`) must default to `--dry-run` and only execute when `--apply` is explicitly passed.
5. **No emojis or decorative Unicode icons in code or JSON data:** Keep `src/` and `rules/packages_rules.json` clean and easy to parse.

---

## 2. Development Environment Setup

Minimum requirements: **Python 3.10+** and `adb` (Android SDK Platform-Tools).

```bash
# Check Python and adb (supports installing via Homebrew if missing) and set up .venv with pytest
./scripts/check_env.sh --setup-venv

# Run the full automated test suite (no physical phone required)
.venv/bin/pytest -v
```

> **Dependency note:** Runtime modules under `src/` **use only the Python standard library** (do not add third-party runtime dependencies). `requirements-dev.txt` currently only requires `pytest>=8.0.0` for testing.

---

## 3. Common Ways to Contribute

### A. Adding or Updating Package Rules (`rules/packages_rules.json`)

This is the highest-impact contribution to help the tool support more Android models and carrier ROMs.

[rules/packages_rules.json](./rules/packages_rules.json) has 5 sections:
- `protected_exact`: Package names that are strictly locked and never touched.
- `protected_prefixes`: Package prefixes that are strictly locked (e.g., `com.qualcomm.`, `org.codeaurora.`).
- `launcher_packages`: Stock launcher packages tied to Quickstep/Recents UI for each OEM or carrier.
- `known_packages`: Packages with verified descriptions, containing:
  - `category`: Classification group (e.g., `ui_clutter`, `google_optional`, `carrier_oem`, or OEM-specific groups such as `sony_bloat`).
  - `description`: Short, clear description (no emojis).
  - `recommended_action`: Suggested action (`disable`, `uninstall_user0`, or `none`).
- `prefix_rules`: Prefix-based fallback rules when no exact match exists in `known_packages`.

**Guidelines when editing `rules/packages_rules.json`:**
- Only add descriptions after verifying a package's real function (on a real device or via official/trusted documentation); never guess.
- If a package relates to hardware, camera, DRM, or essential carrier/telephony services, place it under `protected_exact` or `protected_prefixes` rather than `known_packages`.
- When adding rules for a new OEM (Samsung, Xiaomi, OPPO, Pixel, Sony, etc.), also add its default launcher package to `launcher_packages` if it hosts Recents UI on Android 9+.

### B. Improving the Python Source Code (`src/`)

- Use full type hints (`from __future__ import annotations`) and write clear docstrings.
- Preserve the current layered architecture:
  - `src/models.py`: Dataclass schemas and `.to_dict()`.
  - `src/device_advisor.py`: Pure logic evaluating execution mode and `advisories` (no direct subprocess calls).
  - `src/adb_service.py`: `adb` communication, guardrails, snapshots, and audit logging.
  - `src/cli.py`: `argparse` parser and clean JSON stdout/stderr output.
- Behavioral changes or bug fixes must include mocked `subprocess.run` unit tests in `tests/` (`test_adb_service.py`, `test_device_advisor.py`, `test_cli.py`).

### C. Reporting Bugs or Requesting New Device Support

When opening an Issue for a bug report or new device support, please include:
1. Device model, Android version, ROM (Stock / Custom), and Root status (`su` / Magisk / Non-root).
2. Output of `python3 -m src.cli probe` (masking `serial` if desired).
3. The `other_system` package list from `python3 -m src.cli scan --category other_system` (when proposing new rules).
4. Relevant error logs or entries (without personal sensitive information).

---

## 4. Pull Request Workflow

1. Fork the repository or create a clearly named branch from `main` (e.g., `rules/add-samsung-oneui`, `fix/adb-oem-fallback`).
2. Make your changes and ensure generated files under `data/` or `logs/` are never committed (already configured in `.gitignore`).
3. Run the full test suite and ensure 100% pass:
   ```bash
   .venv/bin/pytest -v
   ```
4. Open a Pull Request with a concise summary: what changed, why, and how it was verified (mocked unit tests / real device).
