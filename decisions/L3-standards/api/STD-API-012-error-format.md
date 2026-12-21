---
id: STD-API-012
title: Định dạng lỗi API
layer: 3
status: accepted
owners: [platform-team]
scope: [api]
depends_on: [INV-002, PRN-001]
review_by: 2027-06-30
rules:
  - id: STD-API-012.R1
    subject: api.error.format
    modality: MUST
    value: "RFC7807 problem+json"
---

> Quyết định mẫu, dùng để chạy thử validator.

Mọi API trả lỗi theo RFC 7807 (`application/problem+json`). Lỗi phân quyền
không được tiết lộ sự tồn tại của tài nguyên mà người gọi không có quyền xem.
