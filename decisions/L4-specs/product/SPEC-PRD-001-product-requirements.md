---
id: SPEC-PRD-001
title: "Product: danh mục, giá, VAT và hoa hồng"
layer: 4
status: accepted
date: 2026-12-23
owners: [product-team]
scope: [product]
depends_on: [INV-002, STD-DATA-001, STD-DATA-002, STD-DATA-003, STD-DATA-004, STD-API-014, STD-UI-003, STD-API-013, STD-ORD-001]
review_by: 2027-06-30
layer_confirmed_by: Tung Duong
rubric:
  harmful_if_violated: false
  machine_checkable: false
  cross_module_guidance: false
  shared_convention: false
  single_module_behavior: true
rules:
  - id: SPEC-PRD-001.R1
    subject: money.price.tax_basis
    modality: VALUE
    value: chưa gồm VAT
  - id: SPEC-PRD-001.R2
    subject: money.price.rounding
    modality: VALUE
    value: half-up về đồng, tính trên từng sản phẩm
  - id: SPEC-PRD-001.R3
    subject: money.price.change_approval
    modality: VALUE
    value: không cần duyệt
  - id: SPEC-PRD-001.R5
    subject: product.deletion.mode
    modality: VALUE
    value: xoá mềm
  - id: SPEC-PRD-001.R6
    subject: money.amount.unit
    modality: VALUE
    value: giá tối thiểu được lẻ, tối đa 2 số thập phân
---

# Product: spec yêu cầu (trước khi code)

- Ngày viết: 2026-12-23
- Tính chất: yêu cầu đã duyệt ngày 2026-12-23. Viết như khi feature chưa có code.
- Nguồn: phạm vi nghiệp vụ lấy từ hệ thống product hiện tại. Cách xử lý là đề xuất, nên có chỗ khác với code đang chạy (xem `product.md`).
- Người đọc: PM, QA và AI. Đây là spec nghiệp vụ, **không phải** thiết kế API: không quy định đường dẫn, mã HTTP hay mã lỗi kỹ thuật.

## 1. Mục đích, phạm vi và thuật ngữ

### 1.1 Vấn đề và người dùng

Giá, VAT và hoa hồng cần một nguồn chung. Nếu mỗi nơi giữ một bảng riêng thì báo giá sai, hoa hồng tính lệch và không biết ai đã đổi giá.

| Người dùng | Cần làm được |
|---|---|
| Quản lý phòng đối tác, quản trị | Khai báo, sửa, ngừng bán, hẹn đổi giá và hoa hồng, nhập hàng loạt |
| Giám đốc, nhân viên phòng đối tác | Tra cứu đầy đủ, xem lịch sử thay đổi |
| Đối tác, CTV, nhân viên nội bộ gửi lead | Xem bảng giá, chọn sản phẩm cho lead |

### 1.2 Trong phạm vi

Danh mục, sản phẩm, trạng thái bán, lịch đổi giá/hoa hồng, bảng giá, import/export Excel, thao tác hàng loạt, lịch sử thay đổi.

### 1.3 Thuật ngữ

| Thuật ngữ | Nghĩa |
|---|---|
| Giá niêm yết | Giá chưa VAT, VND nguyên |
| Giá tối thiểu | Giá sàn chưa VAT khi bán |
| Giá gồm VAT | Tính từ giá niêm yết và VAT, không nhập tay |
| Tỷ lệ hoa hồng | % mặc định của sản phẩm |
| Đang bán / Tạm dừng | Được / không được chọn cho lead và đơn mới |
| Lịch thay đổi | Giá trị mới hẹn áp dụng vào một ngày tương lai |

## 2. Nghiệp vụ

### 2.1 Phân quyền

| Vai trò | Bảng giá | Xem chi tiết và lịch sử | Tạo, import | Sửa, hẹn lịch | Xoá | Export |
|---|---|---|---|---|---|---|
| Quản trị hệ thống | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Quản lý phòng đối tác | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Giám đốc, nhân viên phòng đối tác | ✓ | ✓ | | | | |
| Đối tác, CTV, nội bộ gửi lead | ✓ | | | | | |
| Kế toán | | | | | | |

