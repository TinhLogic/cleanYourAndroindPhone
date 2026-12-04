# Implementation Plan: cleanYourAndroidPhone (AI Chat-First + Python CLI)

> [!NOTE]
> **Trạng thái triển khai:** Đã hoàn tất cài đặt mã nguồn và bộ test tự động (cập nhật 2026-12-01).
> - Đã bổ sung nhận diện tên máy thân thiện (`market_name` từ `ro.semc.product.name` / `ro.product.marketname`, `device_name` từ `settings get global device_name`, và `display_name` dạng `"Sony Xperia XZ2 (SO-03K)"` trên cả `device` lẫn `hardware_profile`).
> - Khi chạy `python3 -m src.cli probe` hoặc mở chat nhờ AI Agent kiểm tra máy, thông tin tên máy thân thiện + cấu hình + trạng thái root + bảng cân nhắc được trả về và hiển thị ngay cho người dùng.

## Goal Description

Thay vì xây dựng một Local WebUI riêng (`FastAPI` + `Uvicorn` + `static/index.html`), dự án `cleanYourAndroidPhone` sử dụng kiến trúc **AI Chat-First**: dùng **AI Chat Client** làm lớp tương tác thông minh (đọc cấu hình máy, giải thích cân nhắc/rủi ro, tra cứu các gói lạ trên nhiều dòng máy khác nhau, đề xuất danh sách dọn dẹp và xử lý sự cố phát sinh qua `adb`), còn mã nguồn Python đóng vai trò **CLI Engine tất định & lớp bảo vệ cứng (Guardrails)**.

Cách tiếp cận này giải quyết 3 điểm cốt lõi:
1. **Gọn nhẹ tối đa:** Phần chạy chính chỉ dùng Python standard library + `adb` (không cần `fastapi`, `uvicorn`, hay frontend JS).
2. **Tận dụng sức mạnh suy luận của AI Agent:** Khi cắm máy qua USB Debugging, AI Agent gọi CLI để probe root + phần cứng, phân tích các gói `other_system` chưa có trong rule (nhất là khi cắm máy khác Sony Xperia XZ2), cập nhật `rules/packages_rules.json` và hỗ trợ gỡ lỗi nếu phát sinh sự cố.
3. **An toàn tuyệt đối nhờ Guardrails bằng code:** Mọi ràng buộc sống còn (`protected_core`, khóa launcher khi chưa root trên Android ≥ 9, `--dry-run` mặc định, `audit_history_{serial}.json` để rollback) được khóa cứng ở tầng Python CLI, tránh rủi ro thao tác nhầm.

```mermaid
flowchart TD
    U["User trong AI Chat"] <-->|Hội thoại, xác nhận, xử lý sự cố| AGY["AI Agent<br/>(GEMINI.md + .agents/skills/clean-android-device)"]
    AGY -->|1. probe| CLI["Python CLI (src/cli.py)<br/>JSON Output + Hard Guardrails"]
    CLI --> ADV["Device & Advisory Engine<br/>(src/device_advisor.py)"]
    CLI --> ADB["ADB Service (src/adb_service.py)<br/>Multi-device -s, Root Probe, Profiler"]
    ADB <-->|adb shell / su -c| DEV["Android Device (USB Debugging)"]
    CLI <--> DATA["rules/packages_rules.json<br/>data/latest_inventory.json · logs/audit_history_{serial}.json"]
```

---

## Project Architecture & Directory Structure

### Cây thư mục dự án

