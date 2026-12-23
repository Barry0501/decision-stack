# ADR-0002: Kho chỉ cấu trúc spec, không đối chiếu code

- Trạng thái: đề xuất
- Ngày: 2026-12-23
- Người quyết định: chủ repo, duyệt qua PR chứa ADR này
- Quyết định bị ảnh hưởng: INV-001, INV-002

## Bối cảnh

Mục đích của kho là cấu trúc spec. Việc kiểm tra code có khớp spec hay không
nằm ngoài mục đích đó.

## Quyết định

Gỡ trường `check` của rule, `tools/run_checks.py`, thư mục `checks/`, việc quét
annotation `@rule` và độ phủ. Bỏ yêu cầu mỗi rule L1 phải có check. Thay cho
phần này của ADR-0001.

INV-001, INV-002: bỏ `check`, không đổi giá trị hay ý nghĩa của rule nào.
INV-002: bỏ đoạn mô tả giới hạn của check; ngoại lệ `x-public: true` giữ nguyên.

## Phương án đã cân nhắc

Giữ check như phần tùy chọn: loại vì vẫn kéo kho sang việc của repo code.

## Hệ quả

- L1 vẫn yêu cầu rubric `machine_checkable`, hiểu là rule phải viết đủ rõ để
  kiểm chứng được. Kho không tự kiểm chứng.
- L1 vẫn được giữ bằng: giới hạn số lượng, không có waiver, người xác nhận
  layer, ADR và label.
- Repo code nào muốn kiểm tra theo spec thì đọc `generated/effective-rules/`.
