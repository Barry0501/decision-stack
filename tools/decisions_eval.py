#!/usr/bin/env python3
"""Đo độ chính xác của bộ phân loại layer trên các quyết định đã được xác nhận.

Bộ đánh giá là mọi quyết định `accepted` có `layer_confirmed_by`; đáp án đúng là
layer theo thư mục. Đo ba nguồn của decisions_classify.py:
  rubric     đúng khi layer chấm từ rubric bằng layer đã xác nhận
  heuristic  đúng khi layer đã xác nhận nằm trong các layer được cho là hợp lý
  llm        (tùy chọn, --llm) đúng khi layer Claude gợi ý bằng layer đã xác nhận.
             Quyết định đang đo không nằm trong ví dụ mẫu gửi cho Claude.

  python tools/decisions_eval.py [--llm] [--model M] [--root .]
Công cụ chỉ báo cáo, không chặn merge. Thoát mã 2 khi không chạy được.
"""

from __future__ import annotations

import argparse
import sys

import decisions_classify as dc
import decisions_validate as dv

SMALL_SET = 20


def evaluate(report: dv.Report, llm=None) -> dict:
    """Trả về bộ đánh giá và kết quả từng nguồn.

    Mỗi nguồn có `answers`: danh sách (id, layer đúng, các layer được trả lời),
    và `skipped`: danh sách (id, lý do không trả lời).
    """
    gold = dc.confirmed_decisions(report)
    names = ["rubric", "heuristic"] + (["llm"] if llm is not None else [])
    sources = {name: {"answers": [], "skipped": []} for name in names}
    for d in gold:
        from_rubric = dc.rubric_layer(d.meta.get("rubric"))
        if from_rubric is None:
            sources["rubric"]["skipped"].append((d.id, "chưa có rubric"))
        else:
            sources["rubric"]["answers"].append((d.id, d.layer, [from_rubric]))
        sig = dc.signals(report, d, with_git=False)
        sources["heuristic"]["answers"].append((d.id, d.layer, dc.heuristic_layers(report, d, sig)))
        if llm is not None:
            answer = llm(d)
            if "error" in answer:
                sources["llm"]["skipped"].append((d.id, answer["error"]))
            else:
                sources["llm"]["answers"].append((d.id, d.layer, [answer["layer"]]))
    return {"gold": gold, "sources": sources}


def score(answers: list) -> dict:
    """too_low: gợi ý số layer nhỏ hơn đáp án (làm hệ thống cứng lại).
    too_high: số lớn hơn đáp án (quy tắc quan trọng dễ bị ghi đè)."""
    wrong = [(i, gold, got) for i, gold, got in answers if gold not in got]
    return {
        "total": len(answers),
        "correct": len(answers) - len(wrong),
        "too_low": sum(1 for _, gold, got in wrong if got and max(got) < gold),
        "too_high": sum(1 for _, gold, got in wrong if got and min(got) > gold),
        "wrong": wrong,
    }


def render(result: dict) -> str:
    gold = result["gold"]
    per_layer = {n: sum(1 for d in gold if d.layer == n) for n in range(1, 6)}
    lines = [
        f"Bộ đánh giá: {len(gold)} quyết định đã xác nhận ("
        + ", ".join(f"L{n}: {count}" for n, count in per_layer.items())
        + ")."
    ]
    if len(gold) < SMALL_SET:
        lines.append(f"Lưu ý: dưới {SMALL_SET} mẫu, tỷ lệ chỉ để tham khảo.")
    missing = [f"L{n}" for n, count in per_layer.items() if not count]
    if missing:
        lines.append(f"Lưu ý: chưa có mẫu nào ở {', '.join(missing)}.")

    for name, source in result["sources"].items():
        s = score(source["answers"])
        rate = f"{s['correct']}/{s['total']} ({s['correct'] / s['total']:.0%})" if s["total"] else "không có câu trả lời"
        lines.append(f"\n{name}: {rate}")
        if name == "heuristic" and s["total"]:
            width = sum(len(got) for _, _, got in source["answers"]) / s["total"]
            lines.append(f"  trung bình {width:.1f} layer được cho là hợp lý mỗi quyết định")
        if s["wrong"]:
            lines.append(f"  xếp quá thấp: {s['too_low']}, xếp quá cao: {s['too_high']}")
        for decision, expected, got in s["wrong"]:
            shown = "/".join(f"L{n}" for n in got) or "không layer nào"
            lines.append(f"  sai {decision}: đúng là L{expected}, trả lời {shown}")
        for decision, reason in source["skipped"]:
            lines.append(f"  bỏ qua {decision}: {reason}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Đo độ chính xác của bộ phân loại layer.")
    dv.add_common_arguments(parser)
    parser.add_argument("--llm", action="store_true", help="đo cả gợi ý của Claude")
    dc.add_model_argument(parser)
    args = parser.parse_args(argv)
    report = dv.load_or_exit(args)
    if report is None:
        return 2
    if not dc.confirmed_decisions(report):
        print("Chưa có quyết định accepted nào có `layer_confirmed_by`, không có gì để đo.")
        return 0

    llm = None
    if args.llm:
        llm = dc.make_llm(report, args.model)
        if llm is None:
            return 2

    result = evaluate(report, llm)
    print(render(result))
    if llm is not None and not result["sources"]["llm"]["answers"]:
        print("\nKhông chạy được: LLM không trả lời quyết định nào.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