```text
cleanYourAndroidPhone/
├── GEMINI.md                                   # Ngữ cảnh thiết bị, quy tắc an toàn & nguyên tắc vận hành qua chat
├── .gitignore                                  # Bỏ qua .venv/, __pycache__/, data/, logs/
├── requirements-dev.txt                        # Chỉ cần pytest cho bộ automated tests (runtime 100% Python stdlib)
├── scripts/
│   └── check_env.sh                            # Kiểm tra Python, adb (cài android-platform-tools qua Homebrew nếu thiếu) & .venv
├── .agents/
│   └── skills/
│       └── clean-android-device/
│           └── SKILL.md                        # Runbook chuẩn AI Chat-First: Probe -> Advise -> Scan -> Dry-Run -> Confirm -> Apply/Rollback
├── rules/
│   └── packages_rules.json                     # Dữ liệu luật phân loại (protected, launcher, known_packages, prefix_rules)
├── src/
│   ├── __init__.py
│   ├── models.py                               # Dataclass schema (DeviceSummary, RootStatus, HardwareProfile, AdvisoryItem...)
│   ├── device_advisor.py                       # Decision & Advisory Engine (chọn chiến lược + sinh danh sách cân nhắc)
│   ├── adb_service.py                          # Lớp giao tiếp ADB đa thiết bị, probe root/phần cứng, quét gói, thực thi & rollback
│   └── cli.py                                  # Entrypoint CLI xuất JSON (`probe`, `scan`, `action`, `ui-scale`, `history`, `rollback`)
├── tests/
│   ├── test_device_advisor.py                  # Unit test ma trận quyết định & cân nhắc cho Root / Non-Root / các hãng
│   ├── test_adb_service.py                     # Unit test parse ADB, diff gói -u/-s/-d, timeout su & guardrails (mock)
│   └── test_cli.py                             # Test các lệnh CLI (`probe`, `scan`, `action --dry-run/--apply`, `rollback`)
├── data/                                       # Snapshot JSON quét từ máy thật (latest_inventory.json, gitignored)
└── logs/                                       # Audit log rollback theo serial (audit_history_{serial}.json, gitignored)
```

### Đánh đổi kiến trúc (Trade-offs)

- **Lợi ích khi bỏ WebUI:** Không còn backend web server (`src/app.py`, `FastAPI`, `Uvicorn`), không phải bảo trì HTML/CSS/JS; mọi câu hỏi *"gói này là gì, tắt có mất tính năng nào không, máy báo lỗi kia thì xử lý sao"* đều được AI Agent giải đáp và xử lý trực tiếp ngay trong chat.
- **Đánh đổi:** Muốn thao tác nhanh phải mở thư mục project trong một AI chat client hoặc chạy trực tiếp `python3 -m src.cli ...` trên terminal thay vì bấm chuột trên trình duyệt.

---

## User Review Required

> [!IMPORTANT]
> **Môi trường `adb` & Python trên máy macOS:**
> - Đã kiểm tra thực tế trên máy: `brew` (`/opt/homebrew/bin/brew`) đã cài `android-platform-tools` bản `37.0.1` và `adb` hoạt động tại `/opt/homebrew/bin/adb` (`Android Debug Bridge version 1.0.41`, `Version 37.0.1-15733141`). `scripts/check_env.sh` vẫn được giữ để kiểm tra trên máy khác và hỗ trợ `brew install --cask android-platform-tools` nếu thiếu.
> - Vì bỏ `FastAPI`/`Uvicorn`, runtime của tool chỉ dùng **Python standard library** (đã xác minh máy đang có `Python 3.15.2`), không lo vấn đề tương thích wheel khi chạy thật. Chỉ cài `pytest` vào `.venv` để chạy test.

> [!WARNING]
> **Thay đổi hành vi an toàn cho mọi máy Android:**
> - Khi máy chưa root, tool **không báo lỗi chặn**, mà tự chuyển sang chế độ `non_root_user0` và khóa các lệnh đòi `su` (`pm disable` toàn cục, `pm clear` app hệ thống).
> - Mọi lệnh `cli.py action` mặc định chạy ở chế độ `--dry-run`; muốn tác động thật lên thiết bị bắt buộc phải truyền cờ `--apply` (sau khi người dùng xác nhận trong chat).

---

## Decisions Locked (Đã chốt với người dùng)

