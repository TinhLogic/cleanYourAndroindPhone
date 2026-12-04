# Hướng dẫn đóng góp (Contributing Guide)

Cảm ơn bạn đã quan tâm và muốn đóng góp cho **cleanYourAndroidPhone**! Dự án hướng tới một công cụ dọn dẹp Android qua ADB **an toàn, minh bạch và dễ khôi phục**, kết hợp giữa kiến trúc **AI Chat-First** (`.agents/skills/clean-android-device/SKILL.md` và `GEMINI.md`, tương thích mọi AI client) và **Python CLI stdlib** (`src/cli.py`).

> **Read in:** **Tiếng Việt** | [English](./CONTRIBUTING.en.md) *(automatically translated by AI)*

---

## Mục lục

- [1. Nguyên tắc an toàn bất biến](#1-nguyên-tắc-an-toàn-bất-biến)
- [2. Thiết lập môi trường phát triển](#2-thiết-lập-môi-trường-phát-triển)
- [3. Các cách đóng góp phổ biến](#3-các-cách-đóng-góp-phổ-biến)
  - [A. Bổ sung hoặc hiệu chỉnh luật gói ứng dụng (`rules/packages_rules.json`)](#a-bổ-sung-hoặc-hiệu-chỉnh-luật-gói-ứng-dụng-rulespackages_rulesjson)
  - [B. Cải tiến mã nguồn Python (`src/`)](#b-cải-tiến-mã-nguồn-python-src)
  - [C. Báo lỗi hoặc đề xuất hỗ trợ thiết bị mới](#c-báo-lỗi-hoặc-đề-xuất-hỗ-trợ-thiết-bị-mới)
- [4. Quy trình gửi Pull Request](#4-quy-trình-gửi-pull-request)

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
