# cleanYourAndroidPhone

Công cụ hỗ trợ kiểm tra, phân loại và dọn dẹp ứng dụng hệ thống Android qua **ADB (USB Debugging)** theo kiến trúc **Antigravity Chat-First + Python CLI** (không cần cài thư viện bên thứ ba ở runtime).

Dự án được tối ưu cho **Sony Xperia XZ2 (ROM Stock Android 9/10, đã root qua `su` không dùng Magisk)**, đồng thời tự động dò trạng thái root và cấu hình thực tế của **mọi máy Android** khi cắm cáp để chọn chế độ xử lý phù hợp (`root_direct` hoặc `non_root_user0`) và đưa ra các cân nhắc an toàn trước khi thao tác.

---

## Yêu cầu & Chuẩn bị

1. **Trên máy tính (macOS / Linux):**
   - Python 3.10+
   - `adb` (Android SDK Platform-Tools). Kiểm tra nhanh (và tự cài qua Homebrew nếu thiếu) bằng:
     ```bash
     ./scripts/check_env.sh
     ```
2. **Trên điện thoại Android:**
   - Bật **Developer Options -> USB Debugging** rồi cắm cáp USB.
   - Bấm **Allow** khi điện thoại hiện hộp thoại xác nhận **Allow USB debugging**.
   - Nếu máy đã root, bấm cấp quyền khi trình quản lý root hỏi quyền cho `ADB Shell`.

---

## 2 Cách chạy

### Cách 1: Chạy trực tiếp qua Antigravity Chat (Khuyên dùng)

Mở thư mục `cleanYourAndroidPhone` trong **Antigravity** và trò chuyện tự nhiên. Agent sẽ tự kích hoạt runbook tại `.agents/skills/clean-android-device/SKILL.md` cùng các quy tắc an toàn trong `GEMINI.md` để gọi `python3 -m src.cli` giúp bạn:

1. **Kiểm tra máy & nhận cân nhắc:**
   - Nhắn: *"Kiểm tra máy đang cắm đi"*
   - Antigravity chạy `probe`, báo rõ tên máy thân thiện (`display_name`, ví dụ `Sony Xperia XZ2 (SO-03K)`), trạng thái Root / Non-root, chế độ được chọn (`root_direct` hay `non_root_user0`), thông số RAM / Android / phân vùng (A/B, Dynamic, `/oem`) và các rủi ro cần cân nhắc.
2. **Quét & phân loại gói hệ thống:**
   - Nhắn: *"Quét các gói trên máy rồi gợi ý giúp tui"*
   - Antigravity chạy `scan --snapshot` (lưu `data/latest_inventory.json`), đọc các gói chưa phân loại (`other_system`) và gợi ý bổ sung mô tả vào `rules/packages_rules.json`.
3. **Xem trước & dọn dẹp an toàn:**
   - Antigravity luôn chạy `--dry-run` trước để bạn rà soát danh sách gói + lệnh dự kiến, chỉ chạy `--apply` sau khi bạn xác nhận trong chat.
4. **Xử lý sự cố & khôi phục:**
   - Nhắn: *"Khôi phục lại app vừa gỡ"* hoặc gửi lỗi phát sinh để agent tra `logs/audit_history.json` và chạy `rollback`.

#### Khi dùng Cách 1 và muốn cài thêm app
- **App phổ thông (ví dụ Niagara Launcher):** Cài trực tiếp từ Google Play trên điện thoại, sau đó nhắn Antigravity chạy kiểm tra lại (`probe`) để tool nhận diện launcher mới.
- **Có sẵn file `.apk` trên máy:** Gửi đường dẫn file `.apk` trong chat và yêu cầu cài qua `adb install -r <duong_dan.apk>` (hoặc `adb install-multiple` cho split APK).
- **App mã nguồn mở (ví dụ Lawnchair trên GitHub Releases):** Nhờ Antigravity tìm đúng bản phát hành chính thức, xác nhận nguồn trước khi tải và cài qua `adb install`.

---

### Cách 2: Chạy trực tiếp bằng CLI trong Terminal

Chạy tại thư mục gốc của dự án (dùng trực tiếp `python3`, không cần kích hoạt `.venv`):

```bash
# 1. Liệt kê thiết bị đang kết nối qua ADB
python3 -m src.cli devices

# 2. Đọc tên máy, trạng thái root, cấu hình phần cứng & danh sách cân nhắc
python3 -m src.cli probe
# Nếu cắm nhiều máy cùng lúc, chỉ định serial:
python3 -m src.cli probe --serial <SERIAL>

# 3. Quét toàn bộ gói hệ thống và lưu snapshot (data/latest_inventory.json)
python3 -m src.cli scan --snapshot
# Lọc theo nhóm, trạng thái hoặc từ khóa:
python3 -m src.cli scan --category sony_bloat --status active --q weather

# 4. Chạy thử trước (--dry-run là mặc định, chưa thay đổi gì trên máy)
python3 -m src.cli action --action disable --packages com.sonymobile.sidesense --dry-run
# Với máy chưa root, dùng uninstall_user0 hoặc disable_user0:
python3 -m src.cli action --action uninstall_user0 --packages com.sonymobile.sidesense --dry-run

# 5. Thực thi thật sau khi đã kiểm tra kỹ kết quả dry-run
python3 -m src.cli action --action disable --packages com.sonymobile.sidesense --apply

# 6. Xem hoặc chỉnh tốc độ animation UI (0.0, 0.5, 1.0)
python3 -m src.cli ui-scale
python3 -m src.cli ui-scale --scale 0.5

# 7. Xem lịch sử thao tác và khôi phục
python3 -m src.cli history --limit 20
python3 -m src.cli rollback --last 1 --apply
python3 -m src.cli rollback --packages com.sonymobile.sidesense --apply
```

---

## Cơ chế an toàn cốt lõi

- **Không sửa phân vùng hệ thống vật lý:** Không mount `/system`, `/product`, `/oem` ở chế độ read-write và không chạy `rm -rf`, bảo toàn `dm-verity` / AVB.
- **Không tạo Magisk module:** Dù phát hiện `/data/adb/modules`, tool vẫn dùng `root_direct` (`am force-stop`, `pm clear`, `pm disable`, fallback `pm uninstall --user 0` cho `/oem`) kèm cảnh báo ngữ cảnh.
- **Khóa cứng gói lõi (`protected_core`):** Luôn chặn tác động lên các gói hệ thống thiết yếu (`android`, `com.android.systemui`, `com.android.settings`, `com.android.phone`, camera/color/DRM của Sony, Qualcomm...).
- **Bảo vệ Quickstep / Recents UI (Android 9+):** Tự khóa launcher gốc ở chế độ chưa root để không làm hỏng màn hình đa nhiệm Recents.
- **Audit Log & Rollback:** Mọi thao tác thực thi đều được ghi vào `logs/audit_history.json` để khôi phục nhanh.

---

## Kiểm thử tự động

Cài `pytest` vào `.venv` và chạy toàn bộ unit test:

```bash
./scripts/check_env.sh --setup-venv
.venv/bin/pytest -v
```

---

## Tài liệu liên quan

- [GEMINI.md](./GEMINI.md) — Ngữ cảnh và quy tắc an toàn cho Antigravity.
- [.agents/skills/clean-android-device/SKILL.md](./.agents/skills/clean-android-device/SKILL.md) — Runbook thao tác qua chat.
- [rules/packages_rules.json](./rules/packages_rules.json) — Tập luật phân loại gói ứng dụng.
- [docs/implementation_plan.md](./docs/implementation_plan.md) — Kiến trúc và kế hoạch triển khai chi tiết.
