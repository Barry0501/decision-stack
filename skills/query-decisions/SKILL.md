---
name: query-decisions
description: Dùng trước khi grep hoặc đọc code, khi dự án có decision-stack (thư mục decision-stack/ hoặc file decision-stack.yml) và cần biết dự án QUY ĐỊNH gì - quy tắc nghiệp vụ, ràng buộc, invariant, chuẩn API hay dữ liệu, "được phép ... không", "quy tắc về ... là gì", ai đổi quy định khi nào, hoặc trước khi viết code đụng tới các quy tắc đó.
---

# Tra quyết định trước, grep sau

Quyết định của dự án là dữ liệu có cấu trúc. Tra bằng công cụ trước; grep chỉ là phương án dự phòng.

Thư mục kho (gọi là `KHO`) là `decision-stack/` ở gốc dự án, hoặc chính gốc dự án nếu ở đó có `decision-stack.yml`. Không có cả hai thì skill này không áp dụng.

## 1. Query

```bash
python3 KHO/tools/decisions_query.py --subject <tiền tố>
```

| Cần biết | Tham số |
| --- | --- |
| Rule về một chủ đề | `--subject orders.payment` (tra tên subject trong `KHO/generated/subjects.md`) |
| Rule của một module | `--module <tên>` (tên khai trong `KHO/decision-stack.yml`) |
| Chưa biết chủ đề | `--text "<cụm từ>"`, thử thêm từ đồng nghĩa, tiếng Việt và tiếng Anh |
| Một quyết định và lịch sử | `<ID>`, ví dụ `SPEC-ORD-005` |
| Quy định tại một ngày | `--as-of YYYY-MM-DD` |

Mặc định chỉ có quyết định `accepted`. Rule ghi `bị ... ghi đè` thì không có hiệu lực. Thêm `--status all` để xem cả bản nháp, và nói rõ bản nháp chưa có hiệu lực.

Không có `decisions_query.py` thì dự án đang dùng bản cũ: gợi ý `/decision-stack:update`, và đọc `KHO/generated/effective-rules/` thay thế.

## 2. Không thấy mới grep

Chỉ khi query đã thử theo subject và theo cụm từ mà không có kết quả:

1. Grep trong `KHO/decisions/` và `KHO/generated/`.
2. Vẫn không thấy thì mới grep code và tài liệu khác.

## 3. Trả lời

- Quy định lấy từ quyết định thì kèm ID rule.
- Thứ chỉ tìm thấy trong code hay tài liệu khác **không phải quy định**: nói rõ "không có quyết định nào quy định việc này", rồi mới nêu code đang làm gì.
- Code làm khác quyết định thì nêu ra, không tự coi code là đúng.
- Không sửa quyết định khi chỉ được hỏi.
