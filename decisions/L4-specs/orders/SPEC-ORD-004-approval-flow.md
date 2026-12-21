---
id: SPEC-ORD-004
title: Luồng duyệt đơn hàng
layer: 4
status: accepted
owners: [orders-team]
scope: [orders]
depends_on: [INV-002, STD-API-012]
review_by: 2027-03-31
rules:
  - id: SPEC-ORD-004.R1
    subject: orders.approval.approver_role
    modality: VALUE
    value: manager
  - id: SPEC-ORD-004.R2
    subject: orders.approval.self_approval
    modality: MUST_NOT
---

> Quyết định mẫu, dùng để chạy thử validator.

Đơn hàng đi qua các trạng thái `draft -> submitted -> approved | rejected`.
Chỉ role `manager` được duyệt, và người tạo đơn không được tự duyệt đơn của mình.
