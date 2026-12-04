---
name: clean-android-device
description: >-
  Use this skill whenever the user asks to inspect, probe, debloat, clean UI,
  optimize animations, analyze system packages, troubleshoot errors, or rollback
  packages on an Android phone connected via USB Debugging (ADB) in this project.
---

# Clean Android Device Runbook (AI Chat-First)

Use the Python CLI (`python3 -m src.cli`) to inspect the connected phone, explain trade-offs clearly, classify unknown packages, run safe dry-runs, and recover from issues.

## Step 1: Environment & USB Device Probe
1. If `adb` fails or is missing, run `./scripts/check_env.sh` to verify or install `android-platform-tools` via Homebrew.
2. Run:
   ```bash
   python3 -m src.cli probe
   ```
   (If multiple devices are attached, check `python3 -m src.cli devices` and pass `--serial <serial>`.)
3. Inspect the JSON output (`device`, `root_status`, `hardware_profile`, `capabilities`, `advisories`):
   - If `connected` is `false` or `capabilities.mode == "blocked"`, explain the exact USB state (`no_device`, `unauthorized`, `offline`) and how to fix it on the phone.
   - Otherwise, summarize for the user:
     - Friendly device name (`device.display_name` / `hardware_profile.display_name`, e.g. `Sony Xperia XZ2 (H8216)`), `device.serial`, and `device_name` if customized.
     - Whether the device is **Rooted** or **Non-root**, and which mode was selected (`root_direct` vs `non_root_user0`).
     - Key hardware/partition facts (manufacturer, model, Android version/SDK, RAM, A/B or dynamic partitions, `/oem`, installed launchers).
     - All **advisories and trade-offs** returned in `advisories` (e.g. non-root does not free `/system` storage; Android 9+ Quickstep/Recents warning; non-Sony firmware warning).

## Step 2: Scan Packages & Enrich Rules
1. Run a snapshot scan:
   ```bash
   python3 -m src.cli scan --snapshot
   ```
   This saves `data/latest_inventory.json` and `data/snapshot_<timestamp>.json`.
2. Review the summary counts by category and inspect any packages in `other_system` (especially when scanning a non-Sony phone or a different Xperia XZ2 regional firmware).
3. For unknown or ambiguous packages in `data/latest_inventory.json`:
   - Research their exact purpose (use `search_web` when needed; never guess if uncertain).
   - Propose updating `rules/packages_rules.json` with concise Vietnamese `description` and `recommended_action` (`disable`, `uninstall_user0`, or `none` if hardware/system critical).
   - Move any newly discovered critical hardware/camera/telephony/DRM dependencies to `protected_exact` or `protected_prefixes`.

## Step 3: Dry-Run & User Confirmation (Mandatory)
1. Never apply destructive or state-changing package actions without user confirmation.
2. First run dry-run with the mode-appropriate action (`disable` for `root_direct`, `uninstall_user0` or `disable_user0` for `non_root_user0`):
   ```bash
   python3 -m src.cli action --action <action> --packages <pkg1> <pkg2> --dry-run
   ```
3. Present the dry-run result table clearly to the user (package name, category, description, planned command, any blocked/locked items) and ask for explicit approval.

## Step 4: Apply, UI Tweaks & Verification
1. After user confirmation, run the same command with `--apply`:
   ```bash
   python3 -m src.cli action --action <action> --packages <pkg1> <pkg2> --apply
   ```
2. Optionally inspect or adjust animation scales if requested:
   ```bash
   python3 -m src.cli ui-scale --scale 0.5
   ```
3. Verify the outcome in the JSON results (`status: "success"`) and audit log (`logs/audit_history_{serial}.json`).

## Step 5: Troubleshooting & Rollback
- If `su -c` fails due to a specific root binary syntax difference, inspect the exact stderr in the CLI JSON output before adjusting command invocation.
- If `pm disable` fails on an `/oem` package, retry with `--action uninstall_user0`.
- If the user reports a missing feature (e.g. Sony Album, Music, Quickstep Recents, or carrier/telephony service), inspect history and rollback immediately:
  ```bash
  python3 -m src.cli history --limit 20
  python3 -m src.cli rollback --last 1 --apply
  ```
  (Or `--packages <pkg1> ... --apply` to restore specific packages.)
