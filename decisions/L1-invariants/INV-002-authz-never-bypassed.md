---
id: INV-002
title: Phân quyền không bao giờ bị bypass
layer: 1
status: accepted
owners: [architecture, security]
scope: ["*"]
review_by: 2027-12-31
rules:
  - id: INV-002.R1
    subject: auth.authorization.bypass
    modality: MUST_NOT
---

> Quyết định mẫu, dùng để chạy thử validator.

Mọi request truy cập dữ liệu đều đi qua lớp kiểm tra phân quyền. Không có
đường tắt cho admin, job nội bộ hay môi trường test.
