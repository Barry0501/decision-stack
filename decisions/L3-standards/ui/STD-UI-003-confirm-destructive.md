---
id: STD-UI-003
title: Xác nhận thao tác phá hủy
layer: 3
status: accepted
date: 2026-03-10
owners: [design-system]
scope: [web-console, mobile]
depends_on: [PRN-001]
review_by: 2027-06-30
rubric:
  harmful_if_violated: false
  machine_checkable: false
  cross_module_guidance: false
  shared_convention: true
  single_module_behavior: false
rules:
  - id: STD-UI-003.R1
    subject: ui.destructive_action.confirmation
    modality: MUST
    value: nhập tên đối tượng, hoặc số lượng khi xoá nhiều, để xác nhận
  - id: STD-UI-003.R2
    subject: ui.destructive_action.warning
    modality: MUST
    value: nêu rõ thứ sẽ mất
---

> Quyết định mẫu, dùng để chạy thử validator.

Thao tác không hoàn tác được (xóa dự án, thu hồi quyền) phải có bước xác nhận
có ma sát: người dùng nhập tên đối tượng, và thông báo nêu rõ thứ sẽ mất.
Khi một thao tác xoá nhiều đối tượng cùng lúc, người dùng nhập đúng số đối tượng
đang chọn thay cho tên.