1. **Giao diện điều khiển:** Chạy qua **AI Chat-First + Python CLI**, không xây dựng WebUI riêng ở giai đoạn nền tảng.
2. **Xử lý khi phát hiện `/data/adb/modules` (Magisk/KernelSU) trên máy đã root:** Vẫn cho chạy chế độ `root_direct` (`am force-stop` + `pm clear` + `pm disable` trực tiếp, không sinh Magisk module) và xuất cảnh báo rõ ràng để linh hoạt khi test nhiều thiết bị.
3. **Thao tác cho phép ở chế độ Non-root (`non_root_user0`):** Hỗ trợ cả `disable_user0` và `uninstall_user0`, trong đó `uninstall_user0` là gợi ý mặc định (kèm cảnh báo APK gốc vẫn nằm trên `/system` và hướng dẫn rollback bằng `cmd package install-existing`).

---

## Proposed Changes

### 1. AI Context, Workspace Skill & Environment Scripts

#### [NEW] .gitignore
Bỏ qua `.venv/`, `__pycache__/`, `*.pyc`, `data/`, `logs/`.

#### [NEW] requirements-dev.txt
Khai báo `pytest>=8.0.0` cho kiểm thử tự động.

#### [NEW] scripts/check_env.sh
Script kiểm tra môi trường:
- Kiểm tra `adb` trong `PATH` hoặc `/opt/homebrew/bin/adb`.
- Nếu máy khác chưa có `adb` và có Homebrew (`brew`), gợi ý/chạy `brew install --cask android-platform-tools`.
- Kiểm tra phiên bản `python3` và tùy chọn tạo `.venv` với `requirements-dev.txt`.

#### [NEW] GEMINI.md
Ngữ cảnh bắt buộc của project khi mở bằng bất kỳ AI chat client nào:
- Tóm tắt kiến trúc Chat-First: luôn chạy `python3 -m src.cli probe` trước khi đề xuất dọn dẹp, đọc và trình bày rõ **Cân nhắc theo máy** cho người dùng.
- Giữ nguyên quy chuẩn an toàn phần cứng từ PDF (không mount `/system` hoặc `/oem` R/W, không `rm -rf`, không tạo Magisk module, bảo vệ Quickstep/Recents UI của `com.sonymobile.home` trên Android 9/10).
- Cấm chạy `--apply` nếu người dùng chưa xác nhận danh sách gói sau bước `--dry-run`.

#### [NEW] .agents/skills/clean-android-device/SKILL.md
Đóng gói toàn bộ quy trình vận hành chuẩn Agent Skill (`.agents/skills/<name>/SKILL.md`) để AI Agent tự kích hoạt khi người dùng yêu cầu kiểm tra, dọn rác, tối ưu giao diện hoặc khôi phục app trên điện thoại:
1. **Probe & Advise:** Chạy `python3 -m src.cli probe`, giải thích tình trạng USB, trạng thái root, thông số phần cứng/phân vùng và các mục cân nhắc trước khi quyết định bước tiếp theo.
2. **Scan & Enrich Rules:** Chạy `python3 -m src.cli scan --snapshot`, đọc `data/latest_inventory.json`, phân tích các gói `other_system` (kết hợp `search_web` nếu gặp package lạ của hãng khác) và đề xuất cập nhật `rules/packages_rules.json` với mô tả tiếng Việt ngắn gọn.
3. **Dry-Run & Confirm:** Chạy `python3 -m src.cli action --action <...> --packages ... --dry-run`, trình bày bảng tóm tắt các gói sẽ tác động + rủi ro để người dùng duyệt.
4. **Apply & Verify:** Chỉ chạy `--apply` khi người dùng đồng ý, kiểm tra lại trạng thái sau khi chạy.
5. **Troubleshoot & Rollback:** Khi có lỗi (mất tính năng, treo UI, lỗi `su -c`, `Failure [not installed for 0]`), tra `logs/audit_history_{serial}.json` và dùng `python3 -m src.cli rollback` hoặc xử lý khắc phục trực tiếp.

#### [NEW] rules/packages_rules.json
Bộ luật khởi tạo từ PDF (trang 21–22): `protected_exact`, `protected_prefixes`, `launcher_packages`, `known_packages`, `prefix_rules`.

