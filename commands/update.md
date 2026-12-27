---
description: Cập nhật phần máy của decision-stack/ lên phiên bản của plugin
---

Cập nhật decision-stack trong dự án hiện tại. Lệnh này ghi đè `tools/`, `schemas/`, `requirements*.txt` và `adr/TEMPLATE.md`; quyết định và cấu hình của dự án được giữ nguyên.

1. Chạy `git status --porcelain decision-stack` trước. Nếu có thay đổi chưa commit trong các file sẽ bị ghi đè, dừng lại và hỏi người dùng.

2. Chạy:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/install.py" "$(git rev-parse --show-toplevel)" --update
```

3. Kiểm tra lại:

```bash
python3 decision-stack/tools/decisions_generate.py
```

```bash
python3 decision-stack/tools/decisions_validate.py
```

4. Sổ cái: nếu `decision-stack/decision-stack.yml` chưa có `ledger: true`, hỏi người dùng có muốn bật không. Đồng ý thì thêm dòng đó, rồi mở sổ và sinh lại:

```bash
python3 decision-stack/tools/decisions_ledger.py record --all --reason "Mở sổ"
```

```bash
python3 decision-stack/tools/decisions_generate.py
```

Đồng thời gợi ý thêm `ledger/|` vào mẫu `files:` của pre-commit ở gốc dự án.

5. Tóm tắt `git diff --stat`, lỗi mới (nếu có), và các file ở gốc dự án khác mẫu. Không tự commit.
