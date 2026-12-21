#!/usr/bin/env python3
"""Chạy các check gắn với rule đang có hiệu lực lên một thư mục code.

  python tools/run_checks.py --target <thư mục code> [--module <tên module>] [--strict]

- Mỗi check là một file trong checks/, được gọi `python <check> <target>`:
  mã thoát 0 là đạt, khác 0 là vi phạm. Hiện chỉ chạy được check .py; loại
  khác (.rego, ruleset Spectral...) được báo BỎ QUA, và là lỗi khi --strict.
- --module: nếu module có waiver còn hạn cho một rule, vi phạm rule đó được
  báo MIỄN thay vì lỗi.
- Quét annotation `@rule <ID>` trong code: trỏ tới rule không tồn tại là lỗi.
- Độ phủ: rule nào không có `check` và cũng không có test nào gắn `@rule` thì
  bị báo CHƯA PHỦ. Đó là lỗi nếu rule thuộc layer trong coverage.required_layers
  (decision-stack.yml). Có --module thì chỉ xét rule áp dụng cho module đó.
  Dùng --no-coverage để bỏ phần này.

Mã thoát: 0 đạt, 1 có vi phạm, 2 không chạy được.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

import decisions_validate as dv

ANNOTATION = re.compile(r"@rule\s+((?:INV|PRN|STD|SPEC|LOC)(?:-[A-Z][A-Z0-9]*)?-\d{3}\.R\d+)")
SKIP_DIRS = {".git", "node_modules", "build", "dist", ".dart_tool", ".venv", "__pycache__"}
MAX_FILE_BYTES = 1_000_000


def collect_checks(report: dv.Report) -> dict[str, list[dv.Rule]]:
    checks: dict[str, list[dv.Rule]] = {}
    for rule in sorted(report.effective_rules(), key=lambda r: r.id):
        if rule.check:
            checks.setdefault(rule.check, []).append(rule)
    return checks


def waived_rules(report: dv.Report, module: str | None) -> dict[str, dv.Waiver]:
    if module is None:
        return {}
    return {w.target_rule: w for w in report.active_waivers() if w.granted_to == module}


def scan_annotations(target: Path) -> dict[str, list[str]]:
    """Trả về {ID rule: [file có annotation]}."""
    found: dict[str, list[str]] = {}
    for file in sorted(target.rglob("*")):
        rel = file.relative_to(target)
        if not file.is_file() or SKIP_DIRS & set(rel.parts):
            continue
        try:
            if file.stat().st_size > MAX_FILE_BYTES:
                continue
            text = file.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        for rule_id in ANNOTATION.findall(text):
            found.setdefault(rule_id, []).append(rel.as_posix())
    return found


def rules_in_scope(report: dv.Report, module: str | None) -> list[dv.Rule]:
    """Rule đang hiệu lực mà code này phải tuân theo."""
    cfg = report.config
    overridden = report.overridden_rule_ids()
    pairs = cfg.module_pairs(module) if module else None
    rules = []
    for rule in report.effective_rules():
        if rule.id in overridden or rule.layer is None:
            continue
        scope = cfg.expand_scope(rule.decision.scope)
        if pairs is None or scope is None or scope & pairs:
            rules.append(rule)
    return sorted(rules, key=lambda r: (r.layer, r.id))


def coverage(
    report: dv.Report, module: str | None, annotations: dict[str, list[str]]
) -> tuple[list[dv.Rule], list[dv.Rule], int]:
    """Trả về (rule bắt buộc chưa phủ, rule không bắt buộc chưa phủ, tổng số rule xét)."""
    waived = waived_rules(report, module)
    required, optional = [], []
    rules = rules_in_scope(report, module)
    for rule in rules:
        if rule.check or rule.id in annotations or rule.id in waived:
            continue
        if rule.layer in report.config.coverage_layers:
            required.append(rule)
        else:
            optional.append(rule)
    return required, optional, len(rules)


def run(
    report: dv.Report,
    target: Path,
    module: str | None,
    strict: bool,
    with_coverage: bool = True,
) -> int:
    waived = waived_rules(report, module)
    failed = skipped = 0
    checks = collect_checks(report)
    for check, rules in checks.items():
        ids = ", ".join(r.id for r in rules)
        file = report.root / check
        if file.suffix != ".py":
            skipped += 1
            print(f"BỎ QUA  {check} ({ids}): chưa có trình chạy cho loại file '{file.suffix}'")
            continue
        if not file.is_file():
            failed += 1
            print(f"LỖI     {check} ({ids}): không tìm thấy file")
            continue
        result = subprocess.run(
            [sys.executable, str(file), str(target)], capture_output=True, text=True
        )
        output = (result.stdout + result.stderr).rstrip()
        if result.returncode == 0:
            status = "ĐẠT    "
        elif all(r.id in waived for r in rules):
            waiver = waived[rules[0].id]
            status = f"MIỄN    [{waiver.id}, hết hạn {waiver.expires.isoformat()}]"
        else:
            status = "VI PHẠM"
            failed += 1
        print(f"{status} {check} ({ids})")
        for line in output.splitlines():
            print(f"        {line}")

    annotations = scan_annotations(target)
    unknown = {rid: files for rid, files in annotations.items() if rid not in report.rules}
    for rule_id, files in sorted(unknown.items()):
        failed += 1
        print(f"LỖI     @rule {rule_id} trỏ tới rule không tồn tại: {', '.join(sorted(set(files)))}")

    known = len(annotations) - len(unknown)
    if with_coverage:
        required, optional, total = coverage(report, module, annotations)
        where = f"module {module}" if module else "mọi module"
        covered = total - len(required) - len(optional)
        print(f"\nĐộ phủ ({where}): {covered}/{total} rule có check hoặc test gắn @rule.")
        for rule in required:
            failed += 1
            print(
                f"CHƯA PHỦ {rule.id} (L{rule.layer}, {rule.subject}): thêm `check` cho rule, "
                f"hoặc gắn `@rule {rule.id}` vào test kiểm chứng nó"
            )
        for rule in optional:
            print(f"chưa phủ {rule.id} (L{rule.layer}, {rule.subject}): không bắt buộc ở layer này")
    print(
        f"\n{len(checks)} check, {failed} lỗi, {skipped} bỏ qua, "
        f"{known} rule được gắn annotation trong code."
    )
    if failed or (strict and skipped):
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Chạy check của các rule lên một thư mục code.")
    dv.add_common_arguments(parser)
    parser.add_argument("--target", type=Path, required=True, help="thư mục code cần kiểm tra")
    parser.add_argument("--module", help="module của code này, để áp dụng waiver cấp cho module")
    parser.add_argument("--strict", action="store_true", help="check bị bỏ qua cũng tính là lỗi")
    parser.add_argument("--no-coverage", action="store_true", help="không xét rule chưa có bằng chứng")
    args = parser.parse_args(argv)
    report = dv.load_or_exit(args)
    if report is None:
        return 2
    if not args.target.is_dir():
        print(f"Không tìm thấy thư mục {args.target}", file=sys.stderr)
        return 2
    if args.module and report.config.modules and args.module not in report.config.modules:
        print(f"Module '{args.module}' chưa được khai trong {dv.CONFIG_FILE}", file=sys.stderr)
        return 2
    if report.errors:
        print("Lưu ý: kho quyết định đang có lỗi, hãy chạy tools/decisions_validate.py.\n")
    return run(report, args.target.resolve(), args.module, args.strict, not args.no_coverage)


if __name__ == "__main__":
    sys.exit(main())