| Mã | Quy tắc |
|---|---|
| PRD-RULE-01 | Người chỉ xem bảng giá chỉ nhận sản phẩm đang bán, gồm tên, danh mục, giá, VAT, giá gồm VAT, brochure. Hệ thống **không cung cấp** cho họ hoa hồng, giá sàn, ghi chú hợp đồng, lịch; họ cũng không mở được chi tiết sản phẩm |
| PRD-RULE-02 | Tạo và import cần quyền tạo; import ghi đè cần thêm quyền sửa |
| PRD-RULE-03 | Sửa, hẹn lịch, huỷ lịch cần quyền sửa; xoá cần quyền xoá |
| PRD-RULE-04 | Export cần quyền export và quyền xem chi tiết |
| PRD-RULE-05 | Danh mục có quyền xem, tạo, sửa, xoá, export riêng; người xem bảng giá được lấy danh sách chọn danh mục |

Phạm vi dữ liệu: toàn công ty. Quyền phải được kiểm tra ở hệ thống, không chỉ bằng cách ẩn nút.

### 2.2 Vòng đời trạng thái

| Chuyển | Ai | Điều kiện |
|---|---|---|
| (mới) → Tạm dừng | Quyền tạo | Mặc định |
| Tạm dừng → Đang bán | Quyền sửa | Đủ giá, VAT, danh mục, hoa hồng |
| Đang bán → Tạm dừng | Quyền sửa | Không điều kiện |
| Bất kỳ → Đã xoá (mềm) | Quyền xoá | Xem PRD-RULE-19 |
| Lịch: Chờ → Đã áp | Hệ thống | Đến ngày hiệu lực |
| Lịch: Chờ → Đã huỷ | Quyền sửa, hoặc khi xoá sản phẩm | Chỉ lịch đang chờ |
| Lịch: Chờ → Lỗi | Hệ thống | Không áp được, cần người xử lý |

### 2.3 Quy tắc và công thức

| Mã | Quy tắc |
|---|---|
| PRD-RULE-06 | Tên bắt buộc, bỏ khoảng trắng đầu cuối, ≤ 255 ký tự, không trùng trong sản phẩm chưa xoá, **không phân biệt hoa thường** |
| PRD-RULE-07 | Mỗi sản phẩm thuộc đúng một danh mục còn tồn tại |
| PRD-RULE-08 | Giá niêm yết bắt buộc, VND nguyên, tối thiểu 1.000 VND; kiểm tra ở mọi cách nhập (màn hình, import) |
| PRD-RULE-09 | 0 ≤ giá tối thiểu ≤ giá niêm yết; bỏ trống khi tạo thì bằng giá niêm yết. Giá tối thiểu được phép lẻ, tối đa 2 số thập phân (theo waiver `WVR-2026-008`) |
| PRD-RULE-10 | VAT bắt buộc, 0–100, tối đa 2 số lẻ |
| PRD-RULE-11 | Hoa hồng 0–100, tối đa 2 số lẻ, bắt buộc khi Đang bán |
| PRD-RULE-12 | Giá gồm VAT = giá × (1 + VAT/100), làm tròn half-up về đồng, tính trên từng sản phẩm |
| PRD-RULE-13 | Mô tả ≤ 200 **ký tự** (không tính byte). Brochure là link http/https, ≤ 2048 |
| PRD-RULE-14 | Ngày hiệu lực từ ngày mai, theo giờ Việt Nam |
| PRD-RULE-15 | Mỗi sản phẩm tối đa một lịch chờ cho giá và một cho hoa hồng |

