# Roadmap

> **Read in:** [Tiếng Việt](./ROADMAP.md) | **English** *(automatically translated by AI from [ROADMAP.md](./ROADMAP.md))*

This document outlines the current status of **cleanYourAndroidPhone** and its roadmap from an **AI Chat-First + Python CLI** tool for **Android devices (Android phones)** into a **complete Android debloating application across multiple device models and manufacturers**.

---

## Table of Contents

- [Completed (v0.1 — Core Engine Foundation for Android Devices)](#completed-v01--core-engine-foundation-for-android-devices)
- [Short-term — Data Validation and Multi-Vendor Readiness](#short-term--data-validation-and-multi-vendor-readiness)
- [Mid-term — Multi-Vendor Rule Ecosystem and Cleanup Presets](#mid-term--multi-vendor-rule-ecosystem-and-cleanup-presets)
- [Long-term — Full Multi-Vendor Android Support and App Packaging](#long-term--full-multi-vendor-android-support-and-app-packaging)
- [Immutable Safety Principles (Preserved Across All Versions Including Apps)](#immutable-safety-principles-preserved-across-all-versions-including-apps)

---

## Completed (v0.1 — Core Engine Foundation for Android Devices)

- [x] **AI Chat-First + Python CLI Architecture:** Completed the [.agents/skills/clean-android-device/SKILL.md](./.agents/skills/clean-android-device/SKILL.md) runbook and [GEMINI.md](./GEMINI.md) safety rules, allowing users to operate through any AI client that supports workspace context and CLI execution.
- [x] **Device Identification & Smart Advisory (`probe`):**
  - Detects USB connection states (`device`, `unauthorized`, `offline`, `multiple_devices`, `no_device`).
  - Probes root access (`su -c id` with timeout) and detects `/data/adb/modules` environments.
  - Reads `HardwareProfile` (`market_name`, `device_name`, `display_name`, Android/SDK version, RAM, A/B, Dynamic Partitions, `/oem`, installed launchers).
  - Automatically selects `root_direct` or `non_root_user0` mode along with `advisories` and `tradeoff` explanations.
- [x] **Package Scanning & Hard Guardrails (`scan`, `action`):**
  - Accurately distinguishes 3 package states: `active`, `disabled`, `uninstalled_user0`.
  - Saves snapshots to `data/latest_inventory.json` and timestamped snapshot history.
  - Hard-locks `protected_exact` / `protected_prefixes`, locks `launcher_packages` in `non_root_user0` mode on Android 9+, and enforces `--dry-run` by default.
- [x] **UI Optimization & Recovery (`ui-scale`, `history`, `rollback`):**
  - Reads and adjusts animation scales (`0.0`, `0.5`, `1.0`).
  - Records per-device audit logs in `logs/audit_history_{serial}.json` (unlimited records) and supports rollback by recent count or package list.
- [x] **Automated Testing:** 18 mocked unit tests in `tests/` (`test_adb_service.py`, `test_device_advisor.py`, `test_cli.py`).

---

## Short-term — Data Validation and Multi-Vendor Readiness

- [ ] **Schema validation for `rules/packages_rules.json`:** Add unit tests to verify ruleset consistency (no duplicate packages, no conflicts between `protected_exact` and `known_packages`, valid `recommended_action` values, no emojis).
- [ ] **Expand multi-vendor protection (`protected_core` & `launcher_packages`):**
  - Add default launchers and core system packages (security, system accounts, telephony/camera services) for major OEMs (Samsung, Xiaomi, OPPO/Realme/OnePlus, Google Pixel, Vivo) to prevent accidental disables or breaking Recents UI on non-rooted devices.
- [ ] **Automated CI on GitHub Actions:** Set up a workflow to run `pytest` automatically on every Pull Request and push to `main`.

---

## Mid-term — Multi-Vendor Rule Ecosystem and Cleanup Presets

- [ ] **Modular Vendor Rule Packs:**
  - Evolve from a single `rules/packages_rules.json` file to vendor-specific rule packs (e.g., Sony, Samsung One UI, Xiaomi HyperOS/MIUI, OPPO/ColorOS, Pixel/AOSP, Japanese carriers) combined with shared base rules.
  - Automatically load the matching rule pack based on the `manufacturer` / `brand` detected by `probe`.
- [ ] **Preset Profiles & Export/Import:**
  - Provide goal-based presets (*Safe Baseline*, *RAM/Battery Saver for <= 4 GB RAM*, *Carrier Bloat Cleanup*).
  - Allow exporting/importing cleaned package profiles to quickly reapply after a factory reset or sync across identical models (still requiring `--dry-run` preview before applying).
- [ ] **Detailed Partition & Dependency Warnings:**
  - Clearly surface package partitions (`/system`, `/product`, `/vendor`, `/oem`) during `scan` and proactively suggest `uninstall_user0` for `/oem` packages.
  - Add OEM-specific cross-dependency warnings (e.g., services tied to Samsung Knox, Xiaomi Security, Sony Camera/Bravia).

---

## Long-term — Full Multi-Vendor Android Support and App Packaging

- [ ] **Comprehensive Multi-Vendor Android Coverage:**
  - Adaptive classification and safety recommendations tailored by OEM, Android version, and Root/Non-Root state, backed by a reviewed community rule update mechanism.
- [ ] **Cross-Platform Desktop App (GUI) for Everyday Users:**
  - Wrap the Core Engine (`src/device_advisor.py`, `src/adb_service.py`, `rules/`) in a visual desktop interface (device dashboard & risk advisories, searchable/preset package filter table, dry-run command preview before applying, history & 1-click rollback) so no terminal usage is required.
- [ ] **Companion Android App (On-Device Cleanup):**
  - Build an on-device Android app that works without a PC cable:
    - For **non-rooted** devices: connect via **Wireless Debugging / Shizuku API** to safely run `user 0` operations.
    - For **rooted** devices: execute directly via on-device `su` access.

---

## Immutable Safety Principles (Preserved Across All Versions Including Apps)

Regardless of multi-vendor expansion or packaging into Desktop/Android apps, these boundaries **never change**:
- **Never modify physical system partitions:** Never mount `/system`, `/product`, or `/oem` as read-write and never run `rm -rf` on stock APKs (preserving `dm-verity` / AVB).
- **Never generate Magisk modules or systemless `.replace` files.**
- **Always enforce Preview before Apply & Audit Log for Rollback** if any feature loss occurs.

---

Want to contribute rules for a new device or discuss app architecture? Check [CONTRIBUTING.en.md](./CONTRIBUTING.en.md) or open an Issue on GitHub.
