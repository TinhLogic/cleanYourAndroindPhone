# cleanYourAndroidPhone

Công cụ hỗ trợ kiểm tra, phân loại và dọn dẹp ứng dụng hệ thống Android qua **ADB (USB Debugging)** theo kiến trúc **AI Chat-First + Python CLI** (không cần cài thư viện bên thứ ba ở runtime).

Khi cắm bất kỳ **thiết bị Android** nào qua USB Debugging, công cụ tự động dò trạng thái root (`root_direct` hoặc `non_root_user0`) cùng cấu hình phần cứng/phân vùng thực tế để chọn chế độ xử lý phù hợp và đưa ra các cân nhắc an toàn trước khi thao tác.

> [English below](#english-version) *(automatically translated by AI)*

---

## Mục lục

- [Yêu cầu & Chuẩn bị](#yêu-cầu--chuẩn-bị)
- [2 Cách chạy](#2-cách-chạy)
  - [Cách 1: Chạy trực tiếp qua AI Chat-First (Khuyên dùng)](#cách-1-chạy-trực-tiếp-qua-ai-chat-first-khuyên-dùng)
  - [Cách 2: Chạy trực tiếp bằng CLI trong Terminal](#cách-2-chạy-trực-tiếp-bằng-cli-trong-terminal)
- [Cơ chế an toàn cốt lõi](#cơ-chế-an-toàn-cốt-lõi)
- [Kiểm thử tự động](#kiểm-thử-tự-động)
- [Tài liệu liên quan](#tài-liệu-liên-quan)
- [English Version](#english-version)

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
- [ROADMAP.md](./ROADMAP.md) — Hiện trạng và lộ trình phát triển dự án.

---

## English Version

> **Note:** This English documentation is automatically translated by AI from the Vietnamese text above.

A tool to inspect, classify, and safely debloat Android system apps over **ADB (USB Debugging)** using an **AI Chat-First + Python CLI** architecture (zero third-party runtime dependencies).

When any **Android device** is connected via USB Debugging, the tool automatically probes root status (`root_direct` or `non_root_user0`) along with the device's hardware/partition profile to select the appropriate execution mode and present safety advisories before making any changes.

### Table of Contents

- [Requirements and Setup](#requirements-and-setup)
- [Two Ways to Run](#two-ways-to-run)
  - [Option 1: Run via AI Chat-First (Recommended)](#option-1-run-via-ai-chat-first-recommended)
  - [Option 2: Run Directly via Terminal CLI](#option-2-run-directly-via-terminal-cli)
- [Core Safety Mechanisms](#core-safety-mechanisms)
- [Automated Tests](#automated-tests)
- [Related Documents](#related-documents)

### Requirements and Setup

1. **On your computer (macOS / Linux):**
   - Python 3.10+
   - `adb` (Android SDK Platform-Tools). Verify (and auto-install via Homebrew if missing) with:
     ```bash
     ./scripts/check_env.sh
     ```
2. **On your Android phone:**
   - **Enable Developer Options:** Open **Settings -> About phone**, tap **Build number** **7 times** until you see the developer mode confirmation *(some vendors place it under **Software information**, or require tapping **MIUI/OS version** on Xiaomi)*.
   - **Enable USB Debugging:** Open **Settings -> System -> Developer options** (or **Settings -> Developer options / Additional settings**), enable **USB debugging**, and connect the USB cable to your computer.
   - Tap **Allow** when the **Allow USB debugging** prompt appears on your phone (check *Always allow from this computer* for personal machines).
   - If your device is rooted, grant superuser access when your root manager prompts for `ADB Shell`.

### Two Ways to Run

#### Option 1: Run via AI Chat-First (Recommended)

Open the `cleanYourAndroidPhone` folder in **any AI coding client / chat agent** that supports workspace context and terminal execution (such as Claude Code, Cursor, Codex, Gemini CLI, Antigravity, etc.). Point the AI Agent to the rules in `GEMINI.md` and the runbook `.agents/skills/clean-android-device/SKILL.md`, then chat naturally so the agent invokes `python3 -m src.cli` for you:

1. **Probe device & review advisories:**
   - Ask: *"Check the connected phone"*
   - The AI Agent runs `probe` and reports the friendly device name (`display_name`), Root / Non-root status, selected mode (`root_direct` or `non_root_user0`), RAM / Android / partition details (A/B, Dynamic, `/oem`), and safety trade-offs.
2. **Scan & classify system packages:**
   - Ask: *"Scan packages on the phone and suggest cleanup candidates"*
   - The AI Agent runs `scan --snapshot` (saved to `data/latest_inventory.json`), inspects unclassified `other_system` packages, and proposes adding descriptions to `rules/packages_rules.json`.
3. **Preview & clean safely:**
   - The AI Agent always runs `--dry-run` first so you can review the affected packages and planned commands, running `--apply` only after your explicit confirmation in chat.
4. **Troubleshoot & rollback:**
   - Ask: *"Restore the app I just removed"* or share any error so the agent checks `logs/audit_history_{serial}.json` and runs `rollback`.

##### Installing extra apps while using Option 1
- **Play Store apps (e.g., Niagara Launcher):** Install directly from Google Play on the phone, then ask the AI Agent to re-run `probe` so the tool detects the new launcher.
- **Local `.apk` files:** Share the `.apk` file path in chat and ask the agent to install it via `adb install -r <path_to_apk>` (or `adb install-multiple` for split APKs).
- **Open-source apps (e.g., Lawnchair on GitHub Releases):** Ask the AI Agent to find the official release, confirm the source before downloading, and install via `adb install`.

#### Option 2: Run Directly via Terminal CLI

Run from the project root directory (uses system `python3` directly, no `.venv` activation required):

```bash
# 1. List connected Android devices over ADB
python3 -m src.cli devices

# 2. Read device name, root status, hardware profile & advisories
python3 -m src.cli probe
# Specify serial when multiple devices are connected:
python3 -m src.cli probe --serial <SERIAL>

# 3. Scan all system packages and save a snapshot (data/latest_inventory.json)
python3 -m src.cli scan --snapshot
# Filter by category, status, or keyword:
python3 -m src.cli scan --category google_optional --status active --q videos

# 4. Preview first (--dry-run is the default; makes no changes on device)
python3 -m src.cli action --action disable --packages com.google.android.videos --dry-run
# For non-rooted devices, use uninstall_user0 or disable_user0:
python3 -m src.cli action --action uninstall_user0 --packages com.google.android.videos --dry-run

# 5. Apply changes after carefully reviewing the dry-run output
python3 -m src.cli action --action disable --packages com.google.android.videos --apply

# 6. View or adjust UI animation scale (0.0, 0.5, 1.0)
python3 -m src.cli ui-scale
python3 -m src.cli ui-scale --scale 0.5

# 7. View action history (unlimited records) and rollback
python3 -m src.cli history
python3 -m src.cli history --serial <SERIAL> --limit 20
python3 -m src.cli rollback --last 1 --apply
python3 -m src.cli rollback --packages com.google.android.videos --apply
```

### Core Safety Mechanisms

- **No physical partition modifications:** Never mounts `/system`, `/product`, or `/oem` as read-write and never runs `rm -rf`, keeping `dm-verity` / AVB intact.
- **No Magisk module generation:** Even if `/data/adb/modules` is present, the tool uses `root_direct` (`am force-stop`, `pm clear`, `pm disable`, falling back to `pm uninstall --user 0` for `/oem`) with clear context warnings.
- **Hard-locked core packages (`protected_core`):** Always blocks actions on critical system packages (`android`, `com.android.systemui`, `com.android.settings`, `com.android.phone`, vendor camera/color/DRM, Qualcomm, etc.).
- **Quickstep / Recents UI protection (Android 9+):** Automatically locks stock launchers in non-root mode so Recents navigation does not break.
- **Audit Log & Rollback:** Every executed action is recorded in `logs/audit_history_{serial}.json` (with no record limit) for fast per-device rollback.

### Automated Tests

Install `pytest` into `.venv` and run the full unit test suite:

```bash
./scripts/check_env.sh --setup-venv
.venv/bin/pytest -v
```

### Related Documents

- [GEMINI.md](./GEMINI.md) — Project context and safety rules for AI Agents (AI Chat-First).
- [.agents/skills/clean-android-device/SKILL.md](./.agents/skills/clean-android-device/SKILL.md) — Chat workflow runbook.
- [rules/packages_rules.json](./rules/packages_rules.json) — Package classification ruleset.
- [docs/implementation_plan.md](./docs/implementation_plan.md) — Detailed architecture and implementation plan.
- [CONTRIBUTING.md](./CONTRIBUTING.md) — Contribution guidelines, coding standards, and rule submission guide.
- [ROADMAP.md](./ROADMAP.md) — Current status and project development roadmap.
