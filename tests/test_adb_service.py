"""Unit tests for AdbDeviceService using mocked subprocess calls."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from src.adb_service import AdbDeviceError, AdbDeviceService

RULES_PATH = Path(__file__).resolve().parent.parent / "rules" / "packages_rules.json"


def _cp(stdout: str = "", stderr: str = "", returncode: int = 0) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(args=["adb"], returncode=returncode, stdout=stdout, stderr=stderr)


def _hardware_output(
    manufacturer: str = "Sony",
    model: str = "SO-03K",
    sdk: str = "29",
    semc_product_name: str = "Xperia XZ2",
    marketname: str = "",
    device_name: str = "Xperia XZ2",
) -> str:
    return "\n".join(
        [
            f"manufacturer={manufacturer}",
            f"brand={manufacturer}",
            f"model={model}",
            "device=akari",
            f"semc_product_name={semc_product_name}",
            f"marketname={marketname}",
            f"device_name={device_name}",
            "android_version=10",
            f"sdk_int={sdk}",
            "build_id=52.1.B.0.266",
            "build_tags=release-keys",
            "abi=arm64-v8a",
            "ab_update=true",
            "dynamic_partitions=false",
            "has_oem=true",
            "MemTotal:        3830000 kB",
            "MemAvailable:    1500000 kB",
            "/dev/block/sda15 50000000 20000000 24576000 45% /data",
        ]
    )


def test_list_devices_parses_multiple_states(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr("src.adb_service.resolve_adb_binary", lambda: "/opt/homebrew/bin/adb")
    devices_out = (
        "List of devices attached\n"
        "CB5A2B1234\tdevice usb:1-1 product:H8216 model:H8216 device:akari transport_id:1\n"
        "1234567890\tunauthorized usb:1-2 transport_id:2\n"
    )
    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: _cp(stdout=devices_out))

    svc = AdbDeviceService(rules_path=RULES_PATH, data_dir=tmp_path / "data", log_dir=tmp_path / "logs")
    devices = svc.list_devices()

    assert len(devices) == 2
    assert devices[0].serial == "CB5A2B1234"
    assert devices[0].state == "device"
    assert devices[0].model == "H8216"
    assert devices[1].state == "unauthorized"


def test_probe_device_handles_su_timeout_gracefully(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr("src.adb_service.resolve_adb_binary", lambda: "/opt/homebrew/bin/adb")

    def fake_run(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        joined = " ".join(cmd)
        if "devices -l" in joined:
            return _cp("List of devices attached\nSER1\tdevice model:H8216 transport_id:1\n")
        if "su -c id" in joined:
            raise subprocess.TimeoutExpired(cmd=cmd, timeout=4)
        if "command -v su" in joined:
            return _cp("/system/bin/su")
        if "query-activities" in joined:
            return _cp("    packageName=com.sonymobile.home\n")
        if "getprop ro.product.manufacturer" in joined:
            return _cp(_hardware_output())
        return _cp("")

    monkeypatch.setattr(subprocess, "run", fake_run)
    svc = AdbDeviceService(rules_path=RULES_PATH, data_dir=tmp_path / "data", log_dir=tmp_path / "logs")
    report = svc.probe_device()

    assert report.connected is True
    assert report.root_status.rooted is False
    assert report.root_status.root_type_hint == "timeout_or_denied"
    assert report.capabilities.mode == "non_root_user0"
    assert report.hardware_profile is not None
    assert report.hardware_profile.ram_total_mb == 3740
    assert report.hardware_profile.is_ab_partition is True
    assert report.hardware_profile.market_name == "Xperia XZ2"
    assert report.hardware_profile.display_name == "Sony Xperia XZ2 (SO-03K)"
    assert report.device is not None
    assert report.device.display_name == "Sony Xperia XZ2 (SO-03K)"


def test_probe_device_friendly_name_fallbacks(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr("src.adb_service.resolve_adb_binary", lambda: "/opt/homebrew/bin/adb")

    def fake_run(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        joined = " ".join(cmd)
        if "devices -l" in joined:
            return _cp("List of devices attached\nSER2\tdevice model:SM_S911B transport_id:2\n")
        if "su -c id" in joined:
            return _cp("", "su: not found", returncode=1)
        if "command -v su" in joined:
            return _cp("")
        if "query-activities" in joined:
            return _cp("    packageName=com.sec.android.app.launcher\n")
        if "getprop ro.product.manufacturer" in joined:
            return _cp(
                _hardware_output(
                    manufacturer="samsung",
                    model="SM-S911B",
                    sdk="33",
                    semc_product_name="",
                    marketname="Galaxy S23",
                    device_name="null",
                )
            )
        return _cp("")

    monkeypatch.setattr(subprocess, "run", fake_run)
    svc = AdbDeviceService(rules_path=RULES_PATH, data_dir=tmp_path / "data", log_dir=tmp_path / "logs")
    report = svc.probe_device()

    assert report.hardware_profile is not None
    assert report.hardware_profile.device_name == ""
    assert report.hardware_profile.market_name == "Galaxy S23"
    assert report.hardware_profile.display_name == "Samsung Galaxy S23 (SM-S911B)"
    assert report.device is not None
    assert report.device.display_name == "Samsung Galaxy S23 (SM-S911B)"


def test_scan_packages_diffs_active_disabled_uninstalled_and_locks_launcher(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr("src.adb_service.resolve_adb_binary", lambda: "/opt/homebrew/bin/adb")

    def fake_run(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        joined = " ".join(cmd)
        if "devices -l" in joined:
            return _cp("List of devices attached\nSER1\tdevice model:SO-03K transport_id:1\n")
        if "su -c id" in joined:
            return _cp("", "su: not found", returncode=1)
        if "command -v su" in joined:
            return _cp("")
        if "query-activities" in joined:
            return _cp("    packageName=com.sonymobile.home\n    packageName=bitpit.launcher\n")
        if "getprop ro.product.manufacturer" in joined:
            return _cp(_hardware_output())
        if "pm list packages -s -u -f" in joined:
            return _cp(
                "\n".join(
                    [
                        "package:/system/framework/framework-res.apk=android",
                        "package:/system/priv-app/Home/Home.apk=com.sonymobile.home",
                        "package:/oem/priv-app/Docomo/Docomo.apk=com.nttdocomo.android.store",
                        "package:/system/app/Sidesense/Sidesense.apk=com.sonymobile.sidesense",
                    ]
                )
            )
        if "pm list packages -s" in joined:
            return _cp(
                "\n".join(
                    [
                        "package:android",
                        "package:com.sonymobile.home",
                        "package:com.sonymobile.sidesense",
                    ]
                )
            )
        if "pm list packages -d" in joined:
            return _cp("package:com.sonymobile.sidesense\n")
        return _cp("")

    monkeypatch.setattr(subprocess, "run", fake_run)
    svc = AdbDeviceService(rules_path=RULES_PATH, data_dir=tmp_path / "data", log_dir=tmp_path / "logs")
    result = svc.scan_packages(save_snapshot=True)

    assert result["mode"] == "non_root_user0"
    assert result["total_count"] == 4
    by_pkg = {item["package_name"]: item for item in result["packages"]}

    assert by_pkg["android"]["locked"] is True
    # Non-root Android 10 keeps launcher locked even when bitpit.launcher is installed
    assert by_pkg["com.sonymobile.home"]["locked"] is True
    assert by_pkg["com.sonymobile.sidesense"]["status"] == "disabled"
    assert by_pkg["com.nttdocomo.android.store"]["status"] == "uninstalled_user0"
    assert by_pkg["com.nttdocomo.android.store"]["category"] == "carrier_oem"
    assert (tmp_path / "data" / "latest_inventory.json").exists()


def test_execute_action_guardrails_and_rollback(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr("src.adb_service.resolve_adb_binary", lambda: "/opt/homebrew/bin/adb")
    executed_cmds: list[str] = []

    def fake_run(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        joined = " ".join(cmd)
        if "devices -l" in joined:
            return _cp("List of devices attached\nSER1\tdevice model:H8216 transport_id:1\n")
        if "su -c id" in joined:
            return _cp("uid=0(root) gid=0(root)")
        if "test -d /data/adb/modules" in joined:
            return _cp("NO_MODULES")
        if "query-activities" in joined:
            return _cp("    packageName=com.sonymobile.home\n")
        if "getprop ro.product.manufacturer" in joined:
            return _cp(_hardware_output())
        if "pm list packages -s -u -f" in joined:
            return _cp(
                "package:/system/framework/framework-res.apk=android\n"
                "package:/system/app/Sidesense/Sidesense.apk=com.sonymobile.sidesense\n"
            )
        if "pm list packages -s" in joined:
            return _cp("package:android\npackage:com.sonymobile.sidesense\n")
        if "pm list packages -d" in joined:
            return _cp("")
        executed_cmds.append(joined)
        return _cp("Success")

    monkeypatch.setattr(subprocess, "run", fake_run)
    svc = AdbDeviceService(rules_path=RULES_PATH, data_dir=tmp_path / "data", log_dir=tmp_path / "logs")

    # Dry-run blocks protected core and previews safe package
    dry = svc.execute_package_action(["android", "com.sonymobile.sidesense"], action="disable", dry_run=True)
    assert dry[0]["status"] == "blocked"
    assert dry[1]["status"] == "dry_run_ok"
    assert executed_cmds == []

    # Apply executes and writes audit log
    applied = svc.execute_package_action(["com.sonymobile.sidesense"], action="disable", dry_run=False)
    assert applied[0]["status"] == "success"
    assert any("pm disable com.sonymobile.sidesense" in c for c in executed_cmds)

    history = json.loads((tmp_path / "logs" / "audit_history_SER1.json").read_text(encoding="utf-8"))
    assert len(history) == 1
    assert history[0]["package_name"] == "com.sonymobile.sidesense"

    # Rollback restores the last affected package
    executed_cmds.clear()
    rb = svc.rollback_last(count=1, dry_run=False)
    assert rb[0]["action"] == "restore"
    assert rb[0]["status"] == "success"
    assert any("cmd package install-existing com.sonymobile.sidesense" in c for c in executed_cmds)
    assert any("pm enable com.sonymobile.sidesense" in c for c in executed_cmds)


def test_non_root_blocks_root_only_action(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr("src.adb_service.resolve_adb_binary", lambda: "/opt/homebrew/bin/adb")

    def fake_run(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        joined = " ".join(cmd)
        if "devices -l" in joined:
            return _cp("List of devices attached\nSER1\tdevice model:H8216 transport_id:1\n")
        if "su -c id" in joined:
            return _cp("", "su: not found", returncode=1)
        if "command -v su" in joined:
            return _cp("")
        if "query-activities" in joined:
            return _cp("    packageName=com.sonymobile.home\n")
        if "getprop ro.product.manufacturer" in joined:
            return _cp(_hardware_output())
        return _cp("")

    monkeypatch.setattr(subprocess, "run", fake_run)
    svc = AdbDeviceService(rules_path=RULES_PATH, data_dir=tmp_path / "data", log_dir=tmp_path / "logs")

    with pytest.raises(PermissionError, match="non_root_user0"):
        svc.execute_package_action(["com.sonymobile.sidesense"], action="disable", dry_run=False)


def test_adb_error_raises_on_nonzero_exit(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr("src.adb_service.resolve_adb_binary", lambda: "/opt/homebrew/bin/adb")
    monkeypatch.setattr(subprocess, "run", MagicMock(return_value=_cp("", "daemon failure", returncode=1)))

    svc = AdbDeviceService(rules_path=RULES_PATH, data_dir=tmp_path / "data", log_dir=tmp_path / "logs")
    with pytest.raises(AdbDeviceError, match="daemon failure"):
        svc.list_devices()


def test_audit_history_per_serial_and_unlimited_records(tmp_path: Path) -> None:
    svc = AdbDeviceService(rules_path=RULES_PATH, data_dir=tmp_path / "data", log_dir=tmp_path / "logs")

    # Write 550 records (> previous 100/500 caps) for SER1 and 2 records for TCP serial
    for idx in range(550):
        svc._append_audit_log(
            {
                "timestamp": f"2026-12-04T11:00:{idx:04d}+00:00",
                "serial": "SER1",
                "mode": "non_root_user0",
                "package_name": f"com.example.pkg{idx}",
                "action": "uninstall_user0",
                "status": "success",
                "detail": "Success",
            }
        )
    svc._append_audit_log(
        {
            "timestamp": "2026-12-04T12:00:01+00:00",
            "serial": "192.168.1.10:5555",
            "mode": "non_root_user0",
            "package_name": "com.example.wifi",
            "action": "uninstall_user0",
            "status": "success",
            "detail": "Success",
        }
    )

    ser1_file = tmp_path / "logs" / "audit_history_SER1.json"
    wifi_file = tmp_path / "logs" / "audit_history_192.168.1.10_5555.json"
    assert ser1_file.exists()
    assert wifi_file.exists()

    ser1_history = svc.get_audit_history(serial="SER1")
    assert len(ser1_history) == 550
    assert ser1_history[0]["package_name"] == "com.example.pkg549"
    assert ser1_history[-1]["package_name"] == "com.example.pkg0"

    all_history = svc.get_audit_history()
    assert len(all_history) == 551
    assert all_history[0]["serial"] == "192.168.1.10:5555"

    limited = svc.get_audit_history(limit=5, serial="SER1")
    assert len(limited) == 5
