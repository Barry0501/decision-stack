---
id: PRN-001
title: Least privilege
layer: 2
status: accepted
owners: [architecture]
scope: ["*"]
depends_on: [INV-002]
review_by: 2027-06-30
rules:
  - id: PRN-001.R1
    subject: auth.permission.default
    modality: VALUE
    value: deny
---

> Quyết định mẫu, dùng để chạy thử validator.

Mỗi actor chỉ được cấp đúng quyền cần cho việc của mình. Mặc định là từ chối,
quyền được cấp tường minh.
