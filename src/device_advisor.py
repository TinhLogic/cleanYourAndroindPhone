"""Decision and advisory engine that evaluates device root status and hardware profile."""

from __future__ import annotations

from src.models import AdvisoryItem, ExecutionCapabilities, HardwareProfile, RootStatus


def evaluate_device(
    connection_state: str,
    root_status: RootStatus,
    profile: HardwareProfile | None,
) -> tuple[ExecutionCapabilities, list[AdvisoryItem]]:
    """Determine execution mode and user advisories from USB, root, and device configuration."""
    if connection_state != "device":
        return _build_blocked_result(connection_state)

    advisories: list[AdvisoryItem] = []

    if root_status.rooted:
        capabilities = ExecutionCapabilities(
            mode="root_direct",
            allowed_actions=["disable", "uninstall_user0", "restore"],
            recommended_action="disable",
            can_modify_global_settings=True,
            can_clear_system_app_data=True,
        )
        advisories.append(
            AdvisoryItem(
                level="info",
                code="ROOT_DIRECT_ACTIVE",
                title="Đã có quyền Root — kích hoạt chế độ root_direct",
                detail=(
                    "Thiết bị cấp quyền su qua ADB. Có thể dùng am force-stop + pm clear + "
                    "pm disable toàn hệ thống để chặn triệt để service và BroadcastReceiver chạy ngầm."
                ),
                tradeoff=(
                    "File APK gốc vẫn nằm trên phân vùng hệ thống (không làm tăng dung lượng trống), "
                    "đổi lại khôi phục ngay lập tức bằng pm enable mà không cần reboot."
                ),
            )
        )
        if root_status.root_type_hint == "magisk_or_ksu_env":
            advisories.append(
                AdvisoryItem(
                    level="warn",
                    code="MODULE_ENV_DETECTED",
                    title="Phát hiện môi trường module (/data/adb/modules)",
                    detail=(
                        "Máy có thư mục module của Magisk/KernelSU. Tool vẫn chạy chế độ root_direct "
                        "(pm disable trực tiếp, không tạo file .replace hay module mới) để linh hoạt khi test nhiều máy."
                    ),
                    tradeoff=(
                        "Tác dụng ngay không cần khởi động lại máy và tránh xung đột module, "
                        "nhưng sẽ không ẩn APK vật lý ở tầng systemless overlay."
                    ),
                )
            )
    else:
        capabilities = ExecutionCapabilities(
            mode="non_root_user0",
            allowed_actions=["disable_user0", "uninstall_user0", "restore"],
            recommended_action="uninstall_user0",
            can_modify_global_settings=True,
            can_clear_system_app_data=False,
        )
        advisories.append(
            AdvisoryItem(
                level="warn",
                code="NON_ROOT_USER0_MODE",
                title="Máy chưa Root — tự chuyển sang chế độ non_root_user0",
                detail=(
                    f"Không có quyền su ({root_status.detail}). Tool khóa các lệnh cần root "
                    "(pm disable toàn cục, pm clear app hệ thống) và dùng uninstall_user0 / disable_user0."
                ),
                tradeoff=(
                    "An toàn cao và khôi phục được qua cmd package install-existing, nhưng APK gốc vẫn nằm trên "
                    "/system nên không tăng bộ nhớ trống và một số gói hệ thống có thể từ chối disable-user."
                ),
            )
        )

    if profile is not None:
        _append_profile_advisories(advisories, root_status, profile)

    return capabilities, advisories


def _build_blocked_result(connection_state: str) -> tuple[ExecutionCapabilities, list[AdvisoryItem]]:
    blocked = ExecutionCapabilities(
        mode="blocked",
        allowed_actions=[],
        recommended_action="none",
        can_modify_global_settings=False,
        can_clear_system_app_data=False,
    )
    if connection_state == "unauthorized":
        advisory = AdvisoryItem(
            level="critical",
            code="USB_UNAUTHORIZED",
            title="Thiết bị chưa cấp quyền USB Debugging (unauthorized)",
            detail=(
                "Cáp USB đã nhận nhưng điện thoại chưa bấm xác nhận RSA fingerprint từ máy tính này."
            ),
            tradeoff="Mở khóa màn hình điện thoại, chọn Always allow from this computer rồi bấm Allow.",
        )
    elif connection_state == "offline":
        advisory = AdvisoryItem(
            level="critical",
            code="USB_OFFLINE",
            title="Thiết bị đang ở trạng thái offline",
            detail="ADB chưa giao tiếp được với daemon adbd trên điện thoại.",
            tradeoff="Rút cắm lại cáp USB hoặc tắt/bật lại USB Debugging trong Developer Options.",
        )
    elif connection_state == "multiple_devices":
        advisory = AdvisoryItem(
            level="critical",
            code="MULTIPLE_DEVICES",
            title="Phát hiện nhiều thiết bị ADB cùng lúc",
            detail="Có hơn một thiết bị hoặc emulator đang kết nối vào ADB server.",
            tradeoff="Chạy `python3 -m src.cli devices` để lấy serial rồi truyền `--serial <serial>`.",
        )
    else:
        advisory = AdvisoryItem(
            level="critical",
            code="NO_DEVICE",
            title="Không tìm thấy thiết bị Android qua USB Debugging",
            detail="ADB server không thấy thiết bị nào đang kết nối.",
            tradeoff="Bật Developer Options -> USB Debugging trên điện thoại và kiểm tra lại cáp dữ liệu.",
        )
    return blocked, [advisory]


