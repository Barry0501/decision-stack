# ADR-NNNN: <tiêu đề ngắn>

- Trạng thái: đề xuất | chấp nhận | từ chối
- Ngày: YYYY-MM-DD
- Người quyết định: <tên>
- Quyết định bị ảnh hưởng: <ID, ví dụ INV-001, PRN-001>

Sao chép file này thành `adr/ADR-NNNN-<tên-ngắn>.md`. PR sửa L1 hoặc L2 bắt
buộc kèm một ADR nhắc tới ID của từng quyết định bị sửa.

## Bối cảnh

Vấn đề gì khiến phải sửa một quyết định ở layer thấp? Vì sao không giải quyết
được bằng quyết định ở layer cao hơn hoặc bằng waiver có thời hạn?

## Quyết định

Thay đổi cụ thể: thêm, sửa hay bỏ rule nào, giá trị cũ và mới.

## Phương án đã cân nhắc

Các lựa chọn khác và lý do không chọn.

## Hệ quả

- Quyết định nào ở layer cao hơn bị ảnh hưởng (xem `generated/precedence-graph.md`)?
- Check nào phải thêm hoặc sửa?
- Code nào phải đổi, và ai làm?
