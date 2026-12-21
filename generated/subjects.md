<!-- Sinh tự động bởi tools/decisions_generate.py. Không sửa tay. -->

# Danh mục subject

Nguồn: `subjects.yml`. Trước khi thêm subject mới, tìm ở đây xem đã có tên tương đương chưa. Hai rule chỉ được so xung đột khi dùng cùng một subject.

## `api`

Hợp đồng API giữa các hệ thống.

| Subject | Điều chỉnh | Giá trị | Rule đang dùng | Không dùng tên |
| --- | --- | --- | --- | --- |
| `api.error.format` | Định dạng thân response khi API trả lỗi 4xx hoặc 5xx | tự do | `STD-API-012.R1` (L3), `LOC-ORD-022.R1` (L5) | `api.errors.format`, `api.error.schema`, `api.error_format` |

## `auth` (nhạy cảm)

Xác thực, phân quyền, phiên đăng nhập, token.

| Subject | Điều chỉnh | Giá trị | Rule đang dùng | Không dùng tên |
| --- | --- | --- | --- | --- |
| `auth.authorization.bypass` | Việc truy cập dữ liệu mà không đi qua lớp kiểm tra phân quyền | tự do | `INV-002.R1` (L1) | `auth.authz.bypass`, `auth.permission.bypass` |
| `auth.permission.default` | Kết quả phân quyền khi không có quyền nào được cấp tường minh | `deny`, `allow` | `PRN-001.R1` (L2) | `auth.default_permission`, `auth.authorization.default` |
| `auth.resource.existence_disclosure` | Việc response cho biết một tài nguyên có tồn tại với người không có quyền xem nó | tự do | `STD-API-013.R1` (L3) | `auth.resource.enumeration`, `api.error.existence_leak` |

## `legal` (nhạy cảm)

Nghĩa vụ pháp lý và tuân thủ.

Chưa có subject nào.

## `money` (nhạy cảm)

Tiền, số dư, giao dịch, hóa đơn.

| Subject | Điều chỉnh | Giá trị | Rule đang dùng | Không dùng tên |
| --- | --- | --- | --- | --- |
| `money.balance.minimum` | Giá trị nhỏ nhất cho phép của số dư tài khoản | tự do | `INV-001.R1` (L1) | `money.balance.min`, `money.account.min_balance` |

## `orders`

Nghiệp vụ của module đơn hàng.

| Subject | Điều chỉnh | Giá trị | Rule đang dùng | Không dùng tên |
| --- | --- | --- | --- | --- |
| `orders.approval.approver_role` | Role được phép duyệt đơn hàng | tự do | `SPEC-ORD-004.R1` (L4) | `orders.approval.role` |
| `orders.approval.edit_while_submitted` | Trạng thái của đơn hàng sau khi bị sửa trong lúc đang chờ duyệt | tự do | `SPEC-ORD-004.R3` (L4) | `orders.approval.edit_pending`, `orders.state.edit_submitted` |
| `orders.approval.self_approval` | Việc người tạo đơn tự duyệt đơn của chính mình | tự do | `SPEC-ORD-004.R2` (L4) | — |

## `pii` (nhạy cảm)

Dữ liệu cá nhân của người dùng.

Chưa có subject nào.

## `ui`

Hành vi giao diện dùng chung cho web console và mobile.

| Subject | Điều chỉnh | Giá trị | Rule đang dùng | Không dùng tên |
| --- | --- | --- | --- | --- |
| `ui.destructive_action.confirmation` | Cách xác nhận trước một thao tác không hoàn tác được | tự do | `STD-UI-003.R1` (L3) | `ui.delete.confirmation`, `ui.destructive.confirm` |
| `ui.destructive_action.warning` | Nội dung cảnh báo hiển thị trước một thao tác không hoàn tác được | tự do | `STD-UI-003.R2` (L3) | `ui.destructive_action.message` |
