#!/usr/bin/env python3
"""Tra cứu quyết định và rule, không cần AI.

  python tools/decisions_query.py                          mọi rule đang accepted
  python tools/decisions_query.py --module M               rule áp dụng cho module M
  python tools/decisions_query.py --subject orders.payment rule của subject và subject con
  python tools/decisions_query.py --layer 1 4 --modality MUST_NOT
  python tools/decisions_query.py --text "giá sàn"         tìm trong tiêu đề, mô tả, rule
  python tools/decisions_query.py SPEC-ORD-005             xem một quyết định và lịch sử
  python tools/decisions_query.py --as-of 2026-12-27       rule tại một ngày, lấy từ sổ cái

Các điều kiện cộng dồn. --as-of không dùng được với --module, --text và --status
vì sổ cái không chụp phạm vi, mô tả. --json để đưa sang công cụ khác.
Mã thoát: 0 đạt (kể cả không có kết quả), 2 không chạy được.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys

import decisions_validate as dv

OVERRIDE_KINDS = ("shadowed", "specific", "newer")


def _row(layer, rule_id, subject, modality, value, status, **extra) -> dict:
    return {
        "layer": layer,
        "rule": rule_id,
        "subject": subject,
        "modality": modality,
        "value": value,
        "status": status,
        **extra,
    }


def current_rules(report: dv.Report, module: str | None = None) -> list[dict]:
    """Rule của các file hiện tại. overridden_by: rule đã thắng nó (trong module, nếu nêu)."""
    cfg = report.config

    def applies(rule: dv.Rule) -> bool:
        if module is None:
            return True
        scope = cfg.expand_scope(rule.decision.scope)
        return scope is None or bool(scope & cfg.module_pairs(module))

    overridden = {
        res.loser.id: res.winner.id
        for res in report.resolutions
        if res.kind in OVERRIDE_KINDS and applies(res.winner)
    }
    return [
        _row(
            r.layer,
            r.id,
            r.subject,
            r.modality,
            r.value,
            r.decision.status,
            overridden_by=overridden.get(r.id),
        )
        for r in report.rules.values()
        if applies(r)
    ]


def rules_as_of(report: dv.Report, day: dt.date) -> list[dict]:
    """Rule đang accepted theo mục sổ cái mới nhất tính đến hết ngày `day`."""
    layer_of = {prefix: layer for layer, prefix in dv.LAYER_PREFIX.items()}
    rows = []
    for decision_id, entries in report.ledger.items():
        known = [e for e in entries if dv.parse_date(e["date"]) <= day]
        if not known:
            continue
        entry = known[-1]
        for r in entry["rules"]:
            rows.append(
                _row(
                    layer_of[decision_id.split("-")[0]],
                    r["id"],
                    r["subject"],
                    r["modality"],
                    r.get("value"),
                    entry["status"],
                    since=entry["date"],
                )
            )
    return rows


def select(rows: list[dict], ids=None, subject=None, layers=None, modality=None, status="accepted") -> list[dict]:
    def keep(row: dict) -> bool:
        decision_id = row["rule"].rsplit(".R", 1)[0]
        return (
            (not ids or row["rule"] in ids or decision_id in ids)
            and (not subject or row["subject"] == subject or row["subject"].startswith(subject.rstrip(".") + "."))
            and (not layers or row["layer"] in layers)
            and (not modality or row["modality"] == modality)
            and (status == "all" or row["status"] == status)
        )

    return sorted(filter(keep, rows), key=lambda r: (r["layer"] or 9, r["subject"], r["rule"]))


def matching_text(report: dv.Report, text: str) -> set[str]:
    """ID quyết định có chuỗi này trong tiêu đề, mô tả hoặc rule (không phân biệt hoa thường)."""
    needle = text.casefold()
    found = set()
    for d in report.index.values():
        parts = [d.id, d.title, d.body] + [f"{r.subject} {r.modality} {r.value or ''}" for r in d.rules]
        if needle in "\n".join(parts).casefold():
            found.add(d.id)
    return found


def format_rows(rows: list[dict]) -> str:
    if not rows:
        return "Không có kết quả."
    cells = []
    for r in rows:
        line = [f"L{r['layer']}", r["rule"], r["subject"], r["modality"]]
        notes = "" if r["value"] is None else str(r["value"])
        if r["status"] != "accepted":
            notes += f" [{r['status']}]"
        if r.get("overridden_by"):
            notes += f" [bị {r['overridden_by']} ghi đè]"
        cells.append((line, notes.strip()))
    widths = [max(len(line[i]) for line, _ in cells) for i in range(4)]
    body = [
        "  ".join([*(part.ljust(width) for part, width in zip(line, widths)), notes]).rstrip()
        for line, notes in cells
    ]
    return "\n".join(body + [f"\n{len(rows)} rule."])


def format_decision(report: dv.Report, decision_id: str) -> str:
    d = report.index.get(decision_id)
    history = report.ledger.get(decision_id, [])
    if d is None:
        out = [f"{decision_id}: không còn file"]
    else:
        out = [
            f"{d.id}  {d.title}".rstrip(),
            f"L{d.layer} · {d.status} · ngày {d.meta.get('date') or '?'} · scope {', '.join(d.scope)}",
            f"Dựa vào: {', '.join(d.depends_on) or '—'}",
            f"File: {d.path}",
            "",
            format_rows(select(current_rules(report), ids={d.id}, status="all")),
        ]
        if d.body.strip():
            out += ["", d.body.strip()]
    if history:
        out += ["", "Lịch sử:"]
        out += [f"  {e['date']}  {e['event']}  {e['by']}: {e['reason']}" for e in history]
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Tra cứu quyết định và rule.")
    parser.add_argument("ids", nargs="*", metavar="ID", help="ID quyết định hoặc rule")
    parser.add_argument("--module", help="chỉ rule áp dụng cho module này")
    parser.add_argument("--subject", help="subject hoặc tiền tố, ví dụ orders.payment")
    parser.add_argument("--layer", type=int, nargs="+", choices=list(dv.LAYER_PREFIX))
    parser.add_argument("--modality", type=str.upper, choices=["MUST", "MUST_NOT", "SHOULD", "VALUE"])
    parser.add_argument("--text", help="tìm trong tiêu đề, mô tả và rule")
    parser.add_argument("--status", choices=["accepted", "draft", "superseded", "deprecated", "all"])
    parser.add_argument("--as-of", type=dt.date.fromisoformat, metavar="YYYY-MM-DD")
    parser.add_argument("--json", action="store_true", help="in JSON")
    dv.add_common_arguments(parser)
    args = parser.parse_args(argv)
    if args.as_of and (args.module or args.text or args.status):
        print("--as-of không dùng được với --module, --text, --status.", file=sys.stderr)
        return 2
    report = dv.load_or_exit(args)
    if report is None:
        return 2
    if args.module and args.module not in report.config.modules:
        known = ", ".join(sorted(report.config.modules)) or "chưa khai module nào"
        print(f"Không có module '{args.module}'. Có: {known}", file=sys.stderr)
        return 2
    if report.errors:
        print(
            f"Lưu ý: kho đang có {len(report.errors)} lỗi, kết quả có thể thiếu hoặc sai.",
            file=sys.stderr,
        )

    ids = set(args.ids)
    unknown = sorted(i for i in ids if i not in report.index and i not in report.rules and i not in report.ledger)
    if unknown and not args.as_of:
        print(f"Không tìm thấy: {', '.join(unknown)}", file=sys.stderr)
        return 2

    filters = (args.module, args.subject, args.layer, args.modality, args.text, args.status, args.as_of)
    whole_decisions = ids and not any(filters) and not args.json and all(i not in report.rules for i in ids)
    if whole_decisions:
        print("\n\n".join(format_decision(report, i) for i in args.ids))
        return 0

    if args.as_of:
        rows = rules_as_of(report, args.as_of)
        if not report.ledger:
            print("Kho chưa có sổ cái nên không tra được theo ngày.", file=sys.stderr)
            return 2
    else:
        rows = current_rules(report, args.module)
    if args.text:
        found = matching_text(report, args.text)
        ids_of_text = {r["rule"] for r in rows if r["rule"].rsplit(".R", 1)[0] in found}
        rows = [r for r in rows if r["rule"] in ids_of_text]
    # Hỏi đích danh ID thì không giấu bản draft hay đã thay thế.
    status = args.status or ("all" if ids else "accepted")
    rows = select(rows, ids, args.subject, args.layer, args.modality, status)

    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        print(format_rows(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