| Đầu vào | Kết quả |
|---|---|
| Giá 3.500.000, VAT 10 | Giá gồm VAT 3.850.000 |
| Giá 1.000.001, VAT 10 (1.100.001,1) | 1.100.001 |
| Giá 3.500.005, VAT 10 (3.850.005,5) | 3.850.006 |
| Giá 3.500.000, min 3.000.000, sửa giá thành 2.500.000 | Từ chối, yêu cầu sửa cả giá tối thiểu |

### 2.4 Luồng và ngoại lệ

| Mã | Luồng |
|---|---|
| PRD-RULE-16 | Tạo: nhập thông tin, kiểm tra toàn bộ, lưu. Không hẹn lịch khi tạo |
| PRD-RULE-17 | Sửa: chọn áp ngay hoặc hẹn ngày. Trường không gửi thì giữ nguyên; xoá trắng trường tuỳ chọn thì giá trị bị xoá. Sản phẩm và lịch cùng lưu thành công hoặc cùng không lưu |
| PRD-RULE-18 | Hệ thống kiểm tra lịch đến hạn mỗi giờ; lịch được áp trong vòng 1 giờ sau 00:00 giờ Việt Nam ngày hiệu lực; áp bù khi hệ thống ngừng; một lịch lỗi không chặn lịch khác và được ghi lại lý do |
| PRD-RULE-19 | Xoá: huỷ lịch chờ rồi xoá mềm. Đơn và lead cũ giữ nguyên. Không xoá được danh mục còn sản phẩm |
| PRD-RULE-20 | Xoá và đổi danh mục hàng loạt: 1–500 sản phẩm, báo kết quả từng dòng |
| PRD-RULE-21 | Import: `.xlsx`/`.csv`, ≤ 5 MB, 1–500 dòng; người dùng chọn bỏ qua hoặc ghi đè khi trùng tên; dòng lỗi không chặn dòng đúng; trả số tạo, ghi đè, bỏ qua, lỗi kèm lý do từng dòng |
| PRD-RULE-22 | Đang có lịch chờ thì không sửa ngay được trường đó; phải huỷ lịch trước |
| PRD-RULE-23 | Lead chỉ chọn mới được sản phẩm đang bán. Sản phẩm đã chọn từ trước vẫn giữ trên lead dù sau đó tạm dừng |
| PRD-RULE-24 | Hai người cùng sửa một sản phẩm: người lưu sau, dựa trên dữ liệu cũ, bị từ chối và phải tải lại; dữ liệu người lưu trước giữ nguyên |
| PRD-RULE-25 | Gửi lại cùng một thao tác tạo hoặc import (vd. sau khi mất mạng) không sinh dữ liệu trùng |
| PRD-RULE-26 | Xoá phải qua bước xác nhận (theo `STD-UI-003`). Xoá một sản phẩm hoặc một danh mục: nhập đúng tên. Xoá sản phẩm hàng loạt: nhập đúng số sản phẩm đang chọn. Cảnh báo nêu rõ thứ sẽ mất: sản phẩm hoặc danh mục bị xoá, lịch đang chờ bị huỷ, và chưa có giao diện khôi phục |
| PRD-RULE-27 | Người không có quyền xem chi tiết mà mở chi tiết hoặc lịch sử: nếu sản phẩm đó họ đang thấy trong bảng giá thì báo không đủ quyền; nếu không thì trả lời như sản phẩm không tồn tại (theo `STD-API-013`). Người xem được chi tiết nhưng thiếu quyền sửa, xoá, export thì được báo không đủ quyền |

Ngoại lệ:
- Đổi lịch đã đặt: huỷ rồi đặt lại.
- Xoá nhầm: quản trị khôi phục từ dữ liệu đã xoá mềm, chưa có giao diện.
- Sản phẩm bị Tạm dừng sau khi đã vào lead: lead giữ nguyên, khi lập đơn phải đổi sản phẩm.

