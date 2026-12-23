---
id: STD-DATA-001
title: Truy vết thay đổi dữ liệu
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
  - id: STD-DATA-001.R1
    subject: data.audit.change_record
    modality: MUST
    value: người thực hiện, thời điểm, giá trị trước và sau
  - id: STD-DATA-001.R2
    subject: data.audit.atomicity
    modality: MUST
    value: thay đổi và bản ghi truy vết cùng thành công hoặc cùng không
  - id: STD-DATA-001.R3
    subject: data.audit.record_condition
    modality: MUST
    value: chỉ ghi khi giá trị thật sự đổi
---

> Tách từ `SPEC-PRD-001` mục 3.2.

Mọi thay đổi lưu người thực hiện (hoặc "hệ thống"), thời điểm, giá trị trước và
sau. Thay đổi và bản ghi truy vết cùng thành công hoặc cùng không. Chỉ ghi khi
giá trị thật sự đổi.
