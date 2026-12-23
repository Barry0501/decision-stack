<!-- Sinh tự động bởi tools/decisions_generate.py. Không sửa tay. -->

# Đồ thị ưu tiên

Mũi tên đi từ quyết định tới quyết định mà nó dựa vào. L1 thắng mọi layer khác.

```mermaid
graph BT
  subgraph L1["L1 Invariants"]
    INV_001["INV-001<br/>Số dư không bao giờ âm"]
    INV_002["INV-002<br/>Phân quyền không bao giờ bị bypass"]
    INV_003["INV-003<br/>Chia tiền không làm đổi tổng"]
  end
  subgraph L2["L2 Principles"]
    PRN_001["PRN-001<br/>Least privilege"]
  end
  subgraph L3["L3 Standards"]
    STD_API_012["STD-API-012<br/>Định dạng lỗi API"]
    STD_API_013["STD-API-013<br/>Lỗi phân quyền không tiết lộ sự tồn tại của tài nguyên"]
    STD_API_014["STD-API-014<br/>Gửi lại thao tác ghi không tạo trùng"]
    STD_DATA_001["STD-DATA-001<br/>Truy vết thay đổi dữ liệu"]
    STD_DATA_002["STD-DATA-002<br/>Sửa đồng thời trên cùng bản ghi"]
    STD_DATA_003["STD-DATA-003<br/>Kiểu lưu số tiền"]
    STD_DATA_004["STD-DATA-004<br/>Múi giờ nghiệp vụ"]
    STD_ORD_001["STD-ORD-001<br/>Hợp đồng sản phẩm trong đơn hàng"]
    STD_UI_003["STD-UI-003<br/>Xác nhận thao tác phá hủy"]
  end
  subgraph L4["L4 Specs"]
    SPEC_ORD_004["SPEC-ORD-004<br/>Luồng duyệt đơn hàng"]
    SPEC_PRD_001["SPEC-PRD-001<br/>Product: danh mục, giá, VAT và hoa hồng"]
  end
  subgraph L5["L5 Local"]
    LOC_ORD_021["LOC-ORD-021<br/>Thông báo trên màn hình duyệt khi đơn bị sửa"]
    LOC_ORD_022["LOC-ORD-022<br/>Endpoint export cũ giữ định dạng lỗi cũ"]
  end
  LOC_ORD_021 --> SPEC_ORD_004
  LOC_ORD_022 --> SPEC_ORD_004
  LOC_ORD_022 --> STD_API_012
  PRN_001 --> INV_002
  SPEC_ORD_004 --> INV_002
  SPEC_ORD_004 --> STD_API_012
  SPEC_PRD_001 --> INV_002
  SPEC_PRD_001 --> STD_API_013
  SPEC_PRD_001 --> STD_API_014
  SPEC_PRD_001 --> STD_DATA_001
  SPEC_PRD_001 --> STD_DATA_002
  SPEC_PRD_001 --> STD_DATA_003
  SPEC_PRD_001 --> STD_DATA_004
  SPEC_PRD_001 --> STD_ORD_001
  SPEC_PRD_001 --> STD_UI_003
  STD_API_012 --> INV_002
  STD_API_012 --> PRN_001
  STD_API_013 --> INV_002
  STD_API_013 --> PRN_001
  STD_DATA_003 --> INV_003
  STD_ORD_001 --> STD_DATA_003
  STD_UI_003 --> PRN_001
```