Cột import: Tên sản phẩm, Danh mục, Giá niêm yết (chưa gồm VAT), VAT (%), Trạng thái (bắt buộc); Giá tối thiểu, Tỷ lệ hoa hồng (%), Mô tả, Ghi chú hợp đồng (tuỳ chọn). Số chấp nhận dạng Việt Nam `3.500.000`, `1,5`. Trạng thái trống là Tạm dừng; khi ghi đè, ô trạng thái trống giữ trạng thái cũ.

### 2.5 Giao diện

| Màn | Yêu cầu |
|---|---|
| Danh sách sản phẩm | Tìm theo tên, lọc danh mục và trạng thái, sắp xếp, phân trang, chọn nhiều, import, export |
| Chi tiết | Sửa, hẹn lịch, giá trị đang chờ, lịch sử trước/sau |
| Bảng giá | Chỉ sản phẩm đang bán, đúng các trường ở PRD-RULE-01 |
| Danh mục | Tạo, sửa, xoá, số sản phẩm |

Mỗi màn phải có trạng thái đang tải, rỗng và lỗi.

### 2.6 Khác biệt giữa đơn vị

Một catalog và một bộ quy tắc cho toàn công ty, không cấu hình theo đơn vị.

## 3. Dữ liệu và tích hợp

### 3.1 Mô hình dữ liệu

| Thực thể | Trường chính |
|---|---|
| Danh mục | tên (duy nhất), mô tả, ngày xoá |
| Sản phẩm | tên, danh mục, giá, giá tối thiểu, VAT, hoa hồng, trạng thái, mô tả, ghi chú hợp đồng, brochure, phiên bản, người tạo, thời điểm tạo/sửa/xoá |
| Lịch thay đổi | sản phẩm, loại (giá, hoa hồng), giá trị mới, giá tối thiểu mới, ngày hiệu lực, trạng thái, người tạo, lý do lỗi |

Tiền lưu dạng số thập phân chính xác, không dùng số thực dấu phẩy động.

### 3.2 Truy vết, lưu trữ, dữ liệu cũ, đồng thời

- **Truy vết:** mọi thay đổi lưu người thực hiện (hoặc "hệ thống"), thời điểm, giá trị trước và sau; thay đổi và bản ghi truy vết cùng thành công hoặc cùng không; chỉ ghi khi giá trị thật sự đổi.
- **Xoá và lưu trữ:** xoá mềm. Spec này không quy định thời gian lưu.
- **Dữ liệu cũ:** nếu nhập từ bảng giá Excel hiện có, giá đưa vào phải là giá **chưa gồm VAT** (bảng nào đã gồm VAT thì tách thuế trước), và xử lý tên trùng.
- **Đồng thời:** sửa dựa trên phiên bản cũ bị từ chối và yêu cầu tải lại.

### 3.3 Tích hợp

Feature này là nguồn gốc của catalog.

| Bên dùng | Hợp đồng |
|---|---|
| Lead | Chọn 1–3 sản phẩm; chọn mới chỉ được sản phẩm đang bán (PRD-RULE-23) |
| Đơn hàng | Theo `STD-ORD-001` |
| Hoa hồng | Tỷ lệ theo policy ưu tiên hơn tỷ lệ sản phẩm |

- **Chống gửi trùng:** gửi lại cùng một thao tác tạo hoặc import không sinh dữ liệu trùng.
- **Thử lại:** hệ thống chỉ tự thử lại thao tác xem, không tự thử lại thao tác ghi.
- **Đối soát:** dòng đơn so được với lịch sử giá tại thời điểm lập.
- **Tương thích:** thay đổi ở product không được làm hỏng lead, đơn hàng và hoa hồng đang dùng nó.

## 4. Đường lỗi và phi chức năng

### 4.1 Lỗi và thông báo

