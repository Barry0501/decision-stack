#!/usr/bin/env python3
"""Chặn PR đổi nội dung được phát hành mà không tăng version của plugin.

  python scripts/check_version.py --base origin/main

Không tăng version thì `claude plugin update` coi như không có bản mới.
Mã thoát: 0 đạt, 1 cần tăng version, 2 không chạy được.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MANIFEST = ".claude-plugin/plugin.json"
# Những gì người dùng nhận được khi cài hoặc cập nhật.
SHIPPED_DIRS = ("tools/", "schemas/", "templates/", "commands/", "skills/")
SHIPPED_FILES = (
    ".claude/commands/review-decisions.md",
    "scripts/install.py",
    "requirements.txt",
    "requirements-llm.txt",
    "adr/TEMPLATE.md",
    "decision-stack.yml",
    "subjects.yml",
)


def shipped(paths: list[str]) -> list[str]:
    return [p for p in paths if p.startswith(SHIPPED_DIRS) or p in SHIPPED_FILES]


def parse(version: str) -> tuple[int, ...]:
    parts = version.split(".")
    if len(parts) != 3 or not all(p.isdigit() for p in parts):
        raise ValueError(f"version '{version}' phải có dạng X.Y.Z")
    return tuple(int(p) for p in parts)


def problem(changed: list[str], old: str, new: str) -> str | None:
    files = shipped(changed)
    if not files or parse(new) > parse(old):
        return None
    return (
        f"PR đổi {len(files)} file được phát hành (ví dụ {files[0]}) nhưng version vẫn là {new}, "
        f"trên nhánh gốc là {old}: tăng version trong {MANIFEST}"
    )


def git(*args: str) -> str:
    result = subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or f"git {args[0]} thất bại")
    return result.stdout


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Kiểm tra đã tăng version chưa.")
    parser.add_argument("--base", default="origin/main", help="nhánh hoặc commit gốc của PR")
    args = parser.parse_args(argv)
    try:
        # --no-renames: dời file ra khỏi thư mục phát hành vẫn thấy đường dẫn cũ.
        changed = git("diff", "--name-only", "--no-renames", f"{args.base}...HEAD").splitlines()
        old = json.loads(git("show", f"{args.base}:{MANIFEST}"))["version"]
        new = json.loads((REPO / MANIFEST).read_text(encoding="utf-8"))["version"]
        message = problem(changed, old, new)
    except (RuntimeError, OSError, ValueError, KeyError) as exc:
        print(f"Không chạy được: {exc}", file=sys.stderr)
        return 2
    if message:
        print(f"Lỗi: {message}")
        return 1
    print("OK: version hợp lệ với thay đổi của PR.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
