<!-- Sinh tự động bởi tools/decisions_generate.py. Không sửa tay. -->

# Quy tắc hiệu lực: product

Lĩnh vực của module: api.

Khi hai rule mâu thuẫn, layer thấp hơn thắng. File này đã áp dụng thứ tự ưu tiên đó, nên chỉ cần đọc bảng dưới.

## Đang hiệu lực (17)

| Layer | Subject | Yêu cầu | Rule | Ghi chú |
| --- | --- | --- | --- | --- |
| L1 | `money.split.total` | MUST `tổng các phần bằng đúng số tiền gốc` | `INV-003.R1` | — |
| L3 | `api.write.auto_retry` | MUST_NOT | `STD-API-014.R2` | — |
| L3 | `api.write.duplicate_submission` | MUST `không sinh dữ liệu trùng` | `STD-API-014.R1` | — |
| L3 | `data.audit.atomicity` | MUST `thay đổi và bản ghi truy vết cùng thành công hoặc cùng không` | `STD-DATA-001.R2` | — |
| L3 | `data.audit.change_record` | MUST `người thực hiện, thời điểm, giá trị trước và sau` | `STD-DATA-001.R1` | — |
| L3 | `data.audit.record_condition` | MUST `chỉ ghi khi giá trị thật sự đổi` | `STD-DATA-001.R3` | — |
| L3 | `data.concurrency.stale_write` | MUST `từ chối và yêu cầu tải lại` | `STD-DATA-002.R1` | — |
| L3 | `data.time.business_timezone` | VALUE `giờ Việt Nam` | `STD-DATA-004.R1` | — |
| L3 | `money.amount.storage_type` | MUST `số thập phân chính xác` | `STD-DATA-003.R1` | — |
| L3 | `money.amount.unit` | VALUE `đồng nguyên khi ghi sổ, trừ ngoại lệ ghi trong phần mô tả` | `STD-DATA-003.R2` | — |
| L3 | `money.price.below_floor` | MUST_NOT | `STD-ORD-001.R3` | — |
| L3 | `orders.line.product_snapshot` | MUST `tên, giá, VAT, giá sàn, hoa hồng` | `STD-ORD-001.R2` | — |
| L3 | `product.selection.allowed_status` | VALUE `chỉ sản phẩm đang bán` | `STD-ORD-001.R1` | — |
| L4 | `money.price.change_approval` | VALUE `không cần duyệt` | `SPEC-PRD-001.R3` | — |
| L4 | `money.price.rounding` | VALUE `half-up về đồng, tính trên từng sản phẩm` | `SPEC-PRD-001.R2` | — |
| L4 | `money.price.tax_basis` | VALUE `chưa gồm VAT` | `SPEC-PRD-001.R1` | — |
| L4 | `product.deletion.mode` | VALUE `xoá mềm` | `SPEC-PRD-001.R5` | — |
