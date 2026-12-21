"""Hàm dùng chung cho các check. File bắt đầu bằng "_" không được coi là check.

Quy ước của một check:
  python checks/<layer>/<tên>.py <thư mục code cần kiểm tra>
  mã thoát 0 = đạt (hoặc không có file nào áp dụng), 1 = vi phạm.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

SKIP_DIRS = {".git", "node_modules", "build", "dist", ".dart_tool", ".venv", "__pycache__"}
HTTP_METHODS = ("get", "put", "post", "delete", "patch", "options", "head", "trace")


def target_dir(argv: list[str]) -> Path:
    if len(argv) != 2:
        print(f"Cách dùng: python {argv[0]} <thư mục code>", file=sys.stderr)
        raise SystemExit(2)
    target = Path(argv[1])
    if not target.is_dir():
        print(f"Không tìm thấy thư mục {target}", file=sys.stderr)
        raise SystemExit(2)
    return target


def walk(target: Path, suffixes: tuple[str, ...]):
    for file in sorted(target.rglob("*")):
        if file.suffix.lower() not in suffixes or not file.is_file():
            continue
        if SKIP_DIRS & set(file.relative_to(target).parts):
            continue
        yield file


def openapi_documents(target: Path):
    """Trả về (file, nội dung) của mọi file OpenAPI trong thư mục."""
    for file in walk(target, (".yaml", ".yml", ".json")):
        try:
            text = file.read_text(encoding="utf-8")
            doc = json.loads(text) if file.suffix == ".json" else yaml.safe_load(text)
        except (OSError, UnicodeDecodeError, ValueError, yaml.YAMLError):
            continue
        if isinstance(doc, dict) and "openapi" in doc and isinstance(doc.get("paths"), dict):
            yield file, doc


def operations(doc: dict):
    """Trả về (tên hiển thị, operation) của mọi operation trong một file OpenAPI."""
    for path, item in doc["paths"].items():
        if not isinstance(item, dict):
            continue
        for method in HTTP_METHODS:
            if isinstance(item.get(method), dict):
                yield f"{method.upper()} {path}", item[method]


def resolve(doc: dict, node):
    """Đi theo $ref nội bộ (#/components/...)."""
    seen = 0
    while isinstance(node, dict) and isinstance(node.get("$ref"), str) and seen < 10:
        ref = node["$ref"]
        if not ref.startswith("#/"):
            return node
        current = doc
        for part in ref[2:].split("/"):
            current = current.get(part) if isinstance(current, dict) else None
        node, seen = current, seen + 1
    return node


def finish(name: str, checked: int, violations: list[str]) -> int:
    if violations:
        for violation in violations:
            print(f"  VI PHẠM {violation}")
        print(f"{name}: {len(violations)} vi phạm.")
        return 1
    if checked == 0:
        print(f"{name}: không có file nào áp dụng.")
    else:
        print(f"{name}: đạt ({checked} mục đã kiểm tra).")
    return 0
