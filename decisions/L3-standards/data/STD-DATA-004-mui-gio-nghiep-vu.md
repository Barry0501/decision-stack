---
id: STD-DATA-004
title: Múi giờ nghiệp vụ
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
  - id: STD-DATA-004.R1
    subject: data.time.business_timezone
    modality: VALUE
    value: giờ Việt Nam
---

> Tách từ `SPEC-PRD-001` mục 2.3 và 5.3 (Q5).

Ngày và giờ nghiệp vụ, ví dụ ngày hiệu lực, được tính theo giờ Việt Nam.
