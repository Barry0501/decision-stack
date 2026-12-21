<!-- Sinh tự động bởi tools/decisions_generate.py. Không sửa tay. -->

# Quy tắc hiệu lực: orders

Lĩnh vực của module: api, web-console, mobile.

Khi hai rule mâu thuẫn, layer thấp hơn thắng. File này đã áp dụng thứ tự ưu tiên đó, nên chỉ cần đọc bảng dưới.

## Đang hiệu lực (11)

| Layer | Subject | Yêu cầu | Rule | Check | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| L1 | `auth.authorization.bypass` | MUST_NOT | `INV-002.R1` | `checks/L1/authz_never_bypassed.py` | — |
| L1 | `money.balance.minimum` | VALUE `0` | `INV-001.R1` | `checks/L1/no_negative_balance.py` | — |
| L2 | `auth.permission.default` | VALUE `deny` | `PRN-001.R1` | — | — |
| L3 | `api.error.format` | MUST `RFC7807 problem+json` | `STD-API-012.R1` | `checks/L3/api_error_format.py` | Miễn cho `LOC-ORD-022.R1` theo WVR-2026-007 đến 2027-06-30 |
| L3 | `auth.resource.existence_disclosure` | MUST_NOT | `STD-API-013.R1` | — | — |
| L3 | `ui.destructive_action.confirmation` | MUST `nhập tên đối tượng để xác nhận` | `STD-UI-003.R1` | — | — |
| L3 | `ui.destructive_action.warning` | MUST `nêu rõ thứ sẽ mất` | `STD-UI-003.R2` | — | — |
| L4 | `orders.approval.approver_role` | VALUE `manager` | `SPEC-ORD-004.R1` | — | — |
| L4 | `orders.approval.edit_while_submitted` | VALUE `quay về draft` | `SPEC-ORD-004.R3` | — | — |
| L4 | `orders.approval.self_approval` | MUST_NOT | `SPEC-ORD-004.R2` | — | — |
| L5 | `api.error.format` | VALUE `legacy {code, message}, chỉ tại GET /orders/export` | `LOC-ORD-022.R1` | — | Có hiệu lực nhờ waiver WVR-2026-007 (hết hạn 2027-06-30), lệch khỏi `STD-API-012.R1` |
