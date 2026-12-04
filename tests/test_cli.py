"""Tests for the JSON CLI entrypoint (`src.cli`)."""

from __future__ import annotations

import json
from unittest.mock import MagicMock

import pytest

from src import cli
from src.adb_service import AdbNotFoundError
from src.models import (
    AdvisoryItem,
    DeviceSummary,
    ExecutionCapabilities,
    HardwareProfile,
    ProbeReport,
    RootStatus,
)


def _sample_probe() -> ProbeReport:
    return ProbeReport(
        connected=True,
        connection_state="device",
        device=DeviceSummary(serial="SER1", state="device", model="H8216", manufacturer="Sony"),
        root_status=RootStatus(rooted=True, su_binary_found=True, root_type_hint="su_direct", detail="uid=0(root)"),
        hardware_profile=HardwareProfile(
            manufacturer="Sony",
            brand="Sony",
            model="H8216",
            device="akari",
            android_version="10",
            sdk_int=29,
            build_id="52.1.A.3.49",
            build_tags="release-keys",
            abi="arm64-v8a",
            ram_total_mb=3740,
            ram_available_mb=1500,
            data_free_mb=22000,
            is_ab_partition=True,
            is_dynamic_partitions=False,
            has_oem_partition=True,
            launchers=["com.sonymobile.home"],
        ),
        capabilities=ExecutionCapabilities(
            mode="root_direct",
            allowed_actions=["disable", "uninstall_user0", "restore"],
            recommended_action="disable",
            can_modify_global_settings=True,
            can_clear_system_app_data=True,
        ),
        advisories=[
            AdvisoryItem(
                level="info",
                code="ROOT_DIRECT_ACTIVE",
                title="Root active",
                detail="ok",
                tradeoff="none",
            )
        ],
    )


def test_cli_probe_outputs_valid_json(capsys: pytest.CaptureFixture[str]) -> None:
    mock_svc = MagicMock()
    mock_svc.probe_device.return_value = _sample_probe()

    exit_code = cli.main(["probe"], service=mock_svc)
    assert exit_code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["connected"] is True
    assert payload["capabilities"]["mode"] == "root_direct"
    assert payload["hardware_profile"]["model"] == "H8216"


def test_cli_action_defaults_to_dry_run(capsys: pytest.CaptureFixture[str]) -> None:
    mock_svc = MagicMock()
    mock_svc.execute_package_action.return_value = [
        {"package_name": "com.sonymobile.sidesense", "status": "dry_run_ok"}
    ]

    exit_code = cli.main(
        ["action", "--action", "disable", "--packages", "com.sonymobile.sidesense"],
        service=mock_svc,
    )
    assert exit_code == 0
    mock_svc.execute_package_action.assert_called_once_with(
        packages=["com.sonymobile.sidesense"],
        action="disable",
        dry_run=True,
        serial=None,
    )
    payload = json.loads(capsys.readouterr().out)
    assert payload["dry_run"] is True


def test_cli_action_apply_flag_disables_dry_run(capsys: pytest.CaptureFixture[str]) -> None:
    mock_svc = MagicMock()
    mock_svc.execute_package_action.return_value = [
        {"package_name": "com.sonymobile.sidesense", "status": "success"}
    ]

    exit_code = cli.main(
        ["action", "--action", "disable", "--packages", "com.sonymobile.sidesense", "--apply"],
        service=mock_svc,
    )
    assert exit_code == 0
    mock_svc.execute_package_action.assert_called_once_with(
        packages=["com.sonymobile.sidesense"],
        action="disable",
        dry_run=False,
        serial=None,
    )
    payload = json.loads(capsys.readouterr().out)
    assert payload["dry_run"] is False


def test_cli_returns_nonzero_json_error_when_adb_missing(capsys: pytest.CaptureFixture[str]) -> None:
    mock_svc = MagicMock()
    mock_svc.probe_device.side_effect = AdbNotFoundError("adb missing")

    exit_code = cli.main(["probe"], service=mock_svc)
    assert exit_code == 1
    err = json.loads(capsys.readouterr().err)
    assert err["error"] == "AdbNotFoundError"
    assert "adb missing" in err["detail"]


def test_cli_history_defaults_to_unlimited_and_supports_serial(capsys: pytest.CaptureFixture[str]) -> None:
    mock_svc = MagicMock()
    mock_svc.get_audit_history.return_value = [{"serial": "SER1", "package_name": "com.example.app"}]

    exit_code = cli.main(["history", "--serial", "SER1"], service=mock_svc)
    assert exit_code == 0
    mock_svc.get_audit_history.assert_called_once_with(limit=None, serial="SER1")
    payload = json.loads(capsys.readouterr().out)
    assert payload["history"][0]["serial"] == "SER1"
