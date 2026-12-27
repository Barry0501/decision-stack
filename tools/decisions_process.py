#!/usr/bin/env python3
"""Kiểm tra quy trình sửa layer thấp (mặc định L1 và L2) trong một PR.

Nếu PR đụng tới quyết định ở layer được bảo vệ thì PR đó phải:
  PROCESS_ADR      kèm ít nhất một ADR mới hoặc được sửa trong adr/ADR-NNNN-*.md
  PROCESS_ADR_REF  ADR nhắc tới ID của từng quyết định bị đụng tới
  PROCESS_LABEL    mang label process.required_label (mặc định low-layer-change)

Với mọi PR, ADR được thêm hoặc sửa phải đã chốt:
  PROCESS_ADR_STATUS  dòng "- Trạng thái:" là "chấp nhận" hoặc "từ chối"
ADR bị từ chối không được tính là ADR kèm theo.

Với mọi PR, sổ cái chỉ được ghi thêm:
  PROCESS_LEDGER      mục đã có trong ledger/ không được sửa, xoá hay đổi tên

Việc bắt buộc đúng người duyệt do CODEOWNERS và branch protection đảm nhận.

  python tools/decisions_process.py --base origin/main --labels "low-layer-change"
Label cũng đọc được từ biến môi trường PR_LABELS (phân cách bằng dấu phẩy).
Mã thoát: 0 đạt, 1 thiếu quy trình, 2 không chạy được.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

import decisions_validate as dv

DECISION_ID = re.compile(r"^((?:INV|PRN|STD|SPEC|LOC)(?:-[A-Z][A-Z0-9]*)?-\d{3})(?:-|\.md$)")
ADR_FILE = re.compile(r"^ADR-\d{4}-[^/]+\.md$")
ADR_STATUS = re.compile(r"^- Trạng thái:[ \t]*(.*?)[ \t\r]*$", re.MULTILINE)


def adr_status(text: str) -> str:
    match = ADR_STATUS.search(unicodedata.normalize("NFC", text))
    return match.group(1).casefold() if match else ""


def parse_name_status(output: str) -> list[tuple[str, str]]:
    """Đổi kết quả `git diff --name-status` thành [(trạng thái, đường dẫn)].

    File đổi tên (R) hoặc sao chép (C) cho ra cả đường dẫn cũ và mới.
    """
    changes = []
    for line in output.splitlines():
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        status = parts[0][:1]
        if status in ("R", "C") and len(parts) >= 3:
            changes.append(("D" if status == "R" else "M", parts[1]))
            changes.append(("A", parts[2]))
        else:
            changes.append((status, parts[1]))
    return changes


def check_process(
    changes: list[tuple[str, str]],
    labels: set[str],
    adr_texts: dict[str, str],
    config: dv.Config,
) -> list[dv.Problem]:
    """adr_texts: nội dung các file ADR có trong `changes`, theo đường dẫn."""
    protected = {
        f"decisions/{name}/": layer
        for name, layer in dv.LAYER_DIRS.items()
        if layer in config.protected_layers
    }
    touched: dict[str, int] = {}
    for _, path in changes:
        for prefix, layer in protected.items():
            if path.startswith(prefix) and path.endswith(".md"):
                touched[path] = layer
    adrs = [
        path
        for status, path in changes
        if status != "D"
        and path.startswith(f"{config.adr_dir}/")
        and ADR_FILE.match(path[len(config.adr_dir) + 1:])
    ]
    statuses = {path: adr_status(adr_texts.get(path, "")) for path in adrs}
    problems = [
        dv.Problem(
            path,
            "PROCESS_ADR_STATUS",
            'ADR chưa chốt: sửa dòng "- Trạng thái:" thành "chấp nhận" hoặc "từ chối" trước khi merge',
        )
        for path, status in sorted(statuses.items())
        if status not in ("chấp nhận", "từ chối")
    ]
    problems += [
        dv.Problem(
            path,
            "PROCESS_LEDGER",
            "sổ cái chỉ ghi thêm: khôi phục mục này và ghi mục mới bằng tools/decisions_ledger.py",
        )
        for status, path in changes
        if status != "A" and path.startswith(f"{dv.LEDGER_DIR}/")
    ]
    if not touched:
        return problems

    layers = "/".join(f"L{n}" for n in sorted(set(touched.values())))
    adrs = [path for path in adrs if statuses[path] != "từ chối"]
    first = sorted(touched)[0]
    if not adrs:
        problems.append(
            dv.Problem(
                first,
                "PROCESS_ADR",
                f"PR sửa quyết định {layers} nên phải kèm một ADR trong "
                f"{config.adr_dir}/ADR-NNNN-<tên>.md (xem {config.adr_dir}/TEMPLATE.md)",
            )
        )
    else:
        combined = "\n".join(adr_texts.get(path, "") for path in adrs)
        for path in sorted(touched):
            match = DECISION_ID.match(Path(path).name)
            if match and not re.search(rf"\b{re.escape(match.group(1))}\b", combined):
                problems.append(
                    dv.Problem(
                        path,
                        "PROCESS_ADR_REF",
                        f"ADR trong PR ({', '.join(adrs)}) chưa nhắc tới '{match.group(1)}'",
                    )
                )
    if config.required_label not in labels:
        problems.append(
            dv.Problem(
                first,
                "PROCESS_LABEL",
                f"PR sửa quyết định {layers} nên phải có label '{config.required_label}', "
                "do người có quyền duyệt layer thấp gắn",
            )
        )
    return problems


def git_changes(root: Path, base: str) -> list[tuple[str, str]]:
    result = subprocess.run(
        ["git", "-C", str(root), "diff", "--name-status", "-M", "--relative", f"{base}...HEAD"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "git diff thất bại")
    return parse_name_status(result.stdout)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Kiểm tra quy trình sửa layer thấp.")
    dv.add_common_arguments(parser)
    parser.add_argument("--base", default="origin/main", help="nhánh hoặc commit gốc của PR")
    parser.add_argument(
        "--labels",
        default=os.environ.get("PR_LABELS", ""),
        help="các label của PR, phân cách bằng dấu phẩy (mặc định: biến PR_LABELS)",
    )
    args = parser.parse_args(argv)
    root = args.root.resolve()
    try:
        config = dv.load_config(root)
        changes = git_changes(root, args.base)
    except (RuntimeError, OSError, ValueError) as exc:
        print(f"Không chạy được: {exc}", file=sys.stderr)
        return 2

    adr_texts = {}
    for status, path in changes:
        file = root / path
        if status != "D" and path.startswith(f"{config.adr_dir}/") and file.is_file():
            adr_texts[path] = file.read_text(encoding="utf-8", errors="replace")
    labels = {label.strip() for label in args.labels.split(",") if label.strip()}

    problems = check_process(changes, labels, adr_texts, config)
    dv.print_problems(problems, args.format)
    if problems:
        print(f"\nLỗi: {len(problems)} vấn đề trong quy trình PR.")
        return 1
    print("OK: quy trình sửa layer thấp được tuân thủ (hoặc PR không đụng tới layer được bảo vệ).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
