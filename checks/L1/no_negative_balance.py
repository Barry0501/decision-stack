#!/usr/bin/env python3
"""@rule INV-001.R1 — Số dư không bao giờ âm.

Quét các file .sql: bảng nào có cột `balance` thì câu CREATE TABLE phải có
ràng buộc CHECK (balance >= 0), để DB tự từ chối số dư âm.
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _common import finish, target_dir, walk  # noqa: E402

CREATE_TABLE = re.compile(r"create\s+table\s+(?:if\s+not\s+exists\s+)?([\w.\"`]+)\s*\((.*?)\)\s*;", re.I | re.S)
BALANCE_COLUMN = re.compile(r"(?:^|,)\s*[\"`]?balance[\"`]?\s+\w+", re.I)
CONSTRAINT = re.compile(r"check\s*\(\s*[\"`]?balance[\"`]?\s*>=\s*0\s*\)", re.I)


def main() -> int:
    target = target_dir(sys.argv)
    checked, violations = 0, []
    for file in walk(target, (".sql",)):
        sql = re.sub(r"--[^\n]*", "", file.read_text(encoding="utf-8", errors="replace"))
        for table, body in CREATE_TABLE.findall(sql):
            if not BALANCE_COLUMN.search(body):
                continue
            checked += 1
            if not CONSTRAINT.search(body):
                violations.append(
                    f"{file.relative_to(target)}: bảng {table} có cột balance "
                    "nhưng thiếu CHECK (balance >= 0)"
                )
    return finish("INV-001.R1", checked, violations)


if __name__ == "__main__":
    sys.exit(main())
