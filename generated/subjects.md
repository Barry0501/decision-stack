<!-- Sinh tự động bởi tools/decisions_generate.py. Không sửa tay. -->

# Danh mục subject

Nguồn: `subjects.yml`. Trước khi thêm subject mới, tìm ở đây xem đã có tên tương đương chưa. Hai rule chỉ được so xung đột khi dùng cùng một subject.

## `api`

Hợp đồng API giữa các hệ thống.

| Subject | Điều chỉnh | Giá trị | Rule đang dùng | Không dùng tên |
| --- | --- | --- | --- | --- |
| `api.write.auto_retry` | Việc hệ thống tự thử lại một thao tác ghi | tự do | `STD-API-014.R2` (L3) | — |
| `api.write.duplicate_submission` | Kết quả khi cùng một thao tác ghi được gửi lại | tự do | `STD-API-014.R1` (L3) | — |

## `auth` (nhạy cảm)

Xác thực, phân quyền, phiên đăng nhập, token.

Chưa có subject nào.

## `data`

Quy ước ghi và lưu dữ liệu dùng chung.

| Subject | Điều chỉnh | Giá trị | Rule đang dùng | Không dùng tên |
| --- | --- | --- | --- | --- |
| `data.audit.atomicity` | Quan hệ thành công giữa thay đổi dữ liệu và bản ghi truy vết | tự do | `STD-DATA-001.R2` (L3) | — |
| `data.audit.change_record` | Thông tin phải ghi lại khi dữ liệu bị thay đổi | tự do | `STD-DATA-001.R1` (L3) | — |
| `data.audit.record_condition` | Khi nào thì ghi một bản ghi truy vết | tự do | `STD-DATA-001.R3` (L3) | — |
| `data.concurrency.stale_write` | Cách xử lý thao tác sửa dựa trên phiên bản cũ của dữ liệu | tự do | `STD-DATA-002.R1` (L3) | — |
| `data.time.business_timezone` | Múi giờ dùng để tính ngày và giờ nghiệp vụ | tự do | `STD-DATA-004.R1` (L3) | — |

## `legal` (nhạy cảm)

Nghĩa vụ pháp lý và tuân thủ.

Chưa có subject nào.

## `money` (nhạy cảm)

Tiền, số dư, giao dịch, hóa đơn.

| Subject | Điều chỉnh | Giá trị | Rule đang dùng | Không dùng tên |
| --- | --- | --- | --- | --- |
| `money.amount.storage_type` | Kiểu dữ liệu dùng để lưu số tiền | tự do | `STD-DATA-003.R1` (L3) | — |
| `money.amount.unit` | Đơn vị nhỏ nhất của số tiền được ghi sổ | tự do | `STD-DATA-003.R2` (L3) | — |
| `money.price.below_floor` | Việc bán một sản phẩm với giá thấp hơn giá sàn | tự do | `STD-ORD-001.R3` (L3) | — |
| `money.price.change_approval` | Việc đổi giá có cần người duyệt hay không | tự do | `SPEC-PRD-001.R3` (L4) | `product.price.change_approval` |
| `money.price.rounding` | Cách làm tròn giá gồm VAT | tự do | `SPEC-PRD-001.R2` (L4) | `product.price.rounding` |
| `money.price.tax_basis` | Giá niêm yết đã gồm hay chưa gồm VAT | tự do | `SPEC-PRD-001.R1` (L4) | `product.price.tax_basis` |
| `money.split.total` | Tổng các phần sau khi chia một số tiền | tự do | `INV-003.R1` (L1) | — |

## `orders`

Nghiệp vụ của module đơn hàng.

| Subject | Điều chỉnh | Giá trị | Rule đang dùng | Không dùng tên |
| --- | --- | --- | --- | --- |
| `orders.line.product_snapshot` | Thông tin sản phẩm được chụp lại vào dòng đơn hàng | tự do | `STD-ORD-001.R2` (L3) | — |

## `pii` (nhạy cảm)

Dữ liệu cá nhân của người dùng.

Chưa có subject nào.

## `product`

Nghiệp vụ của module sản phẩm.

| Subject | Điều chỉnh | Giá trị | Rule đang dùng | Không dùng tên |
| --- | --- | --- | --- | --- |
| `product.deletion.mode` | Cách xoá một sản phẩm | tự do | `SPEC-PRD-001.R5` (L4) | — |
| `product.selection.allowed_status` | Trạng thái sản phẩm được chọn mới cho lead và đơn | tự do | `STD-ORD-001.R1` (L3) | — |

## `ui`

Hành vi giao diện dùng chung cho web console và mobile.

Chưa có subject nào.
