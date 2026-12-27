#!/usr/bin/env python3
"""Ghi thêm mục vào sổ cái quyết định.

  python tools/decisions_ledger.py record ID [ID ...] --reason "..." [--by TÊN]
  python tools/decisions_ledger.py record --all --reason "Mở sổ"

Chạy sau khi đã sửa xong file quyết định. Mỗi mục chụp lại ngày, người, lý do,
trạng thái, rule và mã băm của file. `--all` ghi cho mọi quyết định đang thiếu
hoặc lệch sổ. Mục đã merge thì không sửa; ghi sai thì ghi thêm mục mới.
Mã thoát: 0 đạt, 2 không chạy được.
"""

from __future__ import annotations

import argparse
import datetime as dt
import subprocess
import sys
from pathlib import Path

import yaml

import decisions_validate as dv


def event_for(previous: dict | None, current: dict | None, opening: bool) -> str:
    if current is None:
        return "removed"
    if previous is None:
        if current["status"] in ("superseded", "deprecated"):
            return current["status"]
        return "opened" if opening else "accepted"
    if current["status"] != previous["status"]:
        if current["status"] in ("accepted", "superseded", "deprecated"):
            return current["status"]
    elif current["rules"] == previous["rules"] and current["layer_confirmed_by"] != previous["layer_confirmed_by"]:
        return "confirmed"
    return "amended"


def build_entry(report: dv.Report, decision_id: str, by: str, reason: str, opening: bool = False) -> dict | None:
    """Mục mới cho quyết định, hoặc None nếu sổ đã khớp. Ném ValueError nếu không ghi được."""
    entries = report.ledger.get(decision_id, [])
    previous = entries[-1] if entries else None
    d = report.index.get(decision_id)
    if d is None:
        if previous is None:
            raise ValueError(f"Không tìm thấy quyết định {decision_id}")
        if previous["event"] == "removed":
            return None
        current = None
    else:
        if not d.schema_ok:
            raise ValueError(f"{d.path} chưa đúng schema; chạy tools/decisions_validate.py")
        if previous is None and d.status not in dv.LEDGER_STATUSES:
            raise ValueError(f"{decision_id} đang là {d.status}: chỉ ghi sổ từ khi accepted")
        current = dv.snapshot(d)
        if previous is not None and all(previous.get(k) == v for k, v in current.items()):
            return None
    entry = {
        "date": report.today.isoformat(),
        "decision": decision_id,
        "event": event_for(previous, current, opening),
        "by": by,
        "reason": reason,
    }
    entry.update(current or {"status": None, "layer_confirmed_by": None, "rules": [], "content_hash": None})
    if previous is not None and entry["date"] < previous["date"]:
        raise ValueError(f"Ngày {entry['date']} sớm hơn mục trước của {decision_id} ({previous['date']})")
    return entry


def write_entry(report: dv.Report, entry: dict) -> str:
    entries = report.ledger.get(entry["decision"], [])
    number = entries[-1]["seq"] + 1 if entries else 1
    rel = f"{dv.LEDGER_DIR}/{entry['decision']}/{number:04d}.yml"
    file = report.root / rel
    file.parent.mkdir(parents=True, exist_ok=True)
    with file.open("x", encoding="utf-8") as handle:
        yaml.safe_dump(entry, handle, sort_keys=False, allow_unicode=True, width=120)
    return rel


def pending(report: dv.Report) -> list[str]:
    """ID các quyết định đang thiếu mục sổ cái hoặc đã đổi so với mục cuối."""
    ids = set()
    for d in report.index.values():
        entries = report.ledger.get(d.id)
        if not entries:
            if d.status in dv.LEDGER_STATUSES:
                ids.add(d.id)
        elif any(entries[-1].get(k) != v for k, v in dv.snapshot(d).items()):
            ids.add(d.id)
    ids |= {i for i, e in report.ledger.items() if i not in report.index and e[-1]["event"] != "removed"}
    return sorted(ids)


def git_user(root: Path) -> str:
    try:
        result = subprocess.run(
            ["git", "-C", str(root), "config", "user.name"], capture_output=True, text=True, timeout=20
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return result.stdout.strip()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ghi thêm mục vào sổ cái quyết định.")
    parser.add_argument("command", choices=["record"])
    parser.add_argument("ids", nargs="*", metavar="ID")
    parser.add_argument("--all", action="store_true", help="mọi quyết định đang thiếu hoặc lệch sổ")
    parser.add_argument("--reason", required=True, help="vì sao thay đổi")
    parser.add_argument("--by", help="người thay đổi (mặc định: git config user.name)")
    dv.add_common_arguments(parser)
    args = parser.parse_args(argv)
    if bool(args.ids) == args.all:
        print("Nêu ID hoặc dùng --all, chọn một trong hai.", file=sys.stderr)
        return 2
    if len(args.reason.strip()) < 5:
        print("--reason quá ngắn: viết rõ vì sao thay đổi.", file=sys.stderr)
        return 2
    report = dv.load_or_exit(args)
    if report is None:
        return 2
    broken = [p for p in report.errors if p.code == "LEDGER"]
    if broken:
        dv.print_problems(broken, args.format)
        print("Sổ cái đang hỏng, không ghi thêm.", file=sys.stderr)
        return 2
    by = (args.by or git_user(report.root)).strip()
    if not by:
        print("Không biết ai thay đổi: thêm --by.", file=sys.stderr)
        return 2

    ids = pending(report) if args.all else list(dict.fromkeys(args.ids))
    try:
        # Dựng đủ mọi mục trước khi ghi, để không ghi dở dang.
        entries = [(i, build_entry(report, i, by, args.reason.strip(), opening=args.all)) for i in ids]
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 2
    for decision_id, entry in entries:
        if entry is None:
            print(f"{decision_id}: sổ đã khớp, không ghi.")
        else:
            print(f"Đã ghi {write_entry(report, entry)} ({entry['event']})")
    if not ids:
        print("Sổ đã khớp, không có gì để ghi.")
    else:
        print("Chạy `python tools/decisions_generate.py` để cập nhật generated/.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
