---
id: LOC-ORD-021
title: Thông báo trên màn hình duyệt khi đơn bị sửa
layer: 5
status: accepted
date: 2026-06-02
owners: [orders-team]
scope: [orders]
depends_on: [SPEC-ORD-004]
review_by: 2027-03-31
reversibility: easy
rubric:
  harmful_if_violated: false
  machine_checkable: false
  cross_module_guidance: false
  shared_convention: false
  single_module_behavior: false
---

> Quyết định mẫu, dùng để chạy thử validator.

Khi đơn bị sửa trong lúc chờ duyệt (việc đơn quay về `draft` do
`SPEC-ORD-004.R3` quy định), màn hình duyệt đang mở hiện thông báo
"Đơn đã thay đổi, vui lòng tải lại" và khóa nút duyệt.
