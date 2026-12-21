---
id: STD-API-012
title: Định dạng lỗi API
layer: 3
status: accepted
date: 2026-03-10
owners: [platform-team]
scope: [api]
depends_on: [INV-002, PRN-001]
review_by: 2027-06-30
rubric:
  harmful_if_violated: false
  machine_checkable: true
  cross_module_guidance: false
  shared_convention: true
  single_module_behavior: false
rules:
  - id: STD-API-012.R1
    subject: api.error.format
    modality: MUST
    value: RFC7807 problem+json
    check: checks/L3/api_error_format.py
---

> Quyết định mẫu, dùng để chạy thử validator.

Mọi API trả lỗi theo RFC 7807 (`application/problem+json`).

Việc lỗi phân quyền không được tiết lộ sự tồn tại của tài nguyên là một yêu cầu
riêng, xem `STD-API-013`.
