---
id: INV-003
title: Chia tiền không làm đổi tổng
layer: 1
status: accepted
date: 2026-12-23
owners: [architecture]
scope: ['*']
review_by: 2027-12-31
reversibility: hard
layer_confirmed_by: Tung Duong
rubric:
  harmful_if_violated: true
  machine_checkable: true
  cross_module_guidance: false
  shared_convention: false
  single_module_behavior: false
rules:
  - id: INV-003.R1
    subject: money.split.total
    modality: MUST
    value: tổng các phần bằng đúng số tiền gốc
---

Khi một số tiền được chia thành nhiều phần (chia hoa hồng, tách VAT), tổng các
phần sau khi chia bằng đúng số tiền gốc. Lệch dù một đồng là sai sổ, nên không
có ngoại lệ (waiver).
