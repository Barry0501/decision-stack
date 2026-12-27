#!/usr/bin/env python3
"""Sinh thư mục generated/ từ kho quyết định.

  generated/precedence-graph.md        đồ thị depends_on theo layer
  generated/effective-rules/<module>.md  bộ quy tắc hiệu lực cuối cùng của từng module
  generated/subjects.md                tra cứu danh mục subject và rule đang dùng
  generated/ledger.md                  lịch sử từng quyết định và rule, lấy từ sổ cái

  python tools/decisions_generate.py           ghi file
  python tools/decisions_generate.py --check   chỉ kiểm tra file đã cập nhật chưa (dùng trong CI)

Nội dung phụ thuộc vào ngày chạy ở đúng một điểm: waiver còn hạn hay không.
Mã thoát: 0 đạt, 1 generated/ lỗi thời (với --check) hoặc kho có lỗi, 2 không chạy được.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import decisions_validate as dv

HEADER = "<!-- Sinh tự động bởi tools/decisions_generate.py. Không sửa tay. -->\n\n"
GENERATED_DIR = "generated"


def _cell(value) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def _table(headers: list[str], rows: list[list]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    lines += ["| " + " | ".join(_cell(c) for c in row) + " |" for row in rows]
    return "\n".join(lines) + "\n"


def _requirement(rule: dv.Rule) -> str:
    return rule.modality if rule.value is None else f"{rule.modality} `{rule.value}`"


def precedence_graph(report: dv.Report) -> str:
    out = [
        HEADER + "# Đồ thị ưu tiên\n",
        "Mũi tên đi từ quyết định tới quyết định mà nó dựa vào. L1 thắng mọi layer khác.\n",
        "```mermaid",
        "graph BT",
    ]
    node = lambda decision_id: decision_id.replace("-", "_")  # noqa: E731
    for layer in sorted(dv.LAYER_NAMES):
        members = sorted(
            (d for d in report.index.values() if d.layer == layer), key=lambda d: d.id
        )
        if not members:
            continue
        out.append(f'  subgraph L{layer}["L{layer} {dv.LAYER_NAMES[layer]}"]')
        for d in members:
            title = d.title.replace('"', "#quot;")
            suffix = "" if d.status == "accepted" else f" ({d.status})"
            label = f"{d.id}{suffix}" + (f"<br/>{title}" if title else "")
            out.append(f'    {node(d.id)}["{label}"]')
        out.append("  end")
    for d in sorted(report.index.values(), key=lambda d: d.id):
        for dep in sorted(set(d.depends_on)):
            if dep in report.index and dep != d.id:
                out.append(f"  {node(d.id)} --> {node(dep)}")
    out.append("```")
    return "\n".join(out) + "\n"


def effective_rules(report: dv.Report, module: str) -> str:
    cfg = report.config
    pairs = cfg.module_pairs(module)

    def applies(rule: dv.Rule) -> bool:
        scope = cfg.expand_scope(rule.decision.scope)
        return scope is None or bool(scope & pairs)

    rules = sorted(
        (r for r in report.effective_rules() if applies(r)),
        key=lambda r: (r.layer or 9, r.subject, r.id),
    )
    module_waivers = {
        w.target_rule: w for w in report.active_waivers() if w.granted_to == module
    }
    in_force, not_in_force = [], []
    for rule in rules:
        notes, lost_to = [], None
        for res in report.resolutions:
            if res.loser is rule and applies(res.winner):
                if res.kind == "waived":
                    notes.append(
                        f"Có hiệu lực nhờ waiver {res.waiver.id} (hết hạn "
                        f"{res.waiver.expires.isoformat()}), lệch khỏi `{res.winner.id}`"
                    )
                elif res.kind == "unresolved":
                    notes.append(f"Xung đột chưa giải với `{res.winner.id}`")
                else:
                    reason = {
                        "shadowed": "layer thấp thắng",
                        "specific": "scope hẹp hơn thắng",
                        "newer": "quyết định mới hơn thắng",
                    }[res.kind]
                    lost_to = f"Bị `{res.winner.id}` ghi đè ({reason})"
            elif res.winner is rule and applies(res.loser):
                if res.kind == "waived":
                    notes.append(
                        f"Miễn cho `{res.loser.id}` theo {res.waiver.id} đến "
                        f"{res.waiver.expires.isoformat()}"
                    )
                elif res.kind == "unresolved":
                    notes.append(f"Xung đột chưa giải với `{res.loser.id}`")
        if rule.id in module_waivers:
            waiver = module_waivers[rule.id]
            notes.append(
                f"Module được miễn theo {waiver.id} đến {waiver.expires.isoformat()}"
            )
        row = [
            f"L{rule.layer}",
            f"`{rule.subject}`",
            _requirement(rule),
            f"`{rule.id}`",
        ]
        if lost_to:
            not_in_force.append(row + [lost_to])
        else:
            in_force.append(row + ["; ".join(notes) or "—"])

    domains = ", ".join(cfg.modules.get(module, ())) or "không có"
    out = [
        HEADER + f"# Quy tắc hiệu lực: {module}\n",
        f"Lĩnh vực của module: {domains}.\n",
        "Khi hai rule mâu thuẫn, layer thấp hơn thắng. File này đã áp dụng thứ tự ưu tiên "
        "đó, nên chỉ cần đọc bảng dưới.\n",
        f"## Đang hiệu lực ({len(in_force)})\n",
    ]
    if in_force:
        out.append(_table(["Layer", "Subject", "Yêu cầu", "Rule", "Ghi chú"], in_force))
    else:
        out.append("Chưa có rule nào.\n")
    if not_in_force:
        out.append(f"## Không có hiệu lực ({len(not_in_force)})\n")
        out.append(_table(["Layer", "Subject", "Yêu cầu", "Rule", "Lý do"], not_in_force))
    return "\n".join(out)


def subjects_page(report: dv.Report) -> str:
    used: dict[str, list[dv.Rule]] = {}
    for rule in sorted(report.rules.values(), key=lambda r: (r.layer or 9, r.id)):
        if rule.decision.status in dv.LIVE_STATUSES:
            used.setdefault(rule.subject, []).append(rule)
    out = [
        HEADER + "# Danh mục subject\n",
        f"Nguồn: `{dv.SUBJECTS_FILE}`. Trước khi thêm subject mới, tìm ở đây xem đã có tên "
        "tương đương chưa. Hai rule chỉ được so xung đột khi dùng cùng một subject.\n",
    ]
    for namespace in sorted(report.namespaces):
        info = report.namespaces[namespace]
        members = sorted(s for s in report.subjects if s.split(".")[0] == namespace)
        flag = " (nhạy cảm)" if info.get("sensitive") is True else ""
        out.append(f"## `{namespace}`{flag}\n")
        out.append(info["description"] + ".\n")
        if not members:
            out.append("Chưa có subject nào.\n")
            continue
        rows = []
        for subject in members:
            entry = report.subjects[subject]
            rules = ", ".join(f"`{r.id}` (L{r.layer})" for r in used.get(subject, [])) or "chưa dùng"
            values = ", ".join(f"`{v}`" for v in entry.get("values", [])) or "tự do"
            aliases = ", ".join(f"`{a}`" for a in entry.get("aliases", [])) or "—"
            rows.append([f"`{subject}`", entry["description"], values, rules, aliases])
        out.append(_table(["Subject", "Điều chỉnh", "Giá trị", "Rule đang dùng", "Không dùng tên"], rows))
    return "\n".join(out)


def _rule_value(rule: dict | None) -> str:
    if rule is None:
        return "—"
    value = f" `{rule['value']}`" if "value" in rule else ""
    return f"`{rule['subject']}` {rule['modality']}{value}"


def ledger_page(report: dv.Report) -> str:
    entries = sorted(
        (e for items in report.ledger.values() for e in items),
        key=lambda e: (e["date"], e["decision"], e["seq"]),
    )
    out = [
        HEADER + "# Sổ cái quyết định\n",
        f"Nguồn: `{dv.LEDGER_DIR}/`. Sổ chỉ ghi thêm.\n",
        "## Theo thời gian\n",
        _table(
            ["Ngày", "Quyết định", "Sự kiện", "Người", "Lý do"],
            [[e["date"], f"`{e['decision']}` #{e['seq']}", e["event"], e["by"], e["reason"]] for e in entries],
        ),
        "## Lịch sử rule\n",
    ]
    rows = []
    for decision_id in sorted(report.ledger):
        before: dict[str, dict] = {}
        for entry in report.ledger[decision_id]:
            after = {r["id"]: r for r in entry["rules"]}
            for rule_id in sorted(before.keys() | after.keys()):
                if before.get(rule_id) != after.get(rule_id):
                    rows.append(
                        [f"`{rule_id}`", entry["date"], _rule_value(before.get(rule_id)), _rule_value(after.get(rule_id))]
                    )
            before = after
    rows.sort(key=lambda row: row[0])
    out.append(_table(["Rule", "Ngày", "Trước", "Sau"], rows) if rows else "Chưa có rule nào.\n")
    return "\n".join(out)


def render(report: dv.Report) -> dict[str, str]:
    files = {
        f"{GENERATED_DIR}/precedence-graph.md": precedence_graph(report),
    }
    for module in sorted(report.config.modules):
        files[f"{GENERATED_DIR}/effective-rules/{module}.md"] = effective_rules(report, module)
    if report.subjects is not None:
        files[f"{GENERATED_DIR}/subjects.md"] = subjects_page(report)
    if report.ledger:
        files[f"{GENERATED_DIR}/ledger.md"] = ledger_page(report)
    return files


def stale_files(root: Path, files: dict[str, str]) -> list[str]:
    """File trên đĩa khác nội dung sẽ sinh, thiếu, hoặc thừa."""
    stale = []
    for rel, content in files.items():
        file = root / rel
        if not file.is_file() or file.read_text(encoding="utf-8") != content:
            stale.append(rel)
    generated = root / GENERATED_DIR
    if generated.is_dir():
        for file in sorted(generated.rglob("*.md")):
            rel = file.relative_to(root).as_posix()
            if rel not in files:
                stale.append(f"{rel} (thừa)")
    return stale


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Sinh generated/ từ kho quyết định.")
    dv.add_common_arguments(parser)
    parser.add_argument("--check", action="store_true", help="không ghi, chỉ kiểm tra đã cập nhật")
    args = parser.parse_args(argv)
    report = dv.load_or_exit(args)
    if report is None:
        return 2
    if report.errors:
        print(
            f"Kho quyết định có {len(report.errors)} lỗi, không sinh generated/. "
            "Chạy tools/decisions_validate.py để xem.",
            file=sys.stderr,
        )
        return 1

    files = render(report)
    if args.check:
        stale = stale_files(report.root, files)
        if stale:
            for rel in stale:
                print(f"{rel}: lỗi thời")
            print("\nChạy `python tools/decisions_generate.py` rồi commit kết quả.")
            return 1
        print(f"OK: {len(files)} file trong generated/ đã cập nhật.")
        return 0

    wanted = {report.root / rel for rel in files}
    generated = report.root / GENERATED_DIR
    if generated.is_dir():
        for file in generated.rglob("*.md"):
            if file not in wanted:
                file.unlink()
    for rel, content in files.items():
        file = report.root / rel
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content, encoding="utf-8")
    print(f"Đã ghi {len(files)} file vào generated/.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
