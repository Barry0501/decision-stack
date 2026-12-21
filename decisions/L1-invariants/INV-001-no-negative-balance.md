---
id: INV-001
title: Số dư không bao giờ âm
layer: 1
status: accepted
owners: [architecture]
scope: ["*"]
review_by: 2027-12-31
rules:
  - id: INV-001.R1
    subject: money.balance.minimum
    modality: VALUE
    value: 0
---

> Quyết định mẫu, dùng để chạy thử validator. Thay bằng quyết định thật của dự án.

Số dư của mọi tài khoản luôn lớn hơn hoặc bằng 0, bất kể luồng nghiệp vụ nào.
Vi phạm là hỏng dữ liệu tài chính, nên không có ngoại lệ (waiver).
