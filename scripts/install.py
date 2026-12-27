#!/usr/bin/env python3
"""Cài hoặc cập nhật decision-stack trong một dự án khác.

  python scripts/install.py <dự án>            cài mới vào <dự án>/decision-stack/
  python scripts/install.py <dự án> --update   chỉ cập nhật phần máy

Phần máy (tools, schemas, requirements, mẫu ADR) bị ghi đè khi cập nhật. Dữ
liệu của dự án (quyết định, waiver, ADR, subjects.yml, decision-stack.yml)
không bao giờ bị ghi đè. File ở gốc dự án (workflow, pre-commit, mẫu PR) chỉ
được tạo khi chưa có.

Chỉ dùng thư viện chuẩn, để chạy được trước khi cài requirements.
Mã thoát: 0 đạt, 2 không chạy được.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

SOURCE = Path(__file__).resolve().parent.parent
FOLDER = "decision-stack"

ENGINE = ["tools/*.py", "schemas/*.json", "requirements*.txt", "adr/TEMPLATE.md"]
# Chỉ sao chép khi cài mới.
CONFIG = ["decision-stack.yml", "subjects.yml"]
LAYERS = [
    "L1-invariants",
    "L2-principles",
    "L3-standards",
    "L4-specs",
    "L5-local",
]
ROOT_FILES = {
    "templates/workflows/decisions.yml": ".github/workflows/decisions.yml",
    "templates/workflows/decisions-nightly.yml": ".github/workflows/decisions-nightly.yml",
    "templates/pre-commit-config.yaml": ".pre-commit-config.yaml",
    "templates/pull_request_template.md": ".github/pull_request_template.md",
}


def version() -> str:
    manifest = SOURCE / ".claude-plugin" / "plugin.json"
    return json.loads(manifest.read_text(encoding="utf-8"))["version"]


def copy(source: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)


def install(project: Path, update: bool) -> list[str]:
    """Trả về các dòng báo cáo. Ném ValueError nếu không được phép chạy."""
    folder = project / FOLDER
    if not project.is_dir():
        raise ValueError(f"Không có thư mục {project}")
    if project == SOURCE or SOURCE in project.parents:
        raise ValueError("Không cài vào chính kho decision-stack")
    if update and not (folder / "VERSION").is_file():
        raise ValueError(f"{folder} chưa được cài. Chạy không kèm --update")
    if not update and folder.exists():
        raise ValueError(f"{folder} đã tồn tại. Dùng --update để cập nhật phần máy")

    for pattern in ENGINE:
        for source in sorted(SOURCE.glob(pattern)):
            copy(source, folder / source.relative_to(SOURCE))
    (folder / "VERSION").write_text(version() + "\n", encoding="utf-8")

    if not update:
        for name in CONFIG:
            copy(SOURCE / name, folder / name)
        for layer in LAYERS:
            keep = folder / "decisions" / layer / ".gitkeep"
            keep.parent.mkdir(parents=True, exist_ok=True)
            keep.touch()

    action = "Đã cập nhật" if update else "Đã cài"
    lines = [f"{action} {FOLDER}/ phiên bản {version()}."]
    for template, destination in ROOT_FILES.items():
        source, target = SOURCE / template, project / destination
        if not target.exists():
            copy(source, target)
            lines.append(f"Đã tạo {destination}")
        elif target.read_bytes() != source.read_bytes():
            lines.append(f"Giữ nguyên {destination} (khác mẫu {source}, hãy tự gộp)")
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Cài decision-stack vào một dự án.")
    parser.add_argument("project", type=Path, help="thư mục gốc của dự án")
    parser.add_argument("--update", action="store_true", help="chỉ cập nhật phần máy")
    args = parser.parse_args(argv)
    try:
        lines = install(args.project.resolve(), args.update)
    except (ValueError, OSError) as exc:
        print(f"Không chạy được: {exc}", file=sys.stderr)
        return 2
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