---

### 2. Core Models & Device Decision / Advisory Engine

#### [NEW] src/__init__.py
Package marker.

#### [NEW] src/models.py
Định nghĩa các `dataclass` thuần Python stdlib (có helper `.to_dict()` xuất JSON sạch):
- `DeviceSummary`: `serial`, `state` (`device` | `unauthorized` | `offline`), `model`, `manufacturer`, `display_name`, `usb_transport`.
- `RootStatus`: `rooted: bool`, `su_binary_found: bool`, `root_type_hint: str` (`"su_direct"` | `"magisk_or_ksu_env"` | `"none"` | `"timeout_or_denied"`), `detail: str`.
- `HardwareProfile`: `manufacturer`, `brand`, `model`, `device`, `market_name`, `device_name`, `display_name`, `android_version`, `sdk_int`, `build_id`, `build_tags`, `abi`, `ram_total_mb`, `ram_available_mb`, `data_free_mb`, `is_ab_partition: bool`, `is_dynamic_partitions: bool`, `has_oem_partition: bool`, `launchers: list[str]`.
- `ExecutionCapabilities`: `mode` (`"root_direct"` | `"non_root_user0"` | `"blocked"`), `allowed_actions: list[str]`, `recommended_action: str`, `can_modify_global_settings: bool`, `can_clear_system_app_data: bool`.
- `AdvisoryItem`: `level` (`"info"` | `"warn"` | `"critical"`), `code: str`, `title: str`, `detail: str`, `tradeoff: str`.

#### [NEW] src/device_advisor.py
Hàm thuần `evaluate_device(connection_state, root_status, profile)` trả về `(ExecutionCapabilities, list[AdvisoryItem])`:
- Xử lý rõ trạng thái USB (`no_device`, `unauthorized`, `offline`).
- Nếu chưa root: chọn `non_root_user0`, cho phép `disable_user0`, `uninstall_user0`, `restore` (khuyến nghị `uninstall_user0`), cảnh báo giới hạn không giảm dung lượng `/system`, không `pm clear` sâu, và rủi ro Quickstep/Recents nếu Android ≥ 9.
- Nếu đã root: chọn `root_direct`, cho phép `disable`, `uninstall_user0`, `restore` (khuyến nghị `disable`), cảnh báo bảo toàn `dm-verity` khi có `ro.build.ab_update=true` hoặc `ro.boot.dynamic_partitions=true`, cảnh báo ngữ cảnh nếu thấy `/data/adb/modules`, ghi nhận `/oem` fallback sang `uninstall_user0`.
- Bổ sung cân nhắc theo phần cứng: hãng khác Sony (`other_system` nhiều -> cần phân tích trước), RAM thấp ≤ 4 GB (gợi ý dọn service nền + animation scale `0.5x`).

---

### 3. ADB Service & CLI Entrypoint

#### [NEW] src/adb_service.py
`AdbDeviceService` (dùng 100% Python stdlib `subprocess`, `shutil`, `json`, `re`, `pathlib`, `datetime`):
- Giải quyết binary `adb` qua `ADB_PATH` -> `shutil.which("adb")` -> `/opt/homebrew/bin/adb`.
- `list_devices()` parse `adb devices -l`, hỗ trợ chọn `-s <serial>` khi có nhiều thiết bị.
- `probe_device(serial=None)` chạy root probe có timeout (`su -c id`), kiểm tra `/data/adb/modules`, đọc `HardwareProfile` qua `getprop` (bao gồm nhận diện tên thương mại `ro.semc.product.name`, `ro.product.marketname` và tên người dùng đặt `settings get global device_name` để ghép `display_name` thân thiện như `"Sony Xperia XZ2 (H8216)"`), `/proc/meminfo`, `df -k /data`, `[ -d /oem ]`, `cmd package query-activities ... android.intent.category.HOME`, rồi gọi `evaluate_device()`. **[Đã triển khai & kiểm chứng bằng unit test]**
- `scan_packages(serial=None, save_snapshot=True, q="", category="all", status="all")`: dùng `pm list packages -s -u -f`, `pm list packages -s`, `pm list packages -d` để xác định chính xác 3 trạng thái `active`, `disabled`, `uninstalled_user0`; tự khóa `launcher_packages` ở `non_root_user0` trên Android ≥ 9; lưu `data/latest_inventory.json` và `data/snapshot_<timestamp>.json`.
- `execute_package_action(packages, action, dry_run=True, serial=None)`: kiểm tra guardrail cứng (`protected_exact`, `protected_prefixes`, `locked`, `allowed_actions`), chạy lệnh theo chế độ, ghi `logs/audit_history_{serial}.json` (không giới hạn số bản ghi).
- `get_animation_scales` / `set_animation_scales` (vá dòng bị cắt ở trang 26 của PDF).
- `rollback_last(count=1, serial=None)` hoặc khôi phục theo danh sách gói từ `logs/audit_history_{serial}.json`.

