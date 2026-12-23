---
id: STD-ORD-001
title: Hợp đồng sản phẩm trong đơn hàng
layer: 3
status: accepted
date: 2026-12-23
owners: [orders-team, product-team]
scope: [orders, product]
depends_on: [STD-DATA-003]
review_by: 2027-06-30
layer_confirmed_by: Tung Duong
rubric:
  harmful_if_violated: false
  machine_checkable: true
  cross_module_guidance: false
  shared_convention: true
  single_module_behavior: false
rules:
  - id: STD-ORD-001.R1
    subject: product.selection.allowed_status
    modality: VALUE
    value: chỉ sản phẩm đang bán
  - id: STD-ORD-001.R2
    subject: orders.line.product_snapshot
    modality: MUST
    value: tên, giá, VAT, giá sàn, hoa hồng
  - id: STD-ORD-001.R3
    subject: money.price.below_floor
    modality: MUST_NOT
---

> Tách từ `SPEC-PRD-001` mục 3.3.

Đơn hàng chỉ thêm được sản phẩm đang bán. Khi thêm, đơn chụp lại tên, giá, VAT,
giá sàn và hoa hồng của sản phẩm, nên thay đổi sau đó ở product không đổi đơn
đã lập. Không bán dưới giá sàn.
