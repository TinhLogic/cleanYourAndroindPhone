# cleanYourAndroidPhone

> **Read in:** [Tiếng Việt](./README.md) | **English** *(automatically translated by AI from [README.md](./README.md))*

A tool to inspect, classify, and safely debloat Android system apps over **ADB (USB Debugging)** using an **AI Chat-First + Python CLI** architecture (zero third-party runtime dependencies).

When any **Android device** is connected via USB Debugging, the tool automatically probes root status (`root_direct` or `non_root_user0`) along with the device's hardware/partition profile to select the appropriate execution mode and present safety advisories before making any changes.

---

## Table of Contents

- [Requirements and Setup](#requirements-and-setup)
- [Two Ways to Run](#two-ways-to-run)
  - [Option 1: Run via AI Chat-First (Recommended)](#option-1-run-via-ai-chat-first-recommended)
  - [Option 2: Run Directly via Terminal CLI](#option-2-run-directly-via-terminal-cli)
- [Core Safety Mechanisms](#core-safety-mechanisms)
- [Automated Tests](#automated-tests)
- [Related Documents](#related-documents)

---

## Requirements and Setup

1. **On your computer (macOS / Linux):**
   - Python 3.10+
   - `adb` (Android SDK Platform-Tools). Verify (and auto-install via Homebrew if missing) with:
     ```bash
     ./scripts/check_env.sh
     ```
2. **On your Android phone:**
   - **Enable Developer Options:** Open **Settings -> About phone**, tap **Build number** **7 times** until you see the developer mode confirmation *(some vendors place it under **Software information**, or require tapping **MIUI/OS version** on Xiaomi)*.
   - **Enable USB Debugging:** Open **Settings -> System -> Developer options** (or **Settings -> Developer options / Additional settings**), enable **USB debugging**, and connect the USB cable to your computer.
   - Tap **Allow** when the **Allow USB debugging** prompt appears on your phone (check *Always allow from this computer* for personal machines).
   - If your device is rooted, grant superuser access when your root manager prompts for `ADB Shell`.

---

## Two Ways to Run

### Option 1: Run via AI Chat-First (Recommended)

Open the `cleanYourAndroidPhone` folder in **any AI coding client / chat agent** that supports workspace context and terminal execution (such as Claude Code, Cursor, Codex, Gemini CLI, Antigravity, etc.). Point the AI Agent to the rules in `GEMINI.md` and the runbook `.agents/skills/clean-android-device/SKILL.md`, then chat naturally so the agent invokes `python3 -m src.cli` for you:

1. **Probe device & review advisories:**
   - Ask: *"Check the connected phone"*
   - The AI Agent runs `probe` and reports the friendly device name (`display_name`), Root / Non-root status, selected mode (`root_direct` or `non_root_user0`), RAM / Android / partition details (A/B, Dynamic, `/oem`), and safety trade-offs.
2. **Scan & classify system packages:**
   - Ask: *"Scan packages on the phone and suggest cleanup candidates"*
   - The AI Agent runs `scan --snapshot` (saved to `data/latest_inventory.json`), inspects unclassified `other_system` packages, and proposes adding descriptions to `rules/packages_rules.json`.
3. **Preview & clean safely:**
   - The AI Agent always runs `--dry-run` first so you can review the affected packages and planned commands, running `--apply` only after your explicit confirmation in chat.
4. **Troubleshoot & rollback:**
   - Ask: *"Restore the app I just removed"* or share any error so the agent checks `logs/audit_history_{serial}.json` and runs `rollback`.

#### Installing extra apps while using Option 1
- **Play Store apps (e.g., Niagara Launcher):** Install directly from Google Play on the phone, then ask the AI Agent to re-run `probe` so the tool detects the new launcher.
- **Local `.apk` files:** Share the `.apk` file path in chat and ask the agent to install it via `adb install -r <path_to_apk>` (or `adb install-multiple` for split APKs).
- **Open-source apps (e.g., Lawnchair on GitHub Releases):** Ask the AI Agent to find the official release, confirm the source before downloading, and install via `adb install`.

---

### Option 2: Run Directly via Terminal CLI

Run from the project root directory (uses system `python3` directly, no `.venv` activation required):

```bash
# 1. List connected Android devices over ADB
python3 -m src.cli devices

# 2. Read device name, root status, hardware profile & advisories
python3 -m src.cli probe
# Specify serial when multiple devices are connected:
python3 -m src.cli probe --serial <SERIAL>

# 3. Scan all system packages and save a snapshot (data/latest_inventory.json)
python3 -m src.cli scan --snapshot
# Filter by category, status, or keyword:
python3 -m src.cli scan --category google_optional --status active --q videos

# 4. Preview first (--dry-run is the default; makes no changes on device)
python3 -m src.cli action --action disable --packages com.google.android.videos --dry-run
# For non-rooted devices, use uninstall_user0 or disable_user0:
python3 -m src.cli action --action uninstall_user0 --packages com.google.android.videos --dry-run

# 5. Apply changes after carefully reviewing the dry-run output
python3 -m src.cli action --action disable --packages com.google.android.videos --apply

# 6. View or adjust UI animation scale (0.0, 0.5, 1.0)
python3 -m src.cli ui-scale
python3 -m src.cli ui-scale --scale 0.5

# 7. View action history (unlimited records) and rollback
python3 -m src.cli history
python3 -m src.cli history --serial <SERIAL> --limit 20
python3 -m src.cli rollback --last 1 --apply
python3 -m src.cli rollback --packages com.google.android.videos --apply
```

---

## Core Safety Mechanisms

- **No physical partition modifications:** Never mounts `/system`, `/product`, or `/oem` as read-write and never runs `rm -rf`, keeping `dm-verity` / AVB intact.
- **No Magisk module generation:** Even if `/data/adb/modules` is present, the tool uses `root_direct` (`am force-stop`, `pm clear`, `pm disable`, falling back to `pm uninstall --user 0` for `/oem`) with clear context warnings.
- **Hard-locked core packages (`protected_core`):** Always blocks actions on critical system packages (`android`, `com.android.systemui`, `com.android.settings`, `com.android.phone`, vendor camera/color/DRM, Qualcomm, etc.).
- **Quickstep / Recents UI protection (Android 9+):** Automatically locks stock launchers in non-root mode so Recents navigation does not break.
- **Audit Log & Rollback:** Every executed action is recorded in `logs/audit_history_{serial}.json` (with no record limit) for fast per-device rollback.

---

## Automated Tests

Install `pytest` into `.venv` and run the full unit test suite:

```bash
./scripts/check_env.sh --setup-venv
.venv/bin/pytest -v
```

---

## Related Documents

- [GEMINI.md](./GEMINI.md) — Project context and safety rules for AI Agents (AI Chat-First).
- [.agents/skills/clean-android-device/SKILL.md](./.agents/skills/clean-android-device/SKILL.md) — Chat workflow runbook.
- [rules/packages_rules.json](./rules/packages_rules.json) — Package classification ruleset.
- [docs/implementation_plan.md](./docs/implementation_plan.md) — Detailed architecture and implementation plan.
- [CONTRIBUTING.en.md](./CONTRIBUTING.en.md) — Contribution guidelines, coding standards, and rule submission guide.
- [CODE_OF_CONDUCT.en.md](./CODE_OF_CONDUCT.en.md) — Community Code of Conduct.
- [ROADMAP.en.md](./ROADMAP.en.md) — Current status and project development roadmap.