| Tình huống lỗi | Người dùng nhận được |
|---|---|
| Thiếu trường bắt buộc (tên, giá, VAT, danh mục) | Báo tại đúng trường, nói trường nào còn thiếu |
| Giá trị sai (giá dưới 1.000 VND hoặc lẻ, VAT ngoài 0–100, hoa hồng sai, giá tối thiểu lớn hơn giá, link sai, mô tả quá dài) | Báo tại đúng trường, nói giới hạn hợp lệ |
| Mở bán khi chưa có hoa hồng | Yêu cầu nhập hoa hồng |
| Trùng tên sản phẩm hoặc danh mục | Báo tên đã tồn tại |
| Ngày hiệu lực không từ ngày mai | Báo ngày không hợp lệ |
| Đã có lịch chờ cho trường đó | Yêu cầu huỷ lịch đang chờ trước |
| Huỷ lịch không còn ở trạng thái chờ | Báo lịch đã áp hoặc đã huỷ |
| Người khác vừa sửa cùng sản phẩm | Yêu cầu tải lại rồi sửa |
| Xoá danh mục còn sản phẩm | Báo danh mục còn sản phẩm |
| File import sai định dạng, quá lớn, thiếu cột, quá số dòng | Từ chối cả file, nói lý do |
| Không có quyền xem chi tiết, mở sản phẩm đang thấy trong bảng giá | Báo không đủ quyền |
| Không có quyền xem chi tiết, mở sản phẩm không thấy trong bảng giá | Báo không tìm thấy sản phẩm, như khi sản phẩm không tồn tại |
| Xem được chi tiết nhưng không đủ quyền thao tác | Báo không đủ quyền |

Thông báo bằng tiếng Việt. Khi có lỗi, dữ liệu không bị thay đổi một phần (trừ import và thao tác hàng loạt, xử lý theo từng dòng).

### 4.2 Tình huống

| Tình huống | Yêu cầu |
|---|---|
| Rỗng | Danh sách rỗng có thông báo; file import không có dòng bị từ chối |
| Nhập sai | Báo tại trường; giữ nguyên dữ liệu đã nhập |
| Thiếu quyền | Ẩn nút tương ứng; nếu vẫn gọi được thì bị từ chối, thông báo theo PRD-RULE-27 |
| Mất mạng | Báo "chưa rõ kết quả", cho gửi lại mà không tạo trùng |
| Bấm hai lần | Khoá nút khi đang gửi; hệ thống không tạo trùng |

### 4.3 Hiệu năng

Mức thiết kế: 5.000 sản phẩm, 100 người dùng đồng thời. Người dùng không bị báo lỗi khi hệ thống còn đang xử lý. Spec này không đặt mục tiêu thời gian phản hồi.

### 4.4 Bảo mật

Hoa hồng, giá sàn, ghi chú hợp đồng là dữ liệu nội bộ, hệ thống phải chặn, không chỉ ẩn trên màn hình (PRD-RULE-01). Kiểm loại và kích thước file import; chống công thức độc khi export Excel; brochure chỉ nhận http/https.

### 4.5 Triển khai, quay lui, sao lưu, giám sát

Không áp dụng: bỏ qua theo quyết định ngày 2026-12-23.

### 4.6 Excel, báo cáo, in

Export theo bộ lọc hiện tại, tối đa 10.000 dòng, cột giống mẫu import để nhập lại được; ghi vào lịch sử. Không có in và báo cáo riêng.

## 5. Nghiệm thu, khoảng trống và câu hỏi mở

### 5.1 Tiêu chí nghiệm thu

