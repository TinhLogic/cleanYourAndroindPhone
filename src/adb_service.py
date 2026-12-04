"""ADB device probing, package scanning, rule-based classification, execution, and rollback."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.device_advisor import evaluate_device
from src.models import (
    DeviceSummary,
    HardwareProfile,
    ProbeReport,
    RootStatus,
)

ROOT_DIR = Path(__file__).resolve().parent.parent
RULES_PATH = ROOT_DIR / "rules" / "packages_rules.json"
DATA_DIR = ROOT_DIR / "data"
LOG_DIR = ROOT_DIR / "logs"
PACKAGE_NAME_PATTERN = re.compile(r"^[a-zA-Z0-9_]+(\.[a-zA-Z0-9_]+)+$")
SERIAL_PATTERN = re.compile(r"^[a-zA-Z0-9._:-]+$")

CATEGORY_LABELS: dict[str, str] = {
    "protected_core": "Hệ thống cốt lõi (Khóa)",
    "ui_launcher": "Giao diện & Launcher",
    "ui_clutter": "Tiện ích giao diện thừa",
    "sony_bloat": "Ứng dụng Sony cài sẵn",
    "carrier_oem": "Ứng dụng nhà mạng / OEM",
    "google_optional": "Ứng dụng Google tùy chọn",
    "other_system": "Gói hệ thống chưa phân loại",
}


class AdbDeviceError(RuntimeError):
    """Raised when ADB communication or device command execution fails."""


class AdbNotFoundError(AdbDeviceError):
    """Raised when the adb binary cannot be located on the host machine."""


def resolve_adb_binary() -> str:
    """Resolve the path to the `adb` binary without assuming host PATH completeness."""
    env_adb = os.environ.get("ADB_PATH", "").strip()
    if env_adb:
        if os.path.isfile(env_adb) and os.access(env_adb, os.X_OK):
            return env_adb
        raise AdbNotFoundError(f"ADB_PATH points to invalid executable: {env_adb}")

    which_adb = shutil.which("adb")
    if which_adb:
        return which_adb

    for candidate in ("/opt/homebrew/bin/adb", "/usr/local/bin/adb"):
        if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate

    raise AdbNotFoundError(
        "Không tìm thấy binary `adb`. Hãy chạy `./scripts/check_env.sh` hoặc "
        "`brew install --cask android-platform-tools`."
    )


class AdbDeviceService:
    """Manages ADB multi-device probing, package scanning, guarded actions, and rollback."""

    def __init__(
        self,
        rules_path: Path | None = None,
        data_dir: Path | None = None,
        log_dir: Path | None = None,
    ) -> None:
        self.rules_path = rules_path or RULES_PATH
        self.data_dir = data_dir or DATA_DIR
        self.log_dir = log_dir or LOG_DIR
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.log_dir.mkdir(parents=True, exist_ok=True)

    def _get_audit_log_path(self, serial: str) -> Path:
        """Return the per-device audit history JSON path (`audit_history_{serial}.json`)."""
        self._validate_serial(serial)
        safe_serial = serial.replace(":", "_")
        return self.log_dir / f"audit_history_{safe_serial}.json"

    def _load_rules(self) -> dict[str, Any]:
        return json.loads(self.rules_path.read_text(encoding="utf-8"))

    def _validate_package_name(self, package_name: str) -> None:
        # "android" is the core AOSP framework package (single-segment)
        if package_name != "android" and not PACKAGE_NAME_PATTERN.match(package_name):
            raise ValueError(f"Invalid Android package name: {package_name}")

    def _validate_serial(self, serial: str) -> None:
        if not SERIAL_PATTERN.match(serial):
            raise ValueError(f"Invalid ADB device serial: {serial}")

    def _run_adb(
        self,
        args: list[str],
        serial: str | None = None,
        timeout: int = 15,
    ) -> str:
        adb_bin = resolve_adb_binary()
        cmd = [adb_bin]
        if serial:
            self._validate_serial(serial)
            cmd.extend(["-s", serial])
        cmd.extend(args)

        try:
            process = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=False,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired as exc:
            raise AdbDeviceError(f"ADB command timed out after {timeout}s: {' '.join(args)}") from exc

        if process.returncode != 0:
            err = process.stderr.strip() or process.stdout.strip()
            raise AdbDeviceError(f"ADB failed ({' '.join(args)}): {err}")
        return process.stdout.strip()

    def _run_shell(self, command: str, serial: str, rooted: bool = False, timeout: int = 15) -> str:
        if rooted:
            # Escape double quotes when wrapping inside su -c "..."
            escaped = command.replace('"', '\\"')
            return self._run_adb(["shell", f'su -c "{escaped}"'], serial=serial, timeout=timeout)
        return self._run_adb(["shell", command], serial=serial, timeout=timeout)

    def list_devices(self) -> list[DeviceSummary]:
        """List all USB/ADB devices visible to the local ADB server."""
        raw = self._run_adb(["devices", "-l"])
        devices: list[DeviceSummary] = []
        for line in raw.splitlines()[1:]:
            line = line.strip()
            if not line:
                continue
            parts = line.split()
            if len(parts) < 2:
                continue
            serial = parts[0]
            state = parts[1]
            meta: dict[str, str] = {}
            for token in parts[2:]:
                if ":" in token:
                    k, v = token.split(":", 1)
                    meta[k] = v
            devices.append(
                DeviceSummary(
                    serial=serial,
                    state=state,
                    model=meta.get("model", "").replace("_", " "),
                    manufacturer="",
                    usb_transport=meta.get("transport_id", ""),
                )
            )
        return devices

    def _resolve_target_device(self, serial: str | None) -> tuple[DeviceSummary | None, str]:
        devices = self.list_devices()
        if serial:
            self._validate_serial(serial)
            for dev in devices:
                if dev.serial == serial:
                    return dev, dev.state
            return None, "no_device"

        if not devices:
            return None, "no_device"
        if len(devices) > 1:
            return None, "multiple_devices"
        return devices[0], devices[0].state

    def _probe_root(self, serial: str) -> RootStatus:
        """Probe whether `su` grants uid=0(root) without hanging on interactive prompts."""
        adb_bin = resolve_adb_binary()
        self._validate_serial(serial)
        try:
            proc = subprocess.run(
                [adb_bin, "-s", serial, "shell", "su -c id"],
                capture_output=True,
                text=True,
                check=False,
                timeout=4,
            )
        except subprocess.TimeoutExpired:
            return RootStatus(
                rooted=False,
                su_binary_found=True,
                root_type_hint="timeout_or_denied",
                detail="su -c id timed out (có thể đang chờ xác nhận cấp quyền root trên màn hình điện thoại).",
            )

        out = (proc.stdout or "").strip()
        err = (proc.stderr or "").strip()
        if proc.returncode == 0 and "uid=0(root)" in out:
            has_modules = False
            try:
                mod_out = self._run_shell(
                    "test -d /data/adb/modules && echo HAS_MODULES || echo NO_MODULES",
                    serial=serial,
                    rooted=True,
                    timeout=4,
                )
                has_modules = "HAS_MODULES" in mod_out
            except AdbDeviceError:
                has_modules = False

            return RootStatus(
                rooted=True,
                su_binary_found=True,
                root_type_hint="magisk_or_ksu_env" if has_modules else "su_direct",
                detail=out,
            )

        # Distinguish missing su binary vs denied root permission
        su_exists = False
        try:
            which_out = self._run_shell("command -v su || true", serial=serial, rooted=False, timeout=4)
            su_exists = bool(which_out.strip())
        except AdbDeviceError:
            su_exists = False

        reason = err or out or ("su binary found but permission denied" if su_exists else "su binary not found")
        return RootStatus(
            rooted=False,
            su_binary_found=su_exists,
            root_type_hint="timeout_or_denied" if su_exists else "none",
            detail=reason,
        )

    def get_installed_launchers(self, serial: str) -> list[str]:
        """Return package names that handle MAIN + HOME intents."""
        output = self._run_adb(
            [
                "shell",
                "cmd package query-activities -a android.intent.action.MAIN -c android.intent.category.HOME",
            ],
            serial=serial,
        )
        launchers: set[str] = set()
        for line in output.splitlines():
            line = line.strip()
            if line.startswith("packageName="):
                pkg = line.split("=", 1)[1].strip()
                if pkg:
                    launchers.add(pkg)
        return sorted(launchers)

    def _read_hardware_profile(self, serial: str) -> HardwareProfile:
        """Read standard AOSP device properties, partition flags, RAM, and storage over ADB."""
        probe_script = (
            "printf 'manufacturer=%s\\n' \"$(getprop ro.product.manufacturer)\"; "
            "printf 'brand=%s\\n' \"$(getprop ro.product.brand)\"; "
            "printf 'model=%s\\n' \"$(getprop ro.product.model)\"; "
            "printf 'device=%s\\n' \"$(getprop ro.product.device)\"; "
            "printf 'semc_product_name=%s\\n' \"$(getprop ro.semc.product.name)\"; "
            "printf 'marketname=%s\\n' \"$(getprop ro.product.marketname)\"; "
            "printf 'device_name=%s\\n' \"$(settings get global device_name 2>/dev/null || true)\"; "
            "printf 'android_version=%s\\n' \"$(getprop ro.build.version.release)\"; "
            "printf 'sdk_int=%s\\n' \"$(getprop ro.build.version.sdk)\"; "
            "printf 'build_id=%s\\n' \"$(getprop ro.build.display.id)\"; "
            "printf 'build_tags=%s\\n' \"$(getprop ro.build.tags)\"; "
            "printf 'abi=%s\\n' \"$(getprop ro.product.cpu.abi)\"; "
            "printf 'ab_update=%s\\n' \"$(getprop ro.build.ab_update)\"; "
            "printf 'dynamic_partitions=%s\\n' \"$(getprop ro.boot.dynamic_partitions)\"; "
            "if [ -d /oem ]; then echo 'has_oem=true'; else echo 'has_oem=false'; fi; "
            "grep -E '^(MemTotal|MemAvailable):' /proc/meminfo 2>/dev/null || true; "
            "df -k /data 2>/dev/null | tail -n 1 || true"
        )
        raw = self._run_shell(probe_script, serial=serial, rooted=False, timeout=10)
        kv: dict[str, str] = {}
        mem_total_kb = 0
        mem_avail_kb = 0
        data_free_mb = 0

        for line in raw.splitlines():
            line = line.strip()
            if not line:
                continue
            if line.startswith("MemTotal:"):
                mem_total_kb = _extract_first_int(line)
            elif line.startswith("MemAvailable:"):
                mem_avail_kb = _extract_first_int(line)
            elif "=" in line and not line.startswith("/"):
                k, v = line.split("=", 1)
                kv[k.strip()] = v.strip()
            else:
                # Parse `df -k /data` last line: Filesystem 1K-blocks Used Available Use% Mounted
                cols = line.split()
                if len(cols) >= 4 and cols[3].isdigit():
                    data_free_mb = int(cols[3]) // 1024

        sdk_raw = kv.get("sdk_int", "0")
        sdk_int = int(sdk_raw) if sdk_raw.isdigit() else 0
        launchers = self.get_installed_launchers(serial)
        manufacturer = kv.get("manufacturer", "")
        model = kv.get("model", "")
        market_name = kv.get("semc_product_name") or kv.get("marketname") or ""
        raw_device_name = kv.get("device_name", "")
        device_name = "" if raw_device_name.lower() == "null" else raw_device_name
        display_name = _format_display_name(manufacturer, market_name, device_name, model)

        return HardwareProfile(
            manufacturer=manufacturer,
            brand=kv.get("brand", ""),
            model=model,
            device=kv.get("device", ""),
            android_version=kv.get("android_version", ""),
            sdk_int=sdk_int,
            build_id=kv.get("build_id", ""),
            build_tags=kv.get("build_tags", ""),
            abi=kv.get("abi", ""),
            ram_total_mb=mem_total_kb // 1024 if mem_total_kb else 0,
            ram_available_mb=mem_avail_kb // 1024 if mem_avail_kb else 0,
            data_free_mb=data_free_mb,
            is_ab_partition=kv.get("ab_update", "").lower() == "true",
            is_dynamic_partitions=kv.get("dynamic_partitions", "").lower() == "true",
            has_oem_partition=kv.get("has_oem", "").lower() == "true",
            launchers=launchers,
            market_name=market_name,
            device_name=device_name,
            display_name=display_name,
        )

    def probe_device(self, serial: str | None = None) -> ProbeReport:
        """Probe USB connection, root access, hardware profile, and generate advisories."""
        device, conn_state = self._resolve_target_device(serial)
        if conn_state != "device" or device is None:
            empty_root = RootStatus(
                rooted=False,
                su_binary_found=False,
                root_type_hint="none",
                detail="Chưa kiểm tra được vì thiết bị ADB chưa ở trạng thái sẵn sàng.",
            )
            capabilities, advisories = evaluate_device(conn_state, empty_root, None)
            return ProbeReport(
                connected=False,
                connection_state=conn_state,
                device=device,
                root_status=empty_root,
                hardware_profile=None,
                capabilities=capabilities,
                advisories=advisories,
            )

        root_status = self._probe_root(device.serial)
        profile = self._read_hardware_profile(device.serial)
        device.model = profile.model or device.model
        device.manufacturer = profile.manufacturer
        device.display_name = profile.display_name or device.model or device.serial
        capabilities, advisories = evaluate_device("device", root_status, profile)
        return ProbeReport(
            connected=True,
            connection_state="device",
            device=device,
            root_status=root_status,
            hardware_profile=profile,
            capabilities=capabilities,
            advisories=advisories,
        )

    def _classify(
        self,
        pkg_name: str,
        apk_path: str,
        rules: dict[str, Any],
        has_alt_launcher: bool,
        mode: str,
        sdk_int: int,
    ) -> dict[str, Any]:
        protected_exact = set(rules.get("protected_exact", []))
        protected_prefixes = tuple(rules.get("protected_prefixes", []))
        launcher_packages = set(rules.get("launcher_packages", []))
        known_packages = rules.get("known_packages", {})
        prefix_rules = rules.get("prefix_rules", [])

        if pkg_name in protected_exact or pkg_name.startswith(protected_prefixes):
            return {
                "category": "protected_core",
                "category_label": CATEGORY_LABELS["protected_core"],
                "description": "Thành phần hệ thống hoặc phần cứng Sony cốt lõi.",
                "recommended_action": "none",
                "locked": True,
                "lock_reason": "Khóa cứng để tránh treo máy hoặc mất tính năng phần cứng.",
            }

        if pkg_name in launcher_packages:
            if not has_alt_launcher:
                return {
                    "category": "ui_launcher",
                    "category_label": CATEGORY_LABELS["ui_launcher"],
                    "description": "Launcher mặc định (cung cấp giao diện đa nhiệm Quickstep).",
                    "recommended_action": "none",
                    "locked": True,
                    "lock_reason": "Cần cài đặt Launcher thay thế trước khi tắt Launcher gốc.",
                }
            if mode == "non_root_user0" and sdk_int >= 28:
                return {
                    "category": "ui_launcher",
                    "category_label": CATEGORY_LABELS["ui_launcher"],
                    "description": "Launcher mặc định (giữ chạy ngầm để bảo vệ Recents UI ở máy chưa root).",
                    "recommended_action": "none",
                    "locked": True,
                    "lock_reason": "Trên Android 9+ chưa root, khóa Launcher gốc để tránh hỏng Recents UI.",
                }
            return {
                "category": "ui_launcher",
                "category_label": CATEGORY_LABELS["ui_launcher"],
                "description": "Launcher mặc định (lưu ý: tắt có thể ảnh hưởng Quickstep Recents UI).",
                "recommended_action": "disable" if mode == "root_direct" else "uninstall_user0",
                "locked": False,
                "lock_reason": "",
            }

        if pkg_name in known_packages:
            entry = known_packages[pkg_name]
            cat = entry.get("category", "other_system")
            rec = entry.get("recommended_action", "disable")
            if mode == "non_root_user0" and rec == "disable":
                rec = "uninstall_user0"
            return {
                "category": cat,
                "category_label": CATEGORY_LABELS.get(cat, cat),
                "description": entry.get("description", ""),
                "recommended_action": rec,
                "locked": cat == "protected_core",
                "lock_reason": "Đánh dấu bảo vệ trong rules." if cat == "protected_core" else "",
            }

        for rule in prefix_rules:
            if pkg_name.startswith(rule["prefix"]):
                cat = rule.get("category", "other_system")
                rec = rule.get("recommended_action", "disable")
                if mode == "non_root_user0" and rec == "disable":
                    rec = "uninstall_user0"
                return {
                    "category": cat,
                    "category_label": CATEGORY_LABELS.get(cat, cat),
                    "description": rule.get("description", ""),
                    "recommended_action": rec,
                    "locked": False,
                    "lock_reason": "",
                }

        if apk_path.startswith("/oem/"):
            return {
                "category": "carrier_oem",
                "category_label": CATEGORY_LABELS["carrier_oem"],
                "description": "Gói nằm trên phân vùng /oem của Sony/nhà mạng.",
                "recommended_action": "uninstall_user0",
                "locked": False,
                "lock_reason": "",
            }

        return {
            "category": "other_system",
            "category_label": CATEGORY_LABELS["other_system"],
            "description": "Chưa có mô tả trong rules (AI Agent có thể phân tích gói này).",
            "recommended_action": "disable" if mode == "root_direct" else "uninstall_user0",
            "locked": False,
            "lock_reason": "",
        }

    def scan_packages(
        self,
        serial: str | None = None,
        save_snapshot: bool = True,
        q: str = "",
        category: str = "all",
        status: str = "all",
    ) -> dict[str, Any]:
        """Scan system packages, determine accurate active/disabled/uninstalled_user0 state, and classify."""
        probe = self.probe_device(serial=serial)
        if not probe.connected or probe.device is None or probe.hardware_profile is None:
            raise AdbDeviceError(
                probe.advisories[0].detail if probe.advisories else "Thiết bị ADB chưa sẵn sàng."
            )

        target_serial = probe.device.serial
        rooted = probe.root_status.rooted
        mode = probe.capabilities.mode
        sdk_int = probe.hardware_profile.sdk_int

        rules = self._load_rules()
        launcher_set = set(rules.get("launcher_packages", []))
        has_alt_launcher = any(pkg not in launcher_set for pkg in probe.hardware_profile.launchers)

        all_u_raw = self._run_shell("pm list packages -s -u -f", serial=target_serial, rooted=rooted)
        active_s_raw = self._run_shell("pm list packages -s", serial=target_serial, rooted=rooted)
        disabled_raw = self._run_shell("pm list packages -d", serial=target_serial, rooted=rooted)

        installed_user0_set: set[str] = {
            line[len("package:"):].strip()
            for line in active_s_raw.splitlines()
            if line.strip().startswith("package:")
        }
        disabled_set: set[str] = {
            line[len("package:"):].strip()
            for line in disabled_raw.splitlines()
            if line.strip().startswith("package:")
        }

        inventory: list[dict[str, Any]] = []
        for line in all_u_raw.splitlines():
            line = line.strip()
            if not line.startswith("package:"):
                continue
            payload = line[len("package:"):]
            split_idx = payload.rfind("=")
            if split_idx == -1:
                continue
            apk_path = payload[:split_idx]
            pkg_name = payload[split_idx + 1:]

            if pkg_name in disabled_set:
                pkg_status = "disabled"
            elif pkg_name not in installed_user0_set:
                pkg_status = "uninstalled_user0"
            else:
                pkg_status = "active"

            meta = self._classify(pkg_name, apk_path, rules, has_alt_launcher, mode, sdk_int)
            inventory.append(
                {
                    "package_name": pkg_name,
                    "apk_path": apk_path,
                    "status": pkg_status,
                    "disabled": pkg_status != "active",
                    **meta,
                }
            )

        inventory.sort(
            key=lambda item: (bool(item["locked"]), str(item["category"]), str(item["package_name"]))
        )

        if save_snapshot:
            timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            snapshot_payload = {
                "scanned_at": datetime.now(timezone.utc).isoformat(),
                "probe": probe.to_dict(),
                "total_packages": len(inventory),
                "packages": inventory,
            }
            serialized = json.dumps(snapshot_payload, indent=2, ensure_ascii=False)
            (self.data_dir / f"snapshot_{timestamp}.json").write_text(serialized, encoding="utf-8")
            (self.data_dir / "latest_inventory.json").write_text(serialized, encoding="utf-8")

        category_counts: dict[str, int] = {}
        status_counts: dict[str, int] = {}
        for item in inventory:
            category_counts[item["category"]] = category_counts.get(item["category"], 0) + 1
            status_counts[item["status"]] = status_counts.get(item["status"], 0) + 1

        q_lower = q.strip().lower()
        filtered = [
            item
            for item in inventory
            if (category == "all" or item["category"] == category)
            and (status == "all" or item["status"] == status)
            and (
                not q_lower
                or q_lower in item["package_name"].lower()
                or q_lower in item["description"].lower()
                or q_lower in item["apk_path"].lower()
            )
        ]

        return {
            "device": probe.device.to_dict(),
            "mode": mode,
            "total_count": len(inventory),
            "filtered_count": len(filtered),
            "category_counts": category_counts,
            "status_counts": status_counts,
            "packages": filtered,
        }

    def _is_hard_protected(self, pkg: str, rules: dict[str, Any]) -> bool:
        protected_exact = set(rules.get("protected_exact", []))
        protected_prefixes = tuple(rules.get("protected_prefixes", []))
        return pkg in protected_exact or pkg.startswith(protected_prefixes)

    def _build_action_commands(self, pkg: str, action: str, rooted: bool) -> list[str]:
        if action == "disable":
            return [f"am force-stop {pkg}", f"pm clear {pkg}", f"pm disable {pkg}"]
        if action == "disable_user0":
            return [f"am force-stop {pkg}", f"pm disable-user --user 0 {pkg}"]
        if action == "uninstall_user0":
            return [f"am force-stop {pkg}", f"pm uninstall --user 0 {pkg}"]
        # restore
        cmds = [f"cmd package install-existing {pkg}"]
        if rooted:
            cmds.append(f"pm enable {pkg}")
        else:
            cmds.append(f"pm enable --user 0 {pkg}")
        return cmds

    def execute_package_action(
        self,
        packages: list[str],
        action: str,
        dry_run: bool = True,
        serial: str | None = None,
    ) -> list[dict[str, Any]]:
        """Validate guardrails and execute or preview package action according to device mode."""
        valid_actions = {"disable", "disable_user0", "uninstall_user0", "restore"}
        if action not in valid_actions:
            raise ValueError(f"Unsupported action: {action}")
        if not packages:
            return []

        probe = self.probe_device(serial=serial)
        if not probe.connected or probe.device is None:
            raise AdbDeviceError(
                probe.advisories[0].detail if probe.advisories else "Thiết bị ADB chưa sẵn sàng."
            )

        target_serial = probe.device.serial
        rooted = probe.root_status.rooted
        mode = probe.capabilities.mode

        if action not in probe.capabilities.allowed_actions:
            raise PermissionError(
                f"Hành động '{action}' không được phép ở chế độ '{mode}'. "
                f"Các hành động hợp lệ: {', '.join(probe.capabilities.allowed_actions)}"
            )

        rules = self._load_rules()
        scan_result = self.scan_packages(serial=target_serial, save_snapshot=False)
        current_map = {item["package_name"]: item for item in scan_result["packages"]}
        results: list[dict[str, Any]] = []

        for pkg in packages:
            self._validate_package_name(pkg)
            info = current_map.get(pkg)
            is_destructive = action in {"disable", "disable_user0", "uninstall_user0"}

            if is_destructive and (self._is_hard_protected(pkg, rules) or (info and info["locked"])):
                reason = (
                    info["lock_reason"]
                    if info and info["lock_reason"]
                    else "Gói nằm trong danh sách bảo vệ cốt lõi (protected_core)."
                )
                results.append(
                    {
                        "package_name": pkg,
                        "action": action,
                        "mode": mode,
                        "status": "blocked",
                        "detail": reason,
                    }
                )
                continue

            commands = self._build_action_commands(pkg, action, rooted)
            if dry_run:
                results.append(
                    {
                        "package_name": pkg,
                        "action": action,
                        "mode": mode,
                        "status": "dry_run_ok",
                        "commands": commands,
                        "detail": f"Sẽ thực thi ({mode}): " + " && ".join(commands),
                    }
                )
                continue

            try:
                last_output = ""
                for cmd in commands:
                    last_output = self._run_shell(cmd, serial=target_serial, rooted=rooted)
                record = {
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "serial": target_serial,
                    "mode": mode,
                    "package_name": pkg,
                    "action": action,
                    "status": "success",
                    "detail": last_output or "OK",
                }
                results.append(record)
                self._append_audit_log(record)
            except AdbDeviceError as exc:
                results.append(
                    {
                        "package_name": pkg,
                        "action": action,
                        "mode": mode,
                        "status": "error",
                        "detail": str(exc),
                    }
                )

        return results

    def get_animation_scales(self, serial: str | None = None) -> dict[str, str]:
        """Read global window, transition, and animator duration animation scales."""
        probe = self.probe_device(serial=serial)
        if not probe.connected or probe.device is None:
            raise AdbDeviceError(
                probe.advisories[0].detail if probe.advisories else "Thiết bị ADB chưa sẵn sàng."
            )
        target_serial = probe.device.serial
        keys = (
            "window_animation_scale",
            "transition_animation_scale",
            "animator_duration_scale",
        )
        scales: dict[str, str] = {}
        for key in keys:
            val = self._run_shell(f"settings get global {key}", serial=target_serial, rooted=False)
            scales[key] = "1.0" if val in {"null", ""} else val
        return scales

    def set_animation_scales(self, scale: float, serial: str | None = None) -> dict[str, str]:
        """Set animation scales (0.0, 0.5, or 1.0) using root if available or shell otherwise."""
        if scale not in {0.0, 0.5, 1.0}:
            raise ValueError("Scale must be 0.0, 0.5, or 1.0")
        probe = self.probe_device(serial=serial)
        if not probe.connected or probe.device is None:
            raise AdbDeviceError(
                probe.advisories[0].detail if probe.advisories else "Thiết bị ADB chưa sẵn sàng."
            )
        target_serial = probe.device.serial
        rooted = probe.root_status.rooted
        keys = (
            "window_animation_scale",
            "transition_animation_scale",
            "animator_duration_scale",
        )
        for key in keys:
            self._run_shell(f"settings put global {key} {scale}", serial=target_serial, rooted=rooted)
        return self.get_animation_scales(serial=target_serial)

    def _read_audit_file(self, path: Path) -> list[dict[str, Any]]:
        if not path.exists():
            return []
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []

    def _append_audit_log(self, entry: dict[str, Any]) -> None:
        serial = str(entry.get("serial", "")).strip()
        if not serial:
            raise ValueError("Audit log entry requires a non-empty device serial.")
        log_path = self._get_audit_log_path(serial)
        history = self._read_audit_file(log_path)
        history.insert(0, entry)
        log_path.write_text(
            json.dumps(history, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def get_audit_history(
        self,
        limit: int | None = None,
        serial: str | None = None,
    ) -> list[dict[str, Any]]:
        """Read package action history entries without artificial record limits."""
        if limit is not None and limit < 1:
            raise ValueError("limit must be >= 1")

        entries: list[dict[str, Any]] = []
        legacy_path = self.log_dir / "audit_history.json"

        if serial is not None:
            entries.extend(self._read_audit_file(self._get_audit_log_path(serial)))
            if legacy_path.exists():
                entries.extend(
                    item
                    for item in self._read_audit_file(legacy_path)
                    if item.get("serial") == serial
                )
        else:
            for path in sorted(self.log_dir.glob("audit_history_*.json")):
                entries.extend(self._read_audit_file(path))
            if legacy_path.exists():
                entries.extend(self._read_audit_file(legacy_path))

        entries.sort(key=lambda item: str(item.get("timestamp", "")), reverse=True)
        if limit is not None:
            return entries[:limit]
        return entries

    def rollback_last(
        self,
        count: int = 1,
        packages: list[str] | None = None,
        dry_run: bool = True,
        serial: str | None = None,
    ) -> list[dict[str, Any]]:
        """Restore specified packages or the last N affected packages from audit history."""
        if packages:
            target_pkgs = list(dict.fromkeys(packages))
        else:
            if count < 1:
                raise ValueError("count must be >= 1")
            history_serial = serial
            if history_serial is None:
                device, conn_state = self._resolve_target_device(None)
                if conn_state == "device" and device is not None:
                    history_serial = device.serial
            history = self.get_audit_history(serial=history_serial)
            target_pkgs = []
            seen: set[str] = set()
            for entry in history:
                if entry.get("status") != "success":
                    continue
                if entry.get("action") not in {"disable", "disable_user0", "uninstall_user0"}:
                    continue
                if history_serial and entry.get("serial") != history_serial:
                    continue
                pkg = entry.get("package_name", "")
                if pkg and pkg not in seen:
                    seen.add(pkg)
                    target_pkgs.append(pkg)
                if len(target_pkgs) >= count:
                    break

        if not target_pkgs:
            return []
        return self.execute_package_action(
            packages=target_pkgs,
            action="restore",
            dry_run=dry_run,
            serial=serial,
        )


def _extract_first_int(text: str) -> int:
    match = re.search(r"(\d+)", text)
    return int(match.group(1)) if match else 0


def _format_display_name(
    manufacturer: str,
    market_name: str,
    device_name: str,
    model: str,
) -> str:
    """Build a human-friendly device name combining manufacturer, market/device name, and model code."""
    primary = market_name.strip() or device_name.strip() or model.strip()
    if not primary:
        return manufacturer.strip()

    mfg = manufacturer.strip()
    if mfg.islower():
        mfg = mfg.capitalize()
    if mfg and not primary.lower().startswith(mfg.lower()):
        label = f"{mfg} {primary}"
    else:
        label = primary

    mdl = model.strip()
    if mdl and mdl.lower() not in label.lower():
        label = f"{label} ({mdl})"
    return label
