#!/usr/bin/env python3
"""Kiểm tra cấu trúc của kho quyết định (bước 1 trong lộ trình).

Các kiểm tra:
  FRONTMATTER   file có front matter YAML hợp lệ
  SCHEMA        front matter đúng schemas/decision.schema.json
  LOCATION      file nằm trong một thư mục layer đã biết
  LAYER         layer khai báo khớp thư mục chứa file
  ID_PREFIX     tiền tố ID khớp layer (INV=L1 ... LOC=L5)
  FILENAME      tên file bắt đầu bằng ID
  ID_DUPLICATE  ID quyết định không trùng nhau
  RULE_ID       ID rule có dạng <ID quyết định>.R<n> và không trùng
  DEP_UNKNOWN   depends_on trỏ tới ID tồn tại
  DEP_SELF      quyết định không tự phụ thuộc chính nó
  DEP_LAYER     depends_on chỉ trỏ tới layer thấp hơn hoặc bằng
  DEP_SUPERSEDED  depends_on không trỏ tới quyết định đã superseded
  DEP_CYCLE     đồ thị depends_on không có vòng
  SUPERSEDED_BY superseded_by trỏ tới ID tồn tại, khác chính nó

Cách dùng:
  python tools/decisions_validate.py [--root .] [--format text|github]
Mã thoát: 0 nếu hợp lệ, 1 nếu có lỗi, 2 nếu không chạy được.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

LAYER_DIRS = {
    "L1-invariants": 1,
    "L2-principles": 2,
    "L3-standards": 3,
    "L4-specs": 4,
    "L5-local": 5,
}
LAYER_PREFIX = {1: "INV", 2: "PRN", 3: "STD", 4: "SPEC", 5: "LOC"}


@dataclass(frozen=True)
class Problem:
    path: str
    code: str
    message: str


@dataclass
class Decision:
    path: str  # đường dẫn tương đối so với root, dùng "/"
    dir_layer: int | None
    meta: dict
    schema_ok: bool = False

    @property
    def id(self) -> str | None:
        value = self.meta.get("id")
        return value if isinstance(value, str) else None

    @property
    def layer(self) -> int | None:
        """Layer hiệu lực: thư mục là nguồn sự thật, front matter chỉ để đối chiếu."""
        if self.dir_layer is not None:
            return self.dir_layer
        value = self.meta.get("layer")
        return value if isinstance(value, int) and not isinstance(value, bool) else None

    @property
    def depends_on(self) -> list[str]:
        value = self.meta.get("depends_on")
        if not isinstance(value, list):
            return []
        return [d for d in value if isinstance(d, str)]


@dataclass
class Report:
    decisions: list[Decision] = field(default_factory=list)
    problems: list[Problem] = field(default_factory=list)

    def add(self, path: str, code: str, message: str) -> None:
        self.problems.append(Problem(path, code, message))


def _plain(value):
    """PyYAML đổi 2027-06-30 thành date; đưa về chuỗi để JSON Schema kiểm tra."""
    if isinstance(value, (dt.date, dt.datetime)):
        return value.isoformat()
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_plain(v) for v in value]
    return value


def parse_front_matter(text: str) -> dict:
    """Trả về front matter dạng dict. Ném ValueError nếu thiếu hoặc hỏng."""
    lines = text.lstrip("\ufeff").splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("thiếu front matter: dòng đầu tiên phải là '---'")
    for end, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            break
    else:
        raise ValueError("front matter không có dòng '---' kết thúc")
    try:
        data = yaml.safe_load("\n".join(lines[1:end]))
    except yaml.YAMLError as exc:
        raise ValueError(f"YAML không hợp lệ: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError("front matter phải là một mapping YAML")
    return _plain(data)


def _schema_path(error) -> str:
    return ".".join(str(p) for p in error.absolute_path) or "(gốc)"


def load_decisions(root: Path, validator: Draft202012Validator, report: Report) -> None:
    decisions_dir = root / "decisions"
    for file in sorted(decisions_dir.rglob("*.md")):
        rel = file.relative_to(root).as_posix()
        top = file.relative_to(decisions_dir).parts[0]
        dir_layer = LAYER_DIRS.get(top)
        if dir_layer is None:
            report.add(
                rel,
                "LOCATION",
                "file phải nằm trong một thư mục layer: " + ", ".join(LAYER_DIRS),
            )
        try:
            meta = parse_front_matter(file.read_text(encoding="utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            report.add(rel, "FRONTMATTER", str(exc))
            continue

        decision = Decision(path=rel, dir_layer=dir_layer, meta=meta)
        errors = sorted(validator.iter_errors(meta), key=lambda e: list(e.absolute_path))
        for error in errors:
            report.add(rel, "SCHEMA", f"{_schema_path(error)}: {error.message}")
        decision.schema_ok = not errors
        report.decisions.append(decision)


def check_local(report: Report) -> None:
    """Kiểm tra trong phạm vi từng file."""
    for d in report.decisions:
        declared = d.meta.get("layer")
        if d.dir_layer is not None and isinstance(declared, int) and declared != d.dir_layer:
            report.add(
                d.path,
                "LAYER",
                f"front matter khai layer {declared} nhưng file nằm trong thư mục L{d.dir_layer}",
            )
        if d.id is None:
            continue
        if d.layer is not None:
            expected = LAYER_PREFIX[d.layer]
            if d.id.split("-")[0] != expected:
                report.add(
                    d.path,
                    "ID_PREFIX",
                    f"ID '{d.id}' phải bắt đầu bằng '{expected}-' vì thuộc L{d.layer}",
                )
        name = Path(d.path).name
        if name != f"{d.id}.md" and not name.startswith(f"{d.id}-"):
            report.add(d.path, "FILENAME", f"tên file phải bắt đầu bằng ID '{d.id}'")

        rules = d.meta.get("rules")
        seen: set[str] = set()
        for rule in rules if isinstance(rules, list) else []:
            rule_id = rule.get("id") if isinstance(rule, dict) else None
            if not isinstance(rule_id, str):
                continue
            if not rule_id.startswith(f"{d.id}.R"):
                report.add(
                    d.path, "RULE_ID", f"rule '{rule_id}' phải có dạng '{d.id}.R<số>'"
                )
            if rule_id in seen:
                report.add(d.path, "RULE_ID", f"rule '{rule_id}' bị trùng trong file")
            seen.add(rule_id)


def index_by_id(report: Report) -> dict[str, Decision]:
    index: dict[str, Decision] = {}
    for d in report.decisions:
        if d.id is None:
            continue
        if d.id in index:
            report.add(
                d.path, "ID_DUPLICATE", f"ID '{d.id}' đã được dùng ở {index[d.id].path}"
            )
            continue
        index[d.id] = d
    return index


def check_dependencies(report: Report, index: dict[str, Decision]) -> None:
    for d in report.decisions:
        if d.id is None:
            continue
        for dep_id in d.depends_on:
            if dep_id == d.id:
                report.add(d.path, "DEP_SELF", "quyết định không được phụ thuộc chính nó")
                continue
            dep = index.get(dep_id)
            if dep is None:
                report.add(d.path, "DEP_UNKNOWN", f"depends_on trỏ tới '{dep_id}' không tồn tại")
                continue
            if d.layer is not None and dep.layer is not None and dep.layer > d.layer:
                report.add(
                    d.path,
                    "DEP_LAYER",
                    f"L{d.layer} không được phụ thuộc '{dep_id}' ở L{dep.layer}: "
                    "chỉ được trỏ tới layer thấp hơn hoặc bằng",
                )
            if dep.meta.get("status") == "superseded":
                successor = dep.meta.get("superseded_by")
                hint = f", hãy trỏ sang '{successor}'" if isinstance(successor, str) else ""
                report.add(
                    d.path,
                    "DEP_SUPERSEDED",
                    f"depends_on trỏ tới '{dep_id}' đã superseded{hint}",
                )

        successor = d.meta.get("superseded_by")
        if isinstance(successor, str):
            if successor == d.id:
                report.add(d.path, "SUPERSEDED_BY", "superseded_by không được trỏ về chính nó")
            elif successor not in index:
                report.add(
                    d.path, "SUPERSEDED_BY", f"superseded_by trỏ tới '{successor}' không tồn tại"
                )


def check_cycles(report: Report, index: dict[str, Decision]) -> None:
    """Vòng chỉ có thể xuất hiện trong cùng layer, nhưng vẫn làm đồ thị vô nghĩa."""
    WHITE, GREY, BLACK = 0, 1, 2
    color = {decision_id: WHITE for decision_id in index}
    reported: set[frozenset[str]] = set()

    for start in sorted(index):
        if color[start] != WHITE:
            continue
        path: list[str] = [start]
        stack = [iter(sorted(index[start].depends_on))]
        color[start] = GREY
        while stack:
            for dep_id in stack[-1]:
                if dep_id not in index or dep_id == path[-1]:
                    continue
                if color[dep_id] == GREY:
                    cycle = path[path.index(dep_id):]
                    key = frozenset(cycle)
                    if key not in reported:
                        reported.add(key)
                        first = min(cycle)
                        at = cycle.index(first)
                        ordered = cycle[at:] + cycle[:at] + [first]
                        report.add(
                            index[first].path,
                            "DEP_CYCLE",
                            "depends_on tạo thành vòng: " + " -> ".join(ordered),
                        )
                elif color[dep_id] == WHITE:
                    color[dep_id] = GREY
                    path.append(dep_id)
                    stack.append(iter(sorted(index[dep_id].depends_on)))
                    break
            else:
                color[path.pop()] = BLACK
                stack.pop()


def validate(root: Path) -> Report:
    schema_file = root / "schemas" / "decision.schema.json"
    schema = json.loads(schema_file.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    report = Report()
    load_decisions(root, Draft202012Validator(schema), report)
    check_local(report)
    index = index_by_id(report)
    check_dependencies(report, index)
    check_cycles(report, index)
    report.problems.sort(key=lambda p: (p.path, p.code, p.message))
    return report


def _github_escape(text: str) -> str:
    return text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Kiểm tra cấu trúc kho quyết định.")
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="thư mục gốc của repo (mặc định: thư mục cha của tools/)",
    )
    parser.add_argument(
        "--format",
        choices=["text", "github"],
        default="github" if os.environ.get("GITHUB_ACTIONS") == "true" else "text",
        help="github: in annotation để GitHub hiện lỗi ngay trên file trong PR",
    )
    args = parser.parse_args(argv)
    root = args.root.resolve()

    if not (root / "decisions").is_dir():
        print(f"Không tìm thấy thư mục decisions/ trong {root}", file=sys.stderr)
        return 2
    try:
        report = validate(root)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Không đọc được schema: {exc}", file=sys.stderr)
        return 2

    for p in report.problems:
        if args.format == "github":
            print(f"::error file={p.path},title={p.code}::{_github_escape(p.message)}")
        else:
            print(f"{p.path}: [{p.code}] {p.message}")

    count = len(report.decisions)
    if report.problems:
        files = len({p.path for p in report.problems})
        print(f"\nLỗi: {len(report.problems)} vấn đề trong {files} file ({count} quyết định đã đọc).")
        return 1
    per_layer = {n: 0 for n in LAYER_PREFIX}
    for d in report.decisions:
        if d.layer in per_layer:
            per_layer[d.layer] += 1
    summary = ", ".join(f"L{n}: {c}" for n, c in per_layer.items())
    print(f"OK: {count} quyết định hợp lệ ({summary}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