def _append_profile_advisories(
    advisories: list[AdvisoryItem],
    root_status: RootStatus,
    profile: HardwareProfile,
) -> None:
    if profile.is_ab_partition or profile.is_dynamic_partitions:
        advisories.append(
            AdvisoryItem(
                level="info",
                code="AB_OR_DYNAMIC_PARTITIONS",
                title="Kiến trúc phân vùng A/B hoặc Dynamic Partitions",
                detail=(
                    f"Phát hiện ab_update={profile.is_ab_partition}, "
                    f"dynamic_partitions={profile.is_dynamic_partitions}."
                ),
                tradeoff=(
                    "Tuyệt đối không mount /system hay /oem read-write để xóa file vật lý; "
                    "giữ nguyên read-only để bảo toàn dm-verity/AVB và khả năng rollback."
                ),
            )
        )

    if profile.has_oem_partition:
        advisories.append(
            AdvisoryItem(
                level="info",
                code="OEM_PARTITION_PRESENT",
                title="Phát hiện phân vùng /oem (đặc thù Sony / nhà mạng)",
                detail="Một số gói trên /oem thường bỏ qua lệnh pm disable ngay cả khi có root.",
                tradeoff="Với các gói nằm ở /oem, ưu tiên fallback sang uninstall_user0 nếu disable không có tác dụng.",
            )
        )

    if profile.sdk_int >= 28:
        if root_status.rooted:
            advisories.append(
                AdvisoryItem(
                    level="warn",
                    code="QUICKSTEP_RECENTS_ROOT_CAUTION",
                    title="Lưu ý Quickstep / Recents UI trên Android 9+",
                    detail=(
                        f"Máy đang chạy Android {profile.android_version} (SDK {profile.sdk_int}). "
                        "Cử chỉ đa nhiệm (Recents) gắn vào launcher hệ thống (ví dụ com.sonymobile.home)."
                    ),
                    tradeoff=(
                        "Nếu cài launcher ngoài (Niagara/Lawnchair) mà chưa nạp Quickstep overlay, "
                        "không nên tắt launcher mặc định nếu muốn giữ vuốt đa nhiệm mượt."
                    ),
                )
            )
        else:
            advisories.append(
                AdvisoryItem(
                    level="warn",
                    code="QUICKSTEP_NON_ROOT_LOCKED",
                    title="Khóa cứng Launcher hệ thống để bảo vệ Recents UI",
                    detail=(
                        f"Trên Android {profile.android_version} chưa root, nếu gỡ launcher mặc định "
                        "sẽ làm hỏng màn hình đa nhiệm Recents."
                    ),
                    tradeoff=(
                        "Bạn vẫn cài và đặt launcher mới làm Home mặc định được, nhưng tool khóa nút gỡ "
                        "launcher gốc chạy ngầm để giữ tính năng Recents."
                    ),
                )
            )

    if profile.manufacturer and profile.manufacturer.strip().lower() != "sony":
        advisories.append(
            AdvisoryItem(
                level="warn",
                code="NON_SONY_RULES_SCOPE",
                title=f"Thiết bị hãng {profile.manufacturer} — bộ rule hiện tối ưu cho Sony Xperia XZ2",
                detail=(
                    "rules/packages_rules.json hiện tập trung vào Sony/nhà mạng Nhật và Google cơ bản; "
                    "nhiều gói đặc thù của hãng khác sẽ rơi vào nhóm other_system."
                ),
                tradeoff=(
                    "Hãy chạy scan để Antigravity phân tích các gói other_system và bổ sung mô tả "
                    "vào rules/packages_rules.json trước khi dọn hàng loạt."
                ),
            )
        )

    if 0 < profile.ram_total_mb <= 4096:
        advisories.append(
            AdvisoryItem(
                level="info",
                code="LOW_RAM_PROFILE",
                title=f"RAM {profile.ram_total_mb} MB — nên ưu tiên dọn service nền",
                detail=(
                    f"RAM khả dụng hiện khoảng {profile.ram_available_mb} MB; "
                    "việc tắt các dịch vụ chạy ngầm không dùng tới sẽ cải thiện độ mượt rõ rệt."
                ),
                tradeoff="Có thể kết hợp giảm animation scale xuống 0.5x bằng lệnh `ui-scale --scale 0.5`.",
            )
        )