#### [NEW] src/cli.py
CLI xuất JSON sạch (dùng `argparse`) để AI Agent hoặc người dùng gọi trực tiếp:
- `python3 -m src.cli devices`
- `python3 -m src.cli probe [--serial SERIAL]`
- `python3 -m src.cli scan [--serial SERIAL] [--snapshot] [--q TEXT] [--category CAT] [--status STATUS]`
- `python3 -m src.cli action --action <disable|disable_user0|uninstall_user0|restore> --packages PKG1 PKG2 [--dry-run | --apply] [--serial SERIAL]`
- `python3 -m src.cli ui-scale [--scale 0.0|0.5|1.0] [--serial SERIAL]`
- `python3 -m src.cli history [--limit N] [--serial SERIAL]`
- `python3 -m src.cli rollback [--last 1 | --packages PKG1 ...] [--dry-run | --apply] [--serial SERIAL]`

---

### 4. Automated Tests

#### [NEW] tests/test_device_advisor.py
Test 5 kịch bản: Sony XZ2 rooted, Sony XZ2 non-root, hãng khác Android 13, USB `unauthorized`/`offline`/`no_device`, máy rooted có `/data/adb/modules`.

#### [NEW] tests/test_adb_service.py
Mock `subprocess.run` để test `list_devices`, `probe_device` (bao gồm `su` timeout), `scan_packages` (diff `-u/-s/-d`), guardrails `protected_core` & `non_root_user0`, `audit_history_{serial}.json` và `rollback_last`.

#### [NEW] tests/test_cli.py
Test các subcommand CLI (`probe`, `scan`, `action --dry-run` mặc định vs `--apply`, exit code lỗi rõ ràng khi thiếu `adb` hoặc sai tham số).

---

## Verification Plan

### Automated Tests
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest -v
```
Kỳ vọng toàn bộ unit tests và CLI tests trong `tests/` pass 100%, không dùng `adb` thật trong test suite.

### Manual Verification (với AI Chat Client & Thiết bị thật)
1. Kiểm tra không cắm máy:
   ```bash
   python3 -m src.cli probe
   ```
   Xác minh JSON trả về `connected: false`, `mode: "blocked"` và thông điệp hướng dẫn cắm cáp / bật USB Debugging.
2. Khi cắm Sony Xperia XZ2 (hoặc máy Android khác) đã bật USB Debugging, mở chat với AI Agent và thử quy trình chuẩn:
   - Nhắn *"Kiểm tra máy đang cắm qua USB và cho tui biết nên làm gì"* → AI Agent chạy skill, gọi `probe`, hiển thị trạng thái root, cấu hình máy và danh sách cân nhắc.
   - Nhắn *"Quét danh sách gói trên máy"* → chạy `scan --snapshot`, tạo `data/latest_inventory.json`, AI Agent tóm tắt các nhóm rác & phân tích thêm các gói `other_system`.
   - Thử `--dry-run` trước trên 1–2 gói an toàn, xác nhận rồi mới `--apply`, sau đó test `rollback`.
