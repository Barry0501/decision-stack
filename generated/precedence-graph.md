<!-- Sinh tự động bởi tools/decisions_generate.py. Không sửa tay. -->

# Đồ thị ưu tiên

Mũi tên đi từ quyết định tới quyết định mà nó dựa vào. L1 thắng mọi layer khác.

```mermaid
graph BT
  subgraph L1["L1 Invariants"]
    INV_003["INV-003<br/>Chia tiền không làm đổi tổng"]
  end
  subgraph L3["L3 Standards"]
    STD_API_014["STD-API-014<br/>Gửi lại thao tác ghi không tạo trùng"]
    STD_DATA_001["STD-DATA-001<br/>Truy vết thay đổi dữ liệu"]
    STD_DATA_002["STD-DATA-002<br/>Sửa đồng thời trên cùng bản ghi"]
    STD_DATA_003["STD-DATA-003<br/>Kiểu lưu số tiền"]
    STD_DATA_004["STD-DATA-004<br/>Múi giờ nghiệp vụ"]
    STD_ORD_001["STD-ORD-001<br/>Hợp đồng sản phẩm trong đơn hàng"]
  end
  subgraph L4["L4 Specs"]
    SPEC_PRD_001["SPEC-PRD-001<br/>Product: danh mục, giá, VAT và hoa hồng"]
  end
  SPEC_PRD_001 --> STD_API_014
  SPEC_PRD_001 --> STD_DATA_001
  SPEC_PRD_001 --> STD_DATA_002
  SPEC_PRD_001 --> STD_DATA_003
  SPEC_PRD_001 --> STD_DATA_004
  SPEC_PRD_001 --> STD_ORD_001
  STD_DATA_003 --> INV_003
  STD_ORD_001 --> STD_DATA_003
```
