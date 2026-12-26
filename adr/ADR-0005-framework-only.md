# ADR-0005: Kho chỉ giữ khung, gỡ nội dung nghiệp vụ

- Trạng thái: chấp nhận
- Ngày: 2026-12-26
- Người quyết định: Barry0501
- Quyết định bị ảnh hưởng: INV-003

## Bối cảnh

Spec Product, các chuẩn đi kèm và INV-003 là nội dung của PartnerHub
(`pikachu_backend`). PartnerHub đã có `decision-stack/` riêng, nên giữ ở đây
thành hai bản dễ lệch nhau.

## Quyết định

Gỡ INV-003, STD-API-014, STD-ORD-001, STD-DATA-001..004 và SPEC-PRD-001. Gỡ
toàn bộ subject, hai namespace `orders`, `product` và hai module cùng tên.

## Phương án đã cân nhắc

Giữ làm ví dụ: loại vì quyết định `accepted` vẫn có hiệu lực trong effective
rules. ADR cũ được giữ làm lịch sử.

## Hệ quả

- Kho không còn quyết định và module nào, `generated/effective-rules/` trống.
- Bản đang dùng nằm ở PartnerHub; ở đó INV-003 của kho này mang ID INV-006.