| Mã | Cho trước / Khi | Thì | RULE |
|---|---|---|---|
| PRD-AC-01 | Người chỉ được xem bảng giá mở bảng giá, rồi thử mở chi tiết một sản phẩm | Bảng giá không có hoa hồng, giá sàn, hợp đồng, sản phẩm tạm dừng; mở chi tiết được báo không đủ quyền; mở một sản phẩm tạm dừng bằng đường dẫn đã lưu thì được báo không tìm thấy, giống hệt khi sản phẩm không tồn tại | 01, 27 |
| PRD-AC-02 | Có quyền tạo, không có quyền sửa, import chọn ghi đè | Bị từ chối, không sản phẩm nào được tạo hay đổi | 02 |
| PRD-AC-03 | Chỉ có quyền xem, thử sửa hoặc xoá | Bị từ chối, sản phẩm giữ nguyên | 03 |
| PRD-AC-04 | Có quyền export, không có quyền xem chi tiết | Bị từ chối, không có file | 04 |
| PRD-AC-05 | Người chỉ được xem bảng giá mở ô lọc danh mục | Thấy danh sách tên danh mục | 05 |
| PRD-AC-06 | Đã có "ABC", tạo "abc" | Báo trùng tên, không tạo | 06 |
| PRD-AC-07 | Gỡ danh mục của sản phẩm | Bị từ chối, sản phẩm giữ danh mục cũ | 07 |
| PRD-AC-08 | Nhập giá 999 hoặc 1000,5 | Báo giá không hợp lệ, không lưu | 08 |
| PRD-AC-09 | Tạo không nhập giá tối thiểu | Bằng giá niêm yết | 09 |
| PRD-AC-32 | Giá 1.000.000, giá tối thiểu 900.000,5 | Lưu được, giá tối thiểu giữ nguyên 900.000,5 | 09 |
| PRD-AC-10 | Giá 1.000.000, giá tối thiểu 1.000.001 | Báo giá tối thiểu vượt giá, không lưu | 09 |
| PRD-AC-11 | VAT 101 | Báo VAT phải từ 0 đến 100, không lưu | 10 |
| PRD-AC-12 | Mở bán khi chưa có hoa hồng | Yêu cầu nhập hoa hồng, sản phẩm vẫn tạm dừng | 11 |
| PRD-AC-13 | Giá 3.500.005, VAT 10 | 3.850.006 | 12 |
| PRD-AC-14 | Mô tả 200 ký tự tiếng Việt có dấu | Lưu được; 201 ký tự bị từ chối | 13 |
| PRD-AC-15 | Ngày hiệu lực là hôm nay (giờ VN) | Báo ngày không hợp lệ, không tạo lịch | 14 |
| PRD-AC-16 | Đặt lịch giá thứ hai khi còn lịch chờ | Bị từ chối, lịch cũ giữ nguyên | 15 |
| PRD-AC-17 | Ở màn tạo sản phẩm | Không có lựa chọn hẹn ngày hiệu lực | 16 |
| PRD-AC-18 | Xoá trắng mô tả rồi lưu | Mô tả bị xoá | 17 |
| PRD-AC-19 | Đến ngày hiệu lực, một trong hai lịch bị lỗi | Lịch kia vẫn áp trước 01:00; lịch lỗi có lý do | 18 |
| PRD-AC-20 | Xoá sản phẩm có lịch chờ | Lịch đã huỷ, đơn cũ không đổi | 19 |
| PRD-AC-21 | Xoá danh mục còn sản phẩm | Báo danh mục còn sản phẩm, không xoá | 19 |
| PRD-AC-22 | Xoá hàng loạt có 1 id không tồn tại | Các id khác được xoá, id đó báo lỗi | 20 |
| PRD-AC-23 | Chọn 501 sản phẩm hoặc import 501 dòng | Từ chối cả lô, không có gì thay đổi | 20, 21 |
| PRD-AC-24 | Import 2 dòng, 1 dòng sai danh mục | 1 tạo, 1 lỗi kèm lý do | 21 |
| PRD-AC-25 | Export rồi import lại, chọn bỏ qua | Mọi dòng bỏ qua | 21 |
| PRD-AC-26 | Sửa ngay giá khi đang có lịch giá | Yêu cầu huỷ lịch trước, giá giữ nguyên | 22 |
| PRD-AC-27 | Hai người mở cùng sản phẩm, lần lượt lưu | Người lưu sau được yêu cầu tải lại, dữ liệu của người lưu trước còn nguyên | 24 |
| PRD-AC-28 | Bấm tạo, mất mạng, gửi lại | Chỉ có một sản phẩm | 25 |
| PRD-AC-29 | Sản phẩm A đang tạm dừng, lead cũ đã chọn A; tạo lead mới | Lead mới không chọn được A; lead cũ vẫn giữ A | 23 |
| PRD-AC-30 | Xoá sản phẩm "ABC" đang có lịch chờ, nhập sai tên | Cảnh báo nói lịch chờ sẽ bị huỷ và chưa có giao diện khôi phục; không xác nhận được, sản phẩm và lịch giữ nguyên | 26 |
| PRD-AC-31 | Chọn 3 sản phẩm để xoá, nhập 2 | Không xác nhận được, cả 3 sản phẩm còn nguyên; nhập 3 thì xác nhận được | 26 |

