# ADR-0001: Bắt buộc check và xác nhận layer cho quyết định L1, L2

- Trạng thái: đề xuất
- Ngày: 2026-12-21
- Người quyết định: chủ repo, duyệt qua PR chứa ADR này
- Quyết định bị ảnh hưởng: INV-001, INV-002, PRN-001

## Bối cảnh

Ba quyết định mẫu ở layer thấp (INV-001, INV-002, PRN-001) được tạo ở bước 1,
khi kho mới chỉ kiểm tra cấu trúc và `depends_on`. Các bước 2 đến 5 của lộ
trình thêm những yêu cầu mà ba file này chưa đáp ứng:

- mỗi rule L1 phải có `check` chạy được;
- mọi quyết định L1, L2 phải có người xác nhận layer;
- quyết định cần `date` để dùng làm tie-breaker khi xung đột trong cùng layer.

Không sửa ba file này thì validator và công cụ phân loại layer báo lỗi ngay
trên dữ liệu mẫu.

## Quyết định

Không đổi nội dung hay ý nghĩa của rule nào. Chỉ bổ sung metadata:

- INV-001, INV-002: thêm `check` cho rule (`checks/L1/no_negative_balance.py`,
  `checks/L1/authz_never_bypassed.py`), thêm `date`, `reversibility`, `rubric`
  và `layer_confirmed_by`.
- PRN-001: thêm `date`, `rubric` và `layer_confirmed_by`.

Giá trị `layer_confirmed_by` của cả ba đang ghi rõ là dữ liệu mẫu, chưa có
người xác nhận thật.

## Phương án đã cân nhắc

- Xóa dữ liệu mẫu ở L1, L2: loại vì khi đó không còn gì để chạy thử check L1,
  waiver và phát hiện xung đột.
- Nới yêu cầu cho dữ liệu mẫu: loại vì tạo ra một đường tắt mà quyết định thật
  cũng dùng được.

## Hệ quả

- Không quyết định nào ở layer cao hơn bị ảnh hưởng, vì giá trị các rule giữ
  nguyên (xem `generated/precedence-graph.md`).
- Thêm hai check mới trong `checks/L1/`.
- Khi thay dữ liệu mẫu bằng quyết định thật, cần người có thẩm quyền xác nhận
  layer thật và ghi tên vào `layer_confirmed_by`.
