<!-- Sinh tự động bởi tools/decisions_generate.py. Không sửa tay. -->

# Độ phủ check

3/11 rule đang hiệu lực có check tự động trong repo này. Rule còn lại ở layer bắt buộc phải được một test trong repo code gắn annotation `@rule`; `tools/run_checks.py --target <code> --module <module>` kiểm tra việc đó.

| Layer | Rule | Subject | Check |
| --- | --- | --- | --- |
| L1 | `INV-001.R1` | `money.balance.minimum` | `checks/L1/no_negative_balance.py` |
| L1 | `INV-002.R1` | `auth.authorization.bypass` | `checks/L1/authz_never_bypassed.py` |
| L2 | `PRN-001.R1` | `auth.permission.default` | cần test gắn `@rule PRN-001.R1` trong code |
| L3 | `STD-API-012.R1` | `api.error.format` | `checks/L3/api_error_format.py` |
| L3 | `STD-API-013.R1` | `auth.resource.existence_disclosure` | cần test gắn `@rule STD-API-013.R1` trong code |
| L3 | `STD-UI-003.R1` | `ui.destructive_action.confirmation` | cần test gắn `@rule STD-UI-003.R1` trong code |
| L3 | `STD-UI-003.R2` | `ui.destructive_action.warning` | cần test gắn `@rule STD-UI-003.R2` trong code |
| L4 | `SPEC-ORD-004.R1` | `orders.approval.approver_role` | cần test gắn `@rule SPEC-ORD-004.R1` trong code |
| L4 | `SPEC-ORD-004.R2` | `orders.approval.self_approval` | cần test gắn `@rule SPEC-ORD-004.R2` trong code |
| L4 | `SPEC-ORD-004.R3` | `orders.approval.edit_while_submitted` | cần test gắn `@rule SPEC-ORD-004.R3` trong code |
| L5 | `LOC-ORD-022.R1` | `api.error.format` | không bắt buộc |

## Check không gắn rule nào

Không có.