### 5.2 Sai lệch và lỗi nghi ngờ

Không áp dụng: chưa có code. Rủi ro cần để ý khi làm:

| Rủi ro | Cách phòng |
|---|---|
| Màn hình hiển thị sai loại hoặc thiếu giá trị đang chờ | Test màn chi tiết với cả lịch giá và lịch hoa hồng |
| Đếm độ dài theo byte thay vì ký tự | Test bằng tiếng Việt có dấu |
| Lệch múi giờ khi áp lịch | Test quanh 00:00 giờ VN |
| Lộ hoa hồng cho người chỉ xem bảng giá | Kiểm thử bằng tài khoản đối tác, không chỉ nhìn màn hình |

### 5.3 Câu hỏi mở

**Đã chốt ngày 2026-12-23**

| Mã | Câu hỏi | Quyết định |
|---|---|---|
| Q1 | Người xem bảng giá thấy gì? | Chỉ sản phẩm đang bán, gồm tên, danh mục, giá, VAT, giá gồm VAT, brochure; không thấy hoa hồng, giá sàn, ghi chú hợp đồng, lịch thay đổi |
| Q3 | Sản phẩm tạm dừng có bắt buộc hoa hồng? | Không, chỉ bắt buộc khi đang bán |
| Q5 | Múi giờ và giờ áp lịch? | Ngày hiệu lực tính từ 00:00 giờ Việt Nam; kiểm tra mỗi giờ, trễ tối đa 1 giờ |
| Q6 | Sửa ngay khi đang có lịch chờ? | Chặn, phải huỷ lịch trước |
| Q9 | Đổi giá có cần duyệt? | Không cần |
| Q8 | Giá niêm yết đã gồm VAT chưa? | **Chưa gồm VAT** (theo code đang chạy) |
| Q10 | Thiết kế cho bao nhiêu sản phẩm và người dùng? | 5.000 sản phẩm, 100 người dùng đồng thời |

Không còn câu hỏi mở. Thời gian lưu dữ liệu và người vận hành sao lưu, cảnh báo được bỏ qua.

## Phụ lục A. File code

Không áp dụng: chưa có code.

## Phụ lục B. Kiểm kê checklist

| Mục | Kết quả | Ở đâu / ghi chú |
|---|---|---|
| C01, C03 | Đạt | 1 |
| C04, C05 | Đạt | 2.1 |
| C06 | Đạt | 2.2 |
| C07 | Đạt | 2.3 |
| C08 | Đạt | 2.4 |
| C09 | Không áp dụng: một quy tắc chung | 2.6 |
| C10 | Đạt | 3.2 |
| C11 | Đạt; thời gian lưu bỏ qua | 3.2 |
| C12 | Đạt | 3.2 |
| C13–C16 | Đạt | 3.2, 3.3 |
| C17 | Đạt | 4.2 |
| C18 | Đạt (mức thiết kế) | 4.3 |
| C19 | Đạt | 4.4 |
| C20 | Không áp dụng: bỏ qua theo quyết định | 4.5 |
| C21 | Đạt | 4.6 |
| C22, C23 | Đạt | 2, 5.1 |
| C24 | Đạt | 5.3 |
