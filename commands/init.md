---
description: Cài kho quyết định vào thư mục decision-stack/ của dự án này
---

Cài decision-stack vào dự án hiện tại.

1. Chạy, từ thư mục gốc của dự án:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/install.py" "$(git rev-parse --show-toplevel)"
```

Nếu lệnh báo thư mục đã tồn tại, dừng lại và gợi ý `/decision-stack:update`. Không xóa gì.

2. Cài thư viện và sinh `generated/`:

```bash
pip install -r decision-stack/requirements.txt
```

```bash
python3 decision-stack/tools/decisions_generate.py
```

```bash
python3 decision-stack/tools/decisions_validate.py
```

3. Hỏi người dùng dự án có những module nào và mỗi module thuộc lĩnh vực nào, rồi điền `domains`, `modules` trong `decision-stack/decision-stack.yml` và chạy lại bước sinh. Người dùng muốn để sau thì bỏ qua.

4. Báo cáo các file đã tạo, file nào ở gốc dự án được giữ nguyên và cần gộp tay (đề xuất nội dung cần gộp, chỉ sửa khi người dùng đồng ý), và những việc còn phải làm tay trên GitHub: bật branch protection cho nhánh chính với status check `validate`, tạo label `low-layer-change`, khai `CODEOWNERS`. Không tự commit.
