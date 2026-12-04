"""Zero-dependency CLI entrypoint outputting structured JSON for AI Chat-First workflows."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from src.adb_service import AdbDeviceError, AdbDeviceService, AdbNotFoundError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="clean-android",
        description="CLI điều phối ADB (Root & Non-Root) xuất JSON theo kiến trúc AI Chat-First.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("devices", help="Liệt kê thiết bị Android đang kết nối qua ADB.")

    probe_p = sub.add_parser("probe", help="Đọc trạng thái root, cấu hình phần cứng và cân nhắc cho thiết bị.")
    probe_p.add_argument("--serial", default=None, help="ADB serial (bắt buộc nếu cắm nhiều thiết bị).")

    scan_p = sub.add_parser("scan", help="Quét và phân loại gói hệ thống trên thiết bị.")
    scan_p.add_argument("--serial", default=None, help="ADB serial.")
    scan_p.add_argument("--snapshot", action="store_true", help="Lưu snapshot vào data/latest_inventory.json.")
    scan_p.add_argument("--q", default="", help="Lọc theo tên gói, mô tả hoặc đường dẫn APK.")
    scan_p.add_argument("--category", default="all", help="Lọc theo nhóm (vd: sony_bloat, other_system).")
    scan_p.add_argument("--status", default="all", help="Lọc theo trạng thái (active, disabled, uninstalled_user0).")

    act_p = sub.add_parser("action", help="Chạy thử (--dry-run mặc định) hoặc thực thi (--apply) trên danh sách gói.")
    act_p.add_argument(
        "--action",
        required=True,
        choices=["disable", "disable_user0", "uninstall_user0", "restore"],
        help="Hành động cần thực thi.",
    )
    act_p.add_argument("--packages", nargs="+", required=True, help="Danh sách package name.")
    act_mode = act_p.add_mutually_exclusive_group()
    act_mode.add_argument("--dry-run", action="store_true", help="Chỉ xem trước lệnh sẽ chạy (mặc định).")
    act_mode.add_argument("--apply", action="store_true", help="Thực thi thật lên thiết bị.")
    act_p.add_argument("--serial", default=None, help="ADB serial.")

    ui_p = sub.add_parser("ui-scale", help="Đọc hoặc chỉnh tốc độ animation UI (0.0, 0.5, 1.0).")
    ui_p.add_argument("--scale", type=float, choices=[0.0, 0.5, 1.0], default=None, help="Hệ số animation mới.")
    ui_p.add_argument("--serial", default=None, help="ADB serial.")

    hist_p = sub.add_parser("history", help="Xem lịch sử thao tác để kiểm tra hoặc khôi phục.")
    hist_p.add_argument("--limit", type=int, default=None, help="Số bản ghi gần nhất (mặc định trả về toàn bộ).")
    hist_p.add_argument("--serial", default=None, help="Lọc lịch sử theo ADB serial của thiết bị.")

    rb_p = sub.add_parser("rollback", help="Khôi phục các gói đã khóa/gỡ gần nhất hoặc theo danh sách.")
    rb_p.add_argument("--last", type=int, default=1, help="Số gói thành công gần nhất cần khôi phục.")
    rb_p.add_argument("--packages", nargs="*", default=None, help="Danh sách gói chỉ định khôi phục.")
    rb_mode = rb_p.add_mutually_exclusive_group()
    rb_mode.add_argument("--dry-run", action="store_true", help="Xem trước danh sách khôi phục (mặc định).")
    rb_mode.add_argument("--apply", action="store_true", help="Thực thi khôi phục thật.")
    rb_p.add_argument("--serial", default=None, help="ADB serial.")

    return parser


def dispatch(args: argparse.Namespace, service: AdbDeviceService) -> dict[str, Any]:
    if args.command == "devices":
        return {"devices": [d.to_dict() for d in service.list_devices()]}

    if args.command == "probe":
        return service.probe_device(serial=args.serial).to_dict()

    if args.command == "scan":
        return service.scan_packages(
            serial=args.serial,
            save_snapshot=args.snapshot,
            q=args.q,
            category=args.category,
            status=args.status,
        )

    if args.command == "action":
        dry_run = not args.apply
        results = service.execute_package_action(
            packages=args.packages,
            action=args.action,
            dry_run=dry_run,
            serial=args.serial,
        )
        return {"dry_run": dry_run, "results": results}

    if args.command == "ui-scale":
        if args.scale is None:
            return {"animation_scales": service.get_animation_scales(serial=args.serial)}
        return {"animation_scales": service.set_animation_scales(scale=args.scale, serial=args.serial)}

    if args.command == "history":
        return {"history": service.get_audit_history(limit=args.limit, serial=args.serial)}

    if args.command == "rollback":
        dry_run = not args.apply
        results = service.rollback_last(
            count=args.last,
            packages=args.packages or None,
            dry_run=dry_run,
            serial=args.serial,
        )
        return {"dry_run": dry_run, "results": results}

    raise ValueError(f"Unknown command: {args.command}")


def main(argv: list[str] | None = None, service: AdbDeviceService | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    svc = service or AdbDeviceService()
    try:
        payload = dispatch(args, svc)
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0
    except (AdbNotFoundError, AdbDeviceError, ValueError, PermissionError) as exc:
        print(
            json.dumps({"error": type(exc).__name__, "detail": str(exc)}, indent=2, ensure_ascii=False),
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
