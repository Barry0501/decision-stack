#!/usr/bin/env python3
"""@rule INV-002.R1 — Phân quyền không bao giờ bị bypass.

Quét các file OpenAPI: mọi operation phải có yêu cầu `security` không rỗng
(khai ở operation hoặc ở gốc). Endpoint công khai có chủ đích (đăng nhập,
health check) phải ghi rõ `x-public: true`.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _common import finish, openapi_documents, operations, target_dir  # noqa: E402


def main() -> int:
    target = target_dir(sys.argv)
    checked, violations = 0, []
    for file, doc in openapi_documents(target):
        for name, operation in operations(doc):
            checked += 1
            if operation.get("x-public") is True:
                continue
            security = operation.get("security", doc.get("security"))
            if not isinstance(security, list) or not security or any(not s for s in security):
                violations.append(
                    f"{file.relative_to(target)}: {name} không yêu cầu xác thực "
                    "(thiếu security, hoặc có lựa chọn rỗng {})"
                )
    return finish("INV-002.R1", checked, violations)


if __name__ == "__main__":
    sys.exit(main())
