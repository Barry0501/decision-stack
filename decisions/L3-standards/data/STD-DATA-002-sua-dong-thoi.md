---
id: STD-DATA-002
title: Sửa đồng thời trên cùng bản ghi
layer: 3
status: accepted
date: 2026-12-23
owners: [platform-team]
scope: ['*']
review_by: 2027-06-30
rubric:
  harmful_if_violated: false
  machine_checkable: true
  cross_module_guidance: false
  shared_convention: true
  single_module_behavior: false
rules:
  - id: STD-DATA-002.R1
    subject: data.concurrency.stale_write
    modality: MUST
    value: từ chối và yêu cầu tải lại
---

> Tách từ `SPEC-PRD-001` mục 3.2.

Thao tác sửa dựa trên phiên bản cũ bị từ chối và người dùng được yêu cầu tải
lại. Dữ liệu người lưu trước còn nguyên.
