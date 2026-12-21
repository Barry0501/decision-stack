---
id: INV-002
title: Phân quyền không bao giờ bị bypass
layer: 1
status: accepted
date: 2026-01-15
owners: [architecture, security]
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
  - id: INV-002.R1
    subject: auth.authorization.bypass
    modality: MUST_NOT
    check: checks/L1/authz_never_bypassed.py
---

> Quyết định mẫu, dùng để chạy thử validator.

Mọi request truy cập dữ liệu đều đi qua lớp kiểm tra phân quyền. Không có
đường tắt cho admin, job nội bộ hay môi trường test.

Endpoint công khai có chủ đích (đăng nhập, health check) không trả dữ liệu cần
phân quyền nên nằm ngoài invariant này, với điều kiện được đánh dấu tường minh
bằng `x-public: true` trong file OpenAPI. Endpoint không đánh dấu mà thiếu yêu
cầu xác thực là vi phạm.

Giới hạn của check: `checks/L1/authz_never_bypassed.py` chỉ xác nhận mọi
operation có khai yêu cầu xác thực. Nó chưa kiểm tra logic phân quyền bên trong
từng handler.
