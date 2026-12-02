"""Unit tests for the device decision and advisory engine."""

from __future__ import annotations

from src.device_advisor import evaluate_device
from src.models import HardwareProfile, RootStatus


def _make_profile(
    manufacturer: str = "Sony",
    model: str = "SO-03K",
    android_version: str = "10",
    sdk_int: int = 29,
    ram_total_mb: int = 3740,
    is_ab: bool = True,
    is_dynamic: bool = False,
    has_oem: bool = True,
) -> HardwareProfile:
    return HardwareProfile(
        manufacturer=manufacturer,
        brand=manufacturer,
        model=model,
        device="akari",
        android_version=android_version,
        sdk_int=sdk_int,
        build_id="52.1.B.0.266",
        build_tags="release-keys",
        abi="arm64-v8a",
        ram_total_mb=ram_total_mb,
        ram_available_mb=1450,
        data_free_mb=24000,
        is_ab_partition=is_ab,
        is_dynamic_partitions=is_dynamic,
        has_oem_partition=has_oem,
        launchers=["com.sonymobile.home"],
    )


def test_sony_xz2_rooted_direct_mode() -> None:
    root = RootStatus(rooted=True, su_binary_found=True, root_type_hint="su_direct", detail="uid=0(root)")
    caps, advisories = evaluate_device("device", root, _make_profile())

    assert caps.mode == "root_direct"
    assert caps.recommended_action == "disable"
    assert "disable" in caps.allowed_actions
    assert caps.can_clear_system_app_data is True

    codes = {a.code for a in advisories}
    assert "ROOT_DIRECT_ACTIVE" in codes
    assert "AB_OR_DYNAMIC_PARTITIONS" in codes
    assert "OEM_PARTITION_PRESENT" in codes
    assert "QUICKSTEP_RECENTS_ROOT_CAUTION" in codes
    assert "LOW_RAM_PROFILE" in codes
    assert "NON_SONY_RULES_SCOPE" not in codes


def test_sony_xz2_non_root_fallback_and_lock_advisory() -> None:
    root = RootStatus(rooted=False, su_binary_found=False, root_type_hint="none", detail="su not found")
    caps, advisories = evaluate_device("device", root, _make_profile())

    assert caps.mode == "non_root_user0"
    assert caps.allowed_actions == ["disable_user0", "uninstall_user0", "restore"]
    assert caps.recommended_action == "uninstall_user0"
    assert caps.can_clear_system_app_data is False

    codes = {a.code for a in advisories}
    assert "NON_ROOT_USER0_MODE" in codes
    assert "QUICKSTEP_NON_ROOT_LOCKED" in codes


def test_non_sony_device_adds_scope_warning() -> None:
    root = RootStatus(rooted=False, su_binary_found=False, root_type_hint="none", detail="su not found")
    profile = _make_profile(
        manufacturer="Samsung",
        model="SM-S911B",
        android_version="13",
        sdk_int=33,
        ram_total_mb=8192,
        is_ab=False,
        is_dynamic=True,
        has_oem=False,
    )
    caps, advisories = evaluate_device("device", root, profile)

    assert caps.mode == "non_root_user0"
    codes = {a.code for a in advisories}
    assert "NON_SONY_RULES_SCOPE" in codes
    assert "AB_OR_DYNAMIC_PARTITIONS" in codes
    assert "LOW_RAM_PROFILE" not in codes
    assert "OEM_PARTITION_PRESENT" not in codes


def test_rooted_with_magisk_module_dir_warns_but_allows_root_direct() -> None:
    root = RootStatus(
        rooted=True,
        su_binary_found=True,
        root_type_hint="magisk_or_ksu_env",
        detail="uid=0(root)",
    )
    caps, advisories = evaluate_device("device", root, _make_profile())

    assert caps.mode == "root_direct"
    codes = {a.code for a in advisories}
    assert "MODULE_ENV_DETECTED" in codes


def test_usb_blocked_states() -> None:
    root = RootStatus(rooted=False, su_binary_found=False, root_type_hint="none", detail="not ready")
    for state, expected_code in (
        ("no_device", "NO_DEVICE"),
        ("unauthorized", "USB_UNAUTHORIZED"),
        ("offline", "USB_OFFLINE"),
        ("multiple_devices", "MULTIPLE_DEVICES"),
    ):
        caps, advisories = evaluate_device(state, root, None)
        assert caps.mode == "blocked"
        assert caps.allowed_actions == []
        assert advisories[0].code == expected_code
