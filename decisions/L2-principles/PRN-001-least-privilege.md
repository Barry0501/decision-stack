---
id: PRN-001
title: Least privilege
layer: 2
status: accepted
date: 2026-02-01
owners: [architecture]
scope: ['*']
depends_on: [INV-002]
review_by: 2027-06-30
layer_confirmed_by: mẫu (chưa có người xác nhận thật)
rubric:
  harmful_if_violated: false
  machine_checkable: true
  cross_module_guidance: true
  shared_convention: false
  single_module_behavior: false
rules:
  - id: PRN-001.R1
    subject: auth.permission.default
    modality: VALUE
    value: deny
---

> Quyết định mẫu, dùng để chạy thử validator.

Mỗi actor chỉ được cấp đúng quyền cần cho việc của mình. Mặc định là từ chối,
quyền được cấp tường minh.

Còn mở: rule `PRN-001.R1` (mặc định từ chối) cụ thể và kiểm chứng được bằng
máy, khác với phần nguyên tắc ở trên. Người duyệt cần quyết định có tách nó
thành một invariant L1 hay không.
