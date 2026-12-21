---
id: LOC-ORD-021
title: Đơn bị sửa trong lúc chờ duyệt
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

Nếu đơn bị sửa khi đang ở trạng thái `submitted`, đơn quay về `draft` và phải
gửi duyệt lại. Màn hình duyệt hiện thông báo "Đơn đã thay đổi, vui lòng tải lại".
