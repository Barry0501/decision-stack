---
id: STD-API-014
title: Gửi lại thao tác ghi không tạo trùng
layer: 3
status: accepted
date: 2026-12-23
owners: [platform-team]
scope: [api]
review_by: 2027-06-30
rubric:
  harmful_if_violated: false
  machine_checkable: true
  cross_module_guidance: false
  shared_convention: true
  single_module_behavior: false
rules:
  - id: STD-API-014.R1
    subject: api.write.duplicate_submission
    modality: MUST
    value: không sinh dữ liệu trùng
  - id: STD-API-014.R2
    subject: api.write.auto_retry
    modality: MUST_NOT
---

> Tách từ `SPEC-PRD-001` mục 3.3.

Gửi lại cùng một thao tác tạo hoặc import không sinh dữ liệu trùng. Hệ thống
không tự thử lại thao tác ghi.
