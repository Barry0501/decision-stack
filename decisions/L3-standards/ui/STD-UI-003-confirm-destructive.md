---
id: STD-UI-003
title: Xác nhận thao tác phá hủy
layer: 3
status: accepted
owners: [design-system]
scope: [web-console, mobile]
depends_on: [PRN-001]
review_by: 2027-06-30
rules:
  - id: STD-UI-003.R1
    subject: ui.destructive_action.confirmation
    modality: MUST
    value: "nhập tên đối tượng để xác nhận"
---

> Quyết định mẫu, dùng để chạy thử validator.

Thao tác không hoàn tác được (xóa dự án, thu hồi quyền) phải có bước xác nhận
có ma sát: người dùng nhập tên đối tượng, và thông báo nêu rõ thứ sẽ mất.
