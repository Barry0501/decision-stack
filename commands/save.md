---
description: Ghi sổ, sinh lại generated/ và kiểm tra sau khi sửa quyết định
argument-hint: "[lý do thay đổi]"
---

Lưu các thay đổi quyết định đang có trong dự án. Người dùng không cần nhớ công cụ nào: chạy đủ các bước dưới đây theo thứ tự.

Lý do người dùng đưa kèm lệnh (có thể trống): $ARGUMENTS

Thư mục kho (gọi là `KHO`) là `decision-stack/` ở gốc dự án, hoặc chính gốc dự án nếu ở đó có `decision-stack.yml`. Không tìm thấy cả hai thì dừng và gợi ý `/decision-stack:init`.

1. Tìm quyết định cần ghi sổ:

```bash
python3 KHO/tools/decisions_validate.py
```

Các lỗi `LEDGER_MISSING`, `LEDGER_STALE`, `LEDGER_ORPHAN` là việc của lệnh này. Lỗi khác thì báo cho người dùng và dừng, không ghi sổ khi quyết định còn sai. Riêng `DATE_MISSING`: đề xuất ngày, chỉ điền khi người dùng đồng ý.

Nếu `decision-stack.yml` không có `ledger: true` thì bỏ qua bước 2 và 3, và nói rõ là sổ cái chưa bật.

2. Với mỗi quyết định cần ghi, đọc `git diff` của file đó (file mới thì đọc cả file) và viết một câu lý do ngắn bằng tiếng Việt. Người dùng đã đưa lý do thì dùng lý do đó. Trình bày danh sách ID, thay đổi chính và lý do, rồi **chờ người dùng xác nhận**. Sổ chỉ ghi thêm, nên không ghi trước khi được đồng ý, và không tự bịa lý do mà diff không cho thấy.

3. Ghi từng quyết định:

```bash
python3 KHO/tools/decisions_ledger.py record <ID> --reason "<lý do đã xác nhận>"
```

4. Sinh lại và kiểm tra:

```bash
python3 KHO/tools/decisions_generate.py
```

```bash
python3 KHO/tools/decisions_validate.py
```

```bash
python3 KHO/tools/decisions_classify.py
```

`decisions_classify.py` báo cần người xác nhận thì nêu ID và lý do; không tự thêm `layer_confirmed_by`.

5. Báo cáo ngắn: đã ghi mục nào, kiểm tra đạt hay còn lỗi gì. Có sửa quyết định L1 hoặc L2 thì nhắc PR cần ADR và label `low-layer-change`. Không tự commit.
