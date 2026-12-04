# Hướng dẫn đóng góp (Contributing Guide)

Cảm ơn bạn đã quan tâm và muốn đóng góp cho **cleanYourAndroidPhone**! Dự án hướng tới một công cụ dọn dẹp Android qua ADB **an toàn, minh bạch và dễ khôi phục**, kết hợp giữa kiến trúc **AI Chat-First** (`.agents/skills/clean-android-device/SKILL.md` và `GEMINI.md`, tương thích mọi AI client) và **Python CLI stdlib** (`src/cli.py`).

> [English below](#english-version) *(automatically translated by AI)*

---

## Mục lục

- [1. Nguyên tắc an toàn bất biến](#1-nguyên-tắc-an-toàn-bất-biến)
- [2. Thiết lập môi trường phát triển](#2-thiết-lập-môi-trường-phát-triển)
- [3. Các cách đóng góp phổ biến](#3-các-cách-đóng-góp-phổ-biến)
  - [A. Bổ sung hoặc hiệu chỉnh luật gói ứng dụng (`rules/packages_rules.json`)](#a-bổ-sung-hoặc-hiệu-chỉnh-luật-gói-ứng-dụng-rulespackages_rulesjson)
  - [B. Cải tiến mã nguồn Python (`src/`)](#b-cải-tiến-mã-nguồn-python-src)
  - [C. Báo lỗi hoặc đề xuất hỗ trợ thiết bị mới](#c-báo-lỗi-hoặc-đề-xuất-hỗ-trợ-thiết-bị-mới)
- [4. Quy trình gửi Pull Request](#4-quy-trình-gửi-pull-request)
- [English Version](#english-version)

---

## 1. Nguyên tắc an toàn bất biến

Mọi đóng góp vào mã nguồn hoặc bộ luật phân loại đều phải tuân thủ các ranh giới cốt lõi trong [GEMINI.md](./GEMINI.md):

1. **Không sửa phân vùng hệ thống vật lý:** Tuyệt đối không thêm logic mount `/system`, `/product`, `/oem` ở chế độ read-write hoặc chạy `rm -rf` lên APK hệ thống.
2. **Không tạo Magisk module hoặc file `.replace`:** Trên máy đã root, tool chỉ dùng chế độ `root_direct` (`am force-stop`, `pm clear`, `pm disable`, fallback `pm uninstall --user 0` cho gói `/oem`).
3. **Bảo vệ gói lõi (`protected_core`) & Quickstep:** Không bao giờ đưa các gói sống còn (framework, SystemUI, Settings, Phone/Telecom, camera/color/DRM của hãng, Qualcomm services) vào danh sách gợi ý gỡ/tắt. Trên Android 9+ (`sdk_int >= 28`), launcher hệ thống phải được khóa ở chế độ `non_root_user0` để tránh hỏng Recents UI.
4. **Dry-run mặc định:** Mọi hành động thay đổi trạng thái thiết bị (`action`, `rollback`) phải giữ `--dry-run` làm mặc định; chỉ thực thi khi có `--apply`.
5. **Không dùng emoji / icon trang trí trong code và dữ liệu JSON:** Giữ mã nguồn (`src/`) và `rules/packages_rules.json` sạch sẽ, dễ parse.

---

## 2. Thiết lập môi trường phát triển

Yêu cầu tối thiểu: **Python 3.10+** và `adb` (Android SDK Platform-Tools).

```bash
# Kiểm tra Python, adb (hỗ trợ cài qua Homebrew nếu thiếu) và tạo .venv cài pytest
./scripts/check_env.sh --setup-venv

# Chạy toàn bộ bộ kiểm thử tự động (không cần cắm điện thoại thật)
.venv/bin/pytest -v
```

> **Lưu ý về dependency:** Phần runtime trong `src/` **chỉ sử dụng Python standard library** (không thêm thư viện bên thứ ba vào runtime). `requirements-dev.txt` hiện chỉ dùng `pytest>=8.0.0` cho kiểm thử.

---

## 3. Các cách đóng góp phổ biến

### A. Bổ sung hoặc hiệu chỉnh luật gói ứng dụng (`rules/packages_rules.json`)

Đây là đóng góp giá trị nhất để tool hỗ trợ tốt nhiều dòng máy và ROM nhà mạng hơn.

Cấu trúc của [rules/packages_rules.json](./rules/packages_rules.json) gồm 5 phần:
- `protected_exact`: Tên package tuyệt đối không được tác động (khóa cứng).
- `protected_prefixes`: Tiền tố package khóa cứng (ví dụ `com.qualcomm.`, `org.codeaurora.`).
- `launcher_packages`: Package launcher gốc gắn với Quickstep/Recents UI của từng hãng hoặc nhà mạng.
- `known_packages`: Các package đã biết rõ chức năng, gồm:
  - `category`: Nhóm phân loại (ví dụ `ui_clutter`, `google_optional`, `carrier_oem`, hoặc nhóm đặc thù theo hãng như `sony_bloat`).
  - `description`: Mô tả ngắn gọn, rõ ràng bằng tiếng Việt (không emoji).
  - `recommended_action`: Gợi ý xử lý (`disable`, `uninstall_user0`, hoặc `none`).
- `prefix_rules`: Luật khớp theo tiền tố package khi chưa có entry riêng trong `known_packages`.

**Yêu cầu khi sửa `rules/packages_rules.json`:**
- Chỉ thêm mô tả khi đã kiểm chứng rõ chức năng của gói (qua thiết bị thật hoặc tài liệu chính thức/cộng đồng uy tín), không đoán mò.
- Nếu phát hiện gói liên quan tới phần cứng, camera, DRM, nhà mạng/cuộc gọi thiết yếu, hãy đặt vào `protected_exact` hoặc `protected_prefixes` thay vì `known_packages`.
- Khi đóng góp rule cho một dòng thiết bị Android mới theo từng hãng (Samsung, Xiaomi, OPPO, Pixel, Sony...), nhớ bổ sung luôn package launcher mặc định của hãng đó vào `launcher_packages` nếu launcher gắn với Recents UI từ Android 9+.

### B. Cải tiến mã nguồn Python (`src/`)

- Tuân thủ type hints đầy đủ (`from __future__ import annotations`) và viết docstring rõ ràng.
- Giữ kiến trúc tách lớp hiện tại:
  - `src/models.py`: Dataclass schema và `.to_dict()`.
  - `src/device_advisor.py`: Logic thuần đánh giá chế độ thực thi và danh sách `advisories` (không gọi subprocess trực tiếp).
  - `src/adb_service.py`: Giao tiếp `adb`, guardrails, snapshot và audit log.
  - `src/cli.py`: Parser `argparse` và JSON stdout/stderr sạch.
- Mọi thay đổi hành vi hoặc sửa lỗi cần đi kèm unit test mock `subprocess.run` trong `tests/` (`test_adb_service.py`, `test_device_advisor.py`, `test_cli.py`).

### C. Báo lỗi hoặc đề xuất hỗ trợ thiết bị mới

Khi mở Issue báo lỗi hoặc đề xuất hỗ trợ máy mới, vui lòng cung cấp:
1. Tên máy, phiên bản Android, ROM (Stock / Custom) và trạng thái Root (`su` / Magisk / Non-root).
2. Output của lệnh `python3 -m src.cli probe` (có thể che bớt `serial` nếu muốn).
3. Danh sách các gói `other_system` từ `python3 -m src.cli scan --category other_system` (nếu đề xuất bổ sung rule).
4. Đoạn log lỗi hoặc bản ghi liên quan (không gửi thông tin nhạy cảm cá nhân).

---

## 4. Quy trình gửi Pull Request

1. Fork repo hoặc tạo nhánh mới từ `main` với tên rõ ràng (ví dụ: `rules/add-samsung-oneui`, `fix/adb-oem-fallback`).
2. Thực hiện thay đổi và đảm bảo không đưa nhầm file sinh ra trong `data/` hoặc `logs/` vào commit (đã được cấu hình trong `.gitignore`).
3. Chạy kiểm thử toàn bộ và đảm bảo pass 100%:
   ```bash
   .venv/bin/pytest -v
   ```
4. Tạo Pull Request kèm mô tả ngắn gọn: thay đổi gì, lý do, và đã kiểm tra trên môi trường nào (unit test mock / thiết bị thật).

---

## English Version

> **Note:** This English documentation is automatically translated by AI from the Vietnamese text above.

Thank you for your interest in contributing to **cleanYourAndroidPhone**! This project aims to provide a **safe, transparent, and easily reversible** Android debloating tool over ADB, combining an **AI Chat-First** workflow (`.agents/skills/clean-android-device/SKILL.md` and `GEMINI.md`, compatible with any AI client) with a **Python stdlib CLI** (`src/cli.py`).

### Table of Contents

- [1. Immutable Safety Principles](#1-immutable-safety-principles)
- [2. Development Environment Setup](#2-development-environment-setup)
- [3. Common Ways to Contribute](#3-common-ways-to-contribute)
  - [A. Adding or Updating Package Rules (`rules/packages_rules.json`)](#a-adding-or-updating-package-rules-rulespackages_rulesjson)
  - [B. Improving the Python Source Code (`src/`)](#b-improving-the-python-source-code-src)
  - [C. Reporting Bugs or Requesting New Device Support](#c-reporting-bugs-or-requesting-new-device-support)
- [4. Pull Request Workflow](#4-pull-request-workflow)

### 1. Immutable Safety Principles

All code and ruleset contributions must respect the core boundaries defined in [GEMINI.md](./GEMINI.md):

1. **Never modify physical system partitions:** Never add logic that mounts `/system`, `/product`, or `/oem` as read-write or runs `rm -rf` on system APKs.
2. **Never generate Magisk modules or `.replace` files:** On rooted devices, the tool only uses `root_direct` (`am force-stop`, `pm clear`, `pm disable`, falling back to `pm uninstall --user 0` for `/oem` packages).
3. **Protect core packages (`protected_core`) & Quickstep:** Never list critical packages (framework, SystemUI, Settings, Phone/Telecom, vendor camera/color/DRM, Qualcomm services) as removal/disable candidates. On Android 9+ (`sdk_int >= 28`), system launchers must remain locked in `non_root_user0` mode to avoid breaking Recents UI.
4. **Dry-run by default:** Any state-changing command (`action`, `rollback`) must default to `--dry-run` and only execute when `--apply` is explicitly passed.
5. **No emojis or decorative Unicode icons in code or JSON data:** Keep `src/` and `rules/packages_rules.json` clean and easy to parse.

### 2. Development Environment Setup

Minimum requirements: **Python 3.10+** and `adb` (Android SDK Platform-Tools).

```bash
# Check Python and adb (supports installing via Homebrew if missing) and set up .venv with pytest
./scripts/check_env.sh --setup-venv

# Run the full automated test suite (no physical phone required)
.venv/bin/pytest -v
```

> **Dependency note:** Runtime modules under `src/` **use only the Python standard library** (do not add third-party runtime dependencies). `requirements-dev.txt` currently only requires `pytest>=8.0.0` for testing.

### 3. Common Ways to Contribute

#### A. Adding or Updating Package Rules (`rules/packages_rules.json`)

This is the highest-impact contribution to help the tool support more Android models and carrier ROMs.

[rules/packages_rules.json](./rules/packages_rules.json) has 5 sections:
- `protected_exact`: Package names that are strictly locked and never touched.
- `protected_prefixes`: Package prefixes that are strictly locked (e.g., `com.qualcomm.`, `org.codeaurora.`).
- `launcher_packages`: Stock launcher packages tied to Quickstep/Recents UI for each OEM or carrier.
- `known_packages`: Packages with verified descriptions, containing:
  - `category`: Classification group (e.g., `ui_clutter`, `google_optional`, `carrier_oem`, or OEM-specific groups such as `sony_bloat`).
  - `description`: Short, clear description (no emojis).
  - `recommended_action`: Suggested action (`disable`, `uninstall_user0`, or `none`).
- `prefix_rules`: Prefix-based fallback rules when no exact match exists in `known_packages`.

**Guidelines when editing `rules/packages_rules.json`:**
- Only add descriptions after verifying a package's real function (on a real device or via official/trusted documentation); never guess.
- If a package relates to hardware, camera, DRM, or essential carrier/telephony services, place it under `protected_exact` or `protected_prefixes` rather than `known_packages`.
- When adding rules for a new OEM (Samsung, Xiaomi, OPPO, Pixel, Sony, etc.), also add its default launcher package to `launcher_packages` if it hosts Recents UI on Android 9+.

#### B. Improving the Python Source Code (`src/`)

- Use full type hints (`from __future__ import annotations`) and write clear docstrings.
- Preserve the current layered architecture:
  - `src/models.py`: Dataclass schemas and `.to_dict()`.
  - `src/device_advisor.py`: Pure logic evaluating execution mode and `advisories` (no direct subprocess calls).
  - `src/adb_service.py`: `adb` communication, guardrails, snapshots, and audit logging.
  - `src/cli.py`: `argparse` parser and clean JSON stdout/stderr output.
- Behavioral changes or bug fixes must include mocked `subprocess.run` unit tests in `tests/` (`test_adb_service.py`, `test_device_advisor.py`, `test_cli.py`).

#### C. Reporting Bugs or Requesting New Device Support

When opening an Issue for a bug report or new device support, please include:
1. Device model, Android version, ROM (Stock / Custom), and Root status (`su` / Magisk / Non-root).
2. Output of `python3 -m src.cli probe` (masking `serial` if desired).
3. The `other_system` package list from `python3 -m src.cli scan --category other_system` (when proposing new rules).
4. Relevant error logs or entries (without personal sensitive information).

### 4. Pull Request Workflow

1. Fork the repository or create a clearly named branch from `main` (e.g., `rules/add-samsung-oneui`, `fix/adb-oem-fallback`).
2. Make your changes and ensure generated files under `data/` or `logs/` are never committed (already configured in `.gitignore`).
3. Run the full test suite and ensure 100% pass:
   ```bash
   .venv/bin/pytest -v
   ```
4. Open a Pull Request with a concise summary: what changed, why, and how it was verified (mocked unit tests / real device).
