# ADR-0003: Thêm invariant chia tiền, nới yêu cầu depends_on

- Trạng thái: chấp nhận
- Ngày: 2026-12-23
- Người quyết định: Tung Duong
- Quyết định bị ảnh hưởng: INV-003

## Bối cảnh

Yêu cầu "tổng các phần sau khi chia bằng đúng số tiền gốc" nằm trong văn xuôi
của STD-DATA-003, ở L3, nên có thể bị waiver miễn. Schema bắt mọi quyết định từ
L2 phải có `depends_on`, khiến một số chuẩn khai liên kết không có nghĩa.

## Quyết định

- Thêm INV-003 (L1) với rule `INV-003.R1`.
- `depends_on` chỉ còn bắt buộc với L4 và L5.

## Phương án đã cân nhắc

- Giữ yêu cầu chia tiền ở L3: loại vì khi đó xin được waiver.
- Giữ nguyên schema: loại vì chấp nhận liên kết giả trong đồ thị phụ thuộc.

## Hệ quả

- STD-DATA-003 phụ thuộc INV-003. Không rule nào ở layer cao mâu thuẫn với INV-003.
