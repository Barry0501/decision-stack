---
id: INV-001
title: Số dư không bao giờ âm
layer: 1
status: accepted
date: 2026-01-15
owners: [architecture]
scope: ['*']
review_by: 2027-12-31
reversibility: hard
layer_confirmed_by: mẫu (chưa có người xác nhận thật)
rubric:
  harmful_if_violated: true
  machine_checkable: true
  cross_module_guidance: false
  shared_convention: false
  single_module_behavior: false
rules:
  - id: INV-001.R1
    subject: money.balance.minimum
    modality: VALUE
    value: 0
    check: checks/L1/no_negative_balance.py
---

> Quyết định mẫu, dùng để chạy thử validator. Thay bằng quyết định thật của dự án.

Số dư của mọi tài khoản luôn lớn hơn hoặc bằng 0, bất kể luồng nghiệp vụ nào.
Vi phạm là hỏng dữ liệu tài chính, nên không có ngoại lệ (waiver).
