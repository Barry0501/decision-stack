## Thay đổi

<!-- PR này thêm hoặc sửa quyết định nào, và vì sao. -->

## Phân loại layer (cho quyết định mới)

Hỏi lần lượt, câu nào trả lời "có" đầu tiên thì dừng. Ghi đáp án vào trường
`rubric` trong front matter.

| Câu hỏi | Trường `rubric` | Nếu "có" |
| --- | --- | --- |
| Vi phạm thì hỏng dữ liệu, mất tiền, lộ bảo mật hoặc phạm pháp, bất kể ngữ cảnh, và kiểm chứng được bằng máy? | `harmful_if_violated` và `machine_checkable` | L1 |
| Là định hướng áp dụng cho mọi module, có nhiều cách hiện thực hợp lệ? | `cross_module_guidance` | L2 |
| Là cách làm cụ thể dùng chung cho từ 2 module trở lên? | `shared_convention` | L3 |
| Chỉ nói về hành vi nghiệp vụ của một module hoặc tính năng? | `single_module_behavior` | L4 |
| Chỉ ảnh hưởng một màn hình, một ticket hay một cấu hình? | (mọi trường đều `false`) | L5 |

## Kiểm tra

Chạy các lệnh trong thư mục `decision-stack/`.

- [ ] `python tools/decisions_validate.py` không có lỗi
- [ ] Subject mới (nếu có) đã được thêm vào `subjects.yml`, sau khi tìm trong `generated/subjects.md` và không thấy tên tương đương
- [ ] Quyết định `accepted` bị thêm hoặc đổi đã được ghi sổ: `python decision-stack/tools/decisions_ledger.py record <ID> --reason "..."`
- [ ] Đã chạy `python tools/decisions_generate.py` và commit thư mục `generated/`
- [ ] `python tools/decisions_classify.py` không còn quyết định cần người xác nhận

## Nếu PR sửa L1 hoặc L2

- [ ] Có ADR trong `adr/ADR-NNNN-<tên>.md`, nhắc tới ID của từng quyết định bị sửa
- [ ] ADR đã đổi trạng thái sang `chấp nhận`
- [ ] Người có quyền duyệt đã gắn label `low-layer-change`
- [ ] Rule L1 mới viết đủ rõ để kiểm chứng được
