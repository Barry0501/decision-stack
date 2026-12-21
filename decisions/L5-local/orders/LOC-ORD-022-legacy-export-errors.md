---
id: LOC-ORD-022
title: Endpoint export cũ giữ định dạng lỗi cũ
layer: 5
status: accepted
date: 2026-11-30
owners: [orders-team]
scope: [orders]
depends_on: [SPEC-ORD-004, STD-API-012]
review_by: 2027-06-30
reversibility: easy
rubric:
  harmful_if_violated: false
  machine_checkable: false
  cross_module_guidance: false
  shared_convention: false
  single_module_behavior: false
rules:
  - id: LOC-ORD-022.R1
    subject: api.error.format
    modality: VALUE
    value: 'legacy {code, message}, chỉ tại GET /orders/export'
---

> Quyết định mẫu, dùng để minh họa một rule lệch chuẩn có waiver.

Endpoint `GET /orders/export` vẫn trả lỗi dạng `{code, message}` vì đối tác
tích hợp chưa chuyển sang RFC 7807. Rule này mâu thuẫn với `STD-API-012.R1`,
nên chỉ có hiệu lực nhờ waiver `WVR-2026-007` và hết hiệu lực cùng waiver đó.

Ngoại lệ chỉ áp dụng cho đúng endpoint này. Mọi API khác của module đơn hàng
vẫn theo `STD-API-012`. Scope của rule là cả module vì mô hình chưa có mức nhỏ
hơn module, nên giới hạn được ghi trong `value` của rule và `reason` của waiver.
