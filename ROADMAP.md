# Lộ trình phát triển (Roadmap)

Tài liệu này mô tả hiện trạng của **cleanYourAndroidPhone** và định hướng phát triển từ một công cụ **AI Chat-First + Python CLI** cho **thiết bị Android (Android phone)** thành một **ứng dụng dọn dẹp Android hoàn chỉnh cho nhiều dòng máy và hãng khác nhau**.

> **Read in:** **Tiếng Việt** | [English](./ROADMAP.en.md) *(automatically translated by AI)*

---

## Mục lục

- [Đã hoàn thành (v0.1 — Nền tảng Core Engine cho thiết bị Android)](#đã-hoàn-thành-v01--nền-tảng-core-engine-cho-thiết-bị-android)
- [Ngắn hạn (Short-term) — Chuẩn hóa dữ liệu & sẵn sàng đa hãng](#ngắn-hạn-short-term--chuẩn-hóa-dữ-liệu--sẵn-sàng-đa-hãng)
- [Trung hạn (Mid-term) — Hệ sinh thái Rule đa hãng & Preset dọn dẹp](#trung-hạn-mid-term--hệ-sinh-thái-rule-đa-hãng--preset-dọn-dẹp)
- [Dài hạn (Long-term) — Phủ rộng đa hãng Android & Đóng gói thành App hoàn chỉnh](#dài-hạn-long-term--phủ-rộng-đa-hãng-android--đóng-gói-thành-app-hoàn-chỉnh)
- [Nguyên tắc an toàn bất biến (Giữ nguyên ở mọi phiên bản, kể cả khi lên App)](#nguyên-tắc-an-toàn-bất-biến-giữ-nguyên-ở-mọi-phiên-bản-kể-cả-khi-lên-app)

---

## Đã hoàn thành (v0.1 — Nền tảng Core Engine cho thiết bị Android)

- [x] **Kiến trúc AI Chat-First + Python CLI:** Hoàn thiện runbook [.agents/skills/clean-android-device/SKILL.md](./.agents/skills/clean-android-device/SKILL.md) và quy tắc an toàn [GEMINI.md](./GEMINI.md), cho phép người dùng vận hành qua bất kỳ AI client nào hỗ trợ đọc context & chạy CLI.
- [x] **Nhận diện thiết bị & Tư vấn thông minh (`probe`):**
  - Dò trạng thái USB (`device`, `unauthorized`, `offline`, `multiple_devices`, `no_device`).
  - Dò quyền root (`su -c id` có timeout), phát hiện môi trường `/data/adb/modules`.
  - Đọc `HardwareProfile` (tên thương mại `market_name`, `device_name`, `display_name`, Android/SDK, RAM, A/B, Dynamic Partitions, `/oem`, launcher đang cài).
  - Tự động chọn chế độ `root_direct` hoặc `non_root_user0` kèm danh sách `advisories` và đánh đổi (`tradeoff`).
- [x] **Quét gói & Lớp bảo vệ cứng (`scan`, `action`):**
  - Phân biệt chính xác 3 trạng thái gói: `active`, `disabled`, `uninstalled_user0`.
  - Lưu snapshot tại `data/latest_inventory.json` và lịch sử snapshot theo timestamp.
  - Khóa cứng `protected_exact` / `protected_prefixes`, khóa `launcher_packages` ở chế độ `non_root_user0` trên Android 9+, mặc định `--dry-run`.
- [x] **Tối ưu UI & Khôi phục (`ui-scale`, `history`, `rollback`):**
  - Đọc và chỉnh tốc độ animation (`0.0`, `0.5`, `1.0`).
  - Ghi nhật ký tách riêng theo thiết bị tại `logs/audit_history_{serial}.json` (không giới hạn số bản ghi) và hỗ trợ khôi phục theo lượt gần nhất hoặc theo danh sách gói.
- [x] **Kiểm thử tự động:** Bộ 18 unit test mock trong `tests/` (`test_adb_service.py`, `test_device_advisor.py`, `test_cli.py`).

---

## Ngắn hạn (Short-term) — Chuẩn hóa dữ liệu & sẵn sàng đa hãng

- [ ] **Validate schema cho `rules/packages_rules.json`:** Bổ sung unit test kiểm tra tính nhất quán của file rule (không trùng package, không xung đột giữa `protected_exact` và `known_packages`, giá trị `recommended_action` hợp lệ, không chứa emoji).
- [ ] **Mở rộng lớp bảo vệ đa hãng (`protected_core` & `launcher_packages`):**
  - Bổ sung launcher mặc định và các gói cốt lõi (bảo mật, tài khoản hệ thống, dịch vụ viễn thông/camera) của các hãng phổ biến (Samsung, Xiaomi, OPPO/Realme/OnePlus, Google Pixel, Vivo) để tránh tắt nhầm hoặc hỏng Recents UI trên máy chưa root.
- [ ] **CI tự động trên GitHub Actions:** Thiết lập workflow chạy `pytest` tự động cho mỗi Pull Request và mỗi lần push lên `main`.

---

## Trung hạn (Mid-term) — Hệ sinh thái Rule đa hãng & Preset dọn dẹp

- [ ] **Tách rule theo từng hãng/ROM (Modular Vendor Rule Packs):**
  - Chuyển từ một file `rules/packages_rules.json` đơn lẻ sang cấu trúc rule theo hãng (ví dụ: Sony, Samsung One UI, Xiaomi HyperOS/MIUI, OPPO/ColorOS, Pixel/AOSP, nhà mạng Nhật) kết hợp rule chung.
  - Tự động nạp rule pack tương ứng dựa trên `manufacturer` / `brand` mà `probe` phát hiện.
- [ ] **Bộ gợi ý theo mục tiêu (Preset Profiles) & Export/Import:**
  - Cung cấp preset theo nhu cầu (*An toàn cơ bản*, *Tiết kiệm RAM/Pin cho máy <= 4 GB*, *Gọn app nhà mạng*).
  - Cho phép xuất/nhập cấu hình các gói đã dọn để áp dụng lại nhanh sau khi factory reset hoặc đồng bộ cho máy cùng model (vẫn bắt buộc qua bước xem trước `--dry-run`).
- [ ] **Cảnh báo phụ thuộc & phân vùng chi tiết:**
  - Hiển thị rõ phân vùng gói (`/system`, `/product`, `/vendor`, `/oem`) khi `scan` và gợi ý sớm `uninstall_user0` cho gói `/oem`.
  - Bổ sung cảnh báo phụ thuộc chéo đặc thù theo từng OEM (ví dụ các dịch vụ gắn với tính năng riêng của Samsung Knox, Xiaomi Security, Sony Camera/Bravia).

---

## Dài hạn (Long-term) — Phủ rộng đa hãng Android & Đóng gói thành App hoàn chỉnh

- [ ] **Hỗ trợ toàn diện các dòng máy Android đa hãng:**
  - Bộ phân loại và khuyến nghị tự thích nghi theo từng hãng, phiên bản Android và trạng thái Root/Non-Root, kèm cơ chế cập nhật rule cộng đồng có kiểm duyệt an toàn.
- [ ] **Xây dựng Desktop App (GUI đa nền tảng) cho người dùng phổ thông:**
  - Bọc trực tiếp Core Engine (`src/device_advisor.py`, `src/adb_service.py`, `rules/`) vào một giao diện trực quan (Dashboard thông số máy + cảnh báo rủi ro, bảng lọc gói có tìm kiếm/preset, màn hình xem trước lệnh trước khi Apply, lịch sử & nút Rollback 1-click) để không cần thao tác qua terminal.
- [ ] **Phát triển Companion Android App (dọn trực tiếp trên điện thoại):**
  - Hướng tới phiên bản chạy ngay trên Android không cần cắm cáp máy tính:
    - Với máy **chưa root**: kết nối qua **Wireless Debugging / Shizuku API** để thực thi `user 0` an toàn.
    - Với máy **đã root**: chạy trực tiếp qua quyền `su` trên thiết bị.

---

## Nguyên tắc an toàn bất biến (Giữ nguyên ở mọi phiên bản, kể cả khi lên App)

Dù mở rộng sang nhiều hãng máy hay đóng gói thành ứng dụng GUI/Android app, các ranh giới sau **không thay đổi**:
- **Không sửa phân vùng hệ thống vật lý:** Không mount `/system`, `/product`, `/oem` ở chế độ read-write và không chạy `rm -rf` xóa APK gốc (bảo toàn `dm-verity` / AVB).
- **Không tạo Magisk module hoặc file `.replace` systemless.**
- **Luôn có bước Preview trước khi Apply & Audit Log để Rollback** khi phát sinh mất tính năng.

---

Bạn muốn đóng góp rule cho một dòng máy mới hoặc trao đổi về thiết kế app? Xem hướng dẫn tại [CONTRIBUTING.md](./CONTRIBUTING.md) hoặc mở Issue trên GitHub.
