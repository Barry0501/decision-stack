---
id: STD-DATA-003
title: Kiểu lưu số tiền
layer: 3
status: accepted
date: 2026-12-23
owners: [Barry0501]
scope: ['*']
depends_on: [INV-003]
layer_confirmed_by: Tung Duong
rubric:
  harmful_if_violated: false
  machine_checkable: true
  cross_module_guidance: false
  shared_convention: true
  single_module_behavior: false
rules:
  - id: STD-DATA-003.R1
    subject: money.amount.storage_type
    modality: MUST
    value: số thập phân chính xác
  - id: STD-DATA-003.R2
    subject: money.amount.unit
    modality: VALUE
    value: đồng nguyên khi ghi sổ, trừ ngoại lệ ghi trong phần mô tả
---

> Câu đầu tách từ `SPEC-PRD-001` mục 3.1. Phần đồng nguyên và ngoại lệ là
> quyết định chung, không lấy từ spec đó.

Tiền lưu dạng số thập phân chính xác, không dùng số thực dấu phẩy động.

Số tiền VND được ghi sổ là đồng nguyên.

Ngoại lệ, được phép có phần thập phân:

1. **Kết quả trung gian** khi chia tiền hoặc nhân tỷ lệ (chia hoa hồng, tách
   VAT). Phải quy về đồng nguyên trước khi ghi sổ. Tổng các phần sau khi chia
   theo `INV-003`.
2. **Tiền đã chi và dòng nhập gốc trong quá khứ** có số lẻ. Giữ nguyên, không
   sửa. Số ghi sổ là số gốc cộng khoản điều chỉnh, và phải là đồng nguyên.
   Khoản chi và dòng nhập mới phải là đồng nguyên.
3. **Giá tối thiểu của sản phẩm** (`SPEC-PRD-001`, `PRD-RULE-09`), kể cả bản
   chụp giá sàn trên đơn hàng.

Tỷ lệ phần trăm (VAT, hoa hồng) không phải số tiền và được có tối đa 2 số lẻ.
