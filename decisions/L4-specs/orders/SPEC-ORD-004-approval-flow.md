---
id: SPEC-ORD-004
title: Luồng duyệt đơn hàng
layer: 4
status: accepted
date: 2026-05-20
owners: [orders-team]
scope: [orders]
depends_on: [INV-002, STD-API-012]
review_by: 2027-03-31
rubric:
  harmful_if_violated: false
  machine_checkable: false
  cross_module_guidance: false
  shared_convention: false
  single_module_behavior: true
rules:
  - id: SPEC-ORD-004.R1
    subject: orders.approval.approver_role
    modality: VALUE
    value: manager
  - id: SPEC-ORD-004.R2
    subject: orders.approval.self_approval
    modality: MUST_NOT
  - id: SPEC-ORD-004.R3
    subject: orders.approval.edit_while_submitted
    modality: VALUE
    value: quay về draft
---

> Quyết định mẫu, dùng để chạy thử validator.

Đơn hàng đi qua các trạng thái `draft -> submitted -> approved | rejected`.
Chỉ role `manager` được duyệt, và người tạo đơn không được tự duyệt đơn của mình.

Nếu đơn bị sửa khi đang ở trạng thái `submitted`, đơn quay về `draft`
(`submitted -> draft`) và phải gửi duyệt lại.
