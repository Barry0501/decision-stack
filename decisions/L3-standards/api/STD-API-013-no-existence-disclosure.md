---
id: STD-API-013
title: Lỗi phân quyền không tiết lộ sự tồn tại của tài nguyên
layer: 3
status: accepted
date: 2026-12-21
owners: [platform-team]
scope: [api]
depends_on: [INV-002, PRN-001]
review_by: 2027-06-30
layer_confirmed_by: mẫu (chưa có người xác nhận thật)
rubric:
  harmful_if_violated: false
  machine_checkable: true
  cross_module_guidance: false
  shared_convention: true
  single_module_behavior: false
rules:
  - id: STD-API-013.R1
    subject: auth.resource.existence_disclosure
    modality: MUST_NOT
---

> Quyết định mẫu, tách ra từ `STD-API-012`.

Khi người gọi không có quyền xem một tài nguyên, API trả `404` giống hệt
trường hợp tài nguyên không tồn tại, thay vì `403`. Nhờ vậy người gọi không dò
được ID nào đang có dữ liệu.

Trường hợp không tính là tiết lộ: người gọi đã được hệ thống cho thấy chính
tài nguyên đó, ví dụ sản phẩm trong bảng giá. Khi họ mở phần không có quyền
xem, API được trả `403`.

Rubric ghi `harmful_if_violated: false` vì mức hại phụ thuộc ngữ cảnh: với tài
nguyên mà sự tồn tại vốn công khai, trả `403` không lộ thêm gì. Subject thuộc
namespace nhạy cảm `auth`, nên layer của quyết định này cần người xác nhận.
