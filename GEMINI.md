# Project Context: cleanYourAndroidPhone

## Architecture & Workflow (Antigravity Chat-First)
- **Control Plane:** Antigravity Chat + `.agents/skills/clean-android-device/SKILL.md`.
- **Execution Engine:** Zero-dependency Python 3.10+ CLI (`python3 -m src.cli ...`) outputting structured JSON.
- **Target Scope:** Built primarily for **Sony Xperia XZ2 (Stock ROM, Android 9/10, rooted via `su` without Magisk)**, and generalized via `probe` + `device_advisor` to safely adapt to **any Android phone** (rooted or non-root) connected over USB Debugging.

## Core Engineering & Safety Rules
1. **Never mount `/system`, `/product`, or `/oem` as read-write or run `rm -rf` on system APKs.** Preserves `dm-verity` / AVB and keeps instant rollback intact.
2. **Do NOT generate Magisk modules or `.replace` whiteout files.** Even if `/data/adb/modules` is detected on a rooted device, execute `root_direct` (`am force-stop`, `pm clear`, `pm disable`, and `pm uninstall --user 0` fallback for `/oem` packages) while surfacing a clear context warning.
3. **Probe Before Acting:** Always run `python3 -m src.cli probe` first when a phone connects via USB Debugging. Present the detected root status, hardware/partition profile, selected mode (`root_direct` vs `non_root_user0`), and all advisories/trade-offs to the user before recommending packages.
4. **Hard-Locked Core Packages (`protected_core`):** Never disable or uninstall `android`, `com.android.systemui`, `com.android.settings`, `com.android.phone`, Sony camera/color/DRM core packages, or Qualcomm core services.
5. **Launcher & Quickstep Guardrail:** On Android 9+ (`sdk_int >= 28`), `com.sonymobile.home` (and carrier home apps) host Quickstep Recents UI. In `non_root_user0` mode, launcher packages are hard-locked (`locked: true`) to prevent breaking Recents navigation; in `root_direct`, warn clearly before touching them unless a QuickSwitch/system overlay is explicitly configured.
6. **Dry-Run & Explicit Confirmation:** Always run `python3 -m src.cli action ... --dry-run` first, show the exact affected packages and mode to the user, and wait for explicit confirmation in chat before passing `--apply`.
7. **Python Conventions:** Use Python standard library for runtime (`src/`), type hints, clean docstrings, and do not put emojis or decorative Unicode icons in code or JSON data.
