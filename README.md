# cleanYourAndroidPhone

Công cụ hỗ trợ kiểm tra, phân loại và dọn dẹp ứng dụng hệ thống Android qua **ADB (USB Debugging)** theo kiến trúc **AI Chat-First + Python CLI** (không cần cài thư viện bên thứ ba ở runtime).

Khi cắm bất kỳ **thiết bị Android** nào qua USB Debugging, công cụ tự động dò trạng thái root (`root_direct` hoặc `non_root_user0`) cùng cấu hình phần cứng/phân vùng thực tế để chọn chế độ xử lý phù hợp và đưa ra các cân nhắc an toàn trước khi thao tác.

> **Read in:** **Tiếng Việt** | [English](./README.en.md) *(automatically translated by AI)*

---

## Mục lục

- [Yêu cầu & Chuẩn bị](#yêu-cầu--chuẩn-bị)
- [2 Cách chạy](#2-cách-chạy)
  - [Cách 1: Chạy trực tiếp qua AI Chat-First (Khuyên dùng)](#cách-1-chạy-trực-tiếp-qua-ai-chat-first-khuyên-dùng)
  - [Cách 2: Chạy trực tiếp bằng CLI trong Terminal](#cách-2-chạy-trực-tiếp-bằng-cli-trong-terminal)
- [Cơ chế an toàn cốt lõi](#cơ-chế-an-toàn-cốt-lõi)
- [Kiểm thử tự động](#kiểm-thử-tự-động)
- [Tài liệu liên quan](#tài-liệu-liên-quan)

---

## Yêu cầu & Chuẩn bị

1. **Trên máy tính (macOS / Linux):**
   - Python 3.10+
   - `adb` (Android SDK Platform-Tools). Kiểm tra nhanh (và tự cài qua Homebrew nếu thiếu) bằng:
     ```bash
     ./scripts/check_env.sh
     ```
2. **Trên điện thoại Android:**
   - **Bật Developer Options:** Vào **Settings -> About phone** (Giới thiệu điện thoại), chạm **7 lần** vào **Build number** (Số bản dựng) cho đến khi hiện thông báo đã bật chế độ nhà phát triển *(một số hãng đặt trong **Software information**, hoặc chạm vào **MIUI/OS version** trên Xiaomi)*.
   - **Bật USB Debugging:** Vào **Settings -> System -> Developer options** (hoặc **Settings -> Developer options / Additional settings**), bật **USB debugging** rồi cắm cáp USB vào máy tính.
   - Bấm **Allow** khi điện thoại hiện hộp thoại xác nhận **Allow USB debugging** (nên chọn *Always allow from this computer* nếu là máy cá nhân).
   - Nếu máy đã root, bấm cấp quyền khi trình quản lý root hỏi quyền cho `ADB Shell`.

---

## 2 Cách chạy

### Cách 1: Chạy trực tiếp qua AI Chat-First (Khuyên dùng)

Mở thư mục `cleanYourAndroidPhone` bằng **bất kỳ AI coding client / chat agent nào** hỗ trợ đọc context workspace và chạy terminal (như Claude Code, Cursor, Codex, Gemini CLI, Antigravity...). Hướng dẫn AI Agent đọc bộ quy tắc tại `GEMINI.md` cùng runbook `.agents/skills/clean-android-device/SKILL.md`, sau đó trò chuyện tự nhiên để agent gọi `python3 -m src.cli` giúp bạn:

1. **Kiểm tra máy & nhận cân nhắc:**
   - Nhắn: *"Kiểm tra máy đang cắm đi"*
   - AI Agent chạy `probe`, báo rõ tên máy thân thiện (`display_name`), trạng thái Root / Non-root, chế độ được chọn (`root_direct` hay `non_root_user0`), thông số RAM / Android / phân vùng (A/B, Dynamic, `/oem`) và các rủi ro cần cân nhắc.
2. **Quét & phân loại gói hệ thống:**
   - Nhắn: *"Quét các gói trên máy rồi gợi ý giúp tui"*
   - AI Agent chạy `scan --snapshot` (lưu `data/latest_inventory.json`), đọc các gói chưa phân loại (`other_system`) và gợi ý bổ sung mô tả vào `rules/packages_rules.json`.
3. **Xem trước & dọn dẹp an toàn:**
   - AI Agent luôn chạy `--dry-run` trước để bạn rà soát danh sách gói + lệnh dự kiến, chỉ chạy `--apply` sau khi bạn xác nhận trong chat.
4. **Xử lý sự cố & khôi phục:**
   - Nhắn: *"Khôi phục lại app vừa gỡ"* hoặc gửi lỗi phát sinh để agent tra `logs/audit_history_{serial}.json` và chạy `rollback`.

#### Khi dùng Cách 1 và muốn cài thêm app
- **App phổ thông (ví dụ Niagara Launcher):** Cài trực tiếp từ Google Play trên điện thoại, sau đó nhắn AI Agent chạy kiểm tra lại (`probe`) để tool nhận diện launcher mới.
- **Có sẵn file `.apk` trên máy:** Gửi đường dẫn file `.apk` trong chat và yêu cầu cài qua `adb install -r <duong_dan.apk>` (hoặc `adb install-multiple` cho split APK).
- **App mã nguồn mở (ví dụ Lawnchair trên GitHub Releases):** Nhờ AI Agent tìm đúng bản phát hành chính thức, xác nhận nguồn trước khi tải và cài qua `adb install`.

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
python3 -m src.cli scan --category google_optional --status active --q videos

# 4. Chạy thử trước (--dry-run là mặc định, chưa thay đổi gì trên máy)
python3 -m src.cli action --action disable --packages com.google.android.videos --dry-run
# Với máy chưa root, dùng uninstall_user0 hoặc disable_user0:
python3 -m src.cli action --action uninstall_user0 --packages com.google.android.videos --dry-run

# 5. Thực thi thật sau khi đã kiểm tra kỹ kết quả dry-run
python3 -m src.cli action --action disable --packages com.google.android.videos --apply

# 6. Xem hoặc chỉnh tốc độ animation UI (0.0, 0.5, 1.0)
python3 -m src.cli ui-scale
python3 -m src.cli ui-scale --scale 0.5

# 7. Xem lịch sử thao tác (không giới hạn số bản ghi) và khôi phục
python3 -m src.cli history
python3 -m src.cli history --serial <SERIAL> --limit 20
python3 -m src.cli rollback --last 1 --apply
python3 -m src.cli rollback --packages com.google.android.videos --apply
```

---

## Cơ chế an toàn cốt lõi

- **Không sửa phân vùng hệ thống vật lý:** Không mount `/system`, `/product`, `/oem` ở chế độ read-write và không chạy `rm -rf`, bảo toàn `dm-verity` / AVB.
- **Không tạo Magisk module:** Dù phát hiện `/data/adb/modules`, tool vẫn dùng `root_direct` (`am force-stop`, `pm clear`, `pm disable`, fallback `pm uninstall --user 0` cho `/oem`) kèm cảnh báo ngữ cảnh.
- **Khóa cứng gói lõi (`protected_core`):** Luôn chặn tác động lên các gói hệ thống thiết yếu (`android`, `com.android.systemui`, `com.android.settings`, `com.android.phone`, camera/color/DRM theo hãng, Qualcomm...).
- **Bảo vệ Quickstep / Recents UI (Android 9+):** Tự khóa launcher gốc ở chế độ chưa root để không làm hỏng màn hình đa nhiệm Recents.
- **Audit Log & Rollback:** Mọi thao tác thực thi đều được ghi vào `logs/audit_history_{serial}.json` (không giới hạn số bản ghi) để khôi phục nhanh theo từng máy.

---

## Kiểm thử tự động

Cài `pytest` vào `.venv` và chạy toàn bộ unit test:

```bash
./scripts/check_env.sh --setup-venv
.venv/bin/pytest -v
```

---

## Tài liệu liên quan

- [GEMINI.md](./GEMINI.md) — Ngữ cảnh và quy tắc an toàn cho AI Agent (AI Chat-First).
- [.agents/skills/clean-android-device/SKILL.md](./.agents/skills/clean-android-device/SKILL.md) — Runbook thao tác qua chat.
- [rules/packages_rules.json](./rules/packages_rules.json) — Tập luật phân loại gói ứng dụng.
- [docs/implementation_plan.md](./docs/implementation_plan.md) — Kiến trúc và kế hoạch triển khai chi tiết.
- [CONTRIBUTING.md](./CONTRIBUTING.md) — Hướng dẫn đóng góp, chuẩn code và cách bổ sung rule.
- [CODE_OF_CONDUCT.md](./CODE_OF_CONDUCT.md) — Quy tắc ứng xử cộng đồng.
- [ROADMAP.md](./ROADMAP.md) — Hiện trạng và lộ trình phát triển dự án.
