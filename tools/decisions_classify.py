#!/usr/bin/env python3
"""Gợi ý và đối chiếu layer của từng quyết định.

Ba nguồn được so với layer khai báo:
  rubric     đáp án của người viết (trường `rubric` trong front matter), chấm bằng luật cố định
  heuristic  tín hiệu máy đo được: phạm vi, số quyết định phụ thuộc, từ khóa, chủ đề nhạy cảm
  llm        (tùy chọn, --llm) Claude đọc nội dung và gợi ý layer; chỉ là tín hiệu tham khảo

Cần người xác nhận (`layer_confirmed_by` trong front matter) khi:
  - quyết định nằm ở L1 hoặc L2
  - rubric cho ra layer khác layer khai báo
  - quyết định chạm chủ đề nhạy cảm (money, auth, pii, legal) mà không nằm ở L1
Thiếu xác nhận thì verdict là flag_for_human và công cụ thoát mã 1.
Heuristic và LLM lệch chỉ sinh ghi chú tham khảo, không chặn.

  python tools/decisions_classify.py [--only ID ...] [--llm] [--all]
Mặc định chỉ in các quyết định có cờ hoặc ghi chú; --all in tất cả.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys

import yaml

import decisions_validate as dv

KEYWORDS = {
    1: ("bất kể", "không bao giờ", "luôn luôn", "không cho phép", "tuyệt đối", "never", "always"),
    2: ("ưu tiên", "nên ", "định hướng", "nguyên tắc", "prefer", "should"),
    3: ("chuẩn", "định dạng", "quy ước", "đặt tên", "format", "naming", "convention"),
}
RUBRIC_ORDER = (
    ("harmful_if_violated", 1),
    ("cross_module_guidance", 2),
    ("shared_convention", 3),
    ("single_module_behavior", 4),
)
PROMOTE_IN_DEGREE = 3
CHURN_COMMITS = 4
CHURN_WINDOW = "180 days ago"
DEFAULT_MODEL = "claude-sonnet-5-5"

LLM_SYSTEM = """Bạn phân loại quyết định kỹ thuật vào một trong 5 layer của mô hình phân cấp \
hiệu lực. Layer thấp thắng layer cao khi xung đột.

Hỏi lần lượt từ layer thấp lên, câu nào trả lời "có" đầu tiên thì dừng:
1. Invariant: vi phạm thì hỏng dữ liệu, mất tiền, lộ bảo mật hoặc phạm pháp, bất kể ngữ cảnh, \
và kiểm chứng được bằng máy.
2. Principle: định hướng áp dụng cho mọi module, có nhiều cách hiện thực hợp lệ.
3. Standard: cách làm cụ thể dùng chung cho từ 2 module trở lên (định dạng, đặt tên, quy ước).
4. Spec: chỉ nói về hành vi nghiệp vụ của một module hoặc tính năng.
5. Local: chỉ ảnh hưởng một màn hình, một ticket hay một cấu hình.

Phân loại theo thuộc tính của quyết định, không theo chủ đề: "bảo mật" có thể nằm ở cả 5 layer. \
Xếp nhầm một quyết định thường vào layer 1 làm hệ thống cứng lại, vì layer 1 không có ngoại lệ. \
Xếp nhầm một invariant lên layer cao làm nó bị ghi đè. Chỉ dựa vào nội dung quyết định được đưa; \
layer mà tác giả khai không được cung cấp để bạn đánh giá độc lập."""

LLM_SCHEMA = {
    "type": "object",
    "properties": {
        "layer": {"type": "integer", "enum": [1, 2, 3, 4, 5]},
        "rubric_question": {
            "type": "integer",
            "enum": [1, 2, 3, 4, 5],
            "description": "Câu hỏi đầu tiên trả lời 'có'",
        },
        "reason": {"type": "string", "description": "Một hoặc hai câu, tiếng Việt"},
    },
    "required": ["layer", "rubric_question", "reason"],
    "additionalProperties": False,
}


def rubric_layer(rubric) -> int | None:
    if not isinstance(rubric, dict):
        return None
    for key, layer in RUBRIC_ORDER:
        if rubric.get(key) is True:
            # L1 đòi cả hai: gây hại nếu vi phạm và kiểm chứng được bằng máy.
            if layer == 1 and rubric.get("machine_checkable") is not True:
                continue
            return layer
    return 5


def decision_text(d: dv.Decision) -> str:
    parts = [d.title, d.body] + [f"{r.subject} {r.modality} {r.value or ''}" for r in d.rules]
    return "\n".join(p for p in parts if p).casefold()


def change_count(report: dv.Report, d: dv.Decision) -> int | None:
    """Số commit đụng tới file trong 180 ngày gần đây. None nếu không có git."""
    try:
        result = subprocess.run(
            ["git", "-C", str(report.root), "log", "--oneline", f"--since={CHURN_WINDOW}", "--", d.path],
            capture_output=True,
            text=True,
            timeout=20,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        return None
    return len(result.stdout.splitlines())


def signals(report: dv.Report, d: dv.Decision, with_git: bool = True) -> dict:
    cfg = report.config
    text = decision_text(d)
    sensitive = sorted(
        {r.subject for r in d.rules if r.subject.split(".")[0] in cfg.sensitive_subjects}
    )
    in_degree = sum(
        1
        for other in report.index.values()
        if other is not d and other.status in dv.LIVE_STATUSES and d.id in other.depends_on
    )
    result = {
        "scope": d.scope,
        "scope_modules": len(cfg.modules_covered(d.scope)),
        "in_degree": in_degree,
        "keywords": {
            f"L{layer}": [w.strip() for w in words if w in text]
            for layer, words in KEYWORDS.items()
            if any(w in text for w in words)
        },
        "sensitive_subjects": sensitive,
    }
    if isinstance(d.meta.get("reversibility"), str):
        result["reversibility"] = d.meta["reversibility"]
    if with_git:
        commits = change_count(report, d)
        if commits is not None:
            result["commits_180d"] = commits
    return result


def heuristic_layers(report: dv.Report, d: dv.Decision, sig: dict) -> list[int]:
    """Các layer mà tín hiệu máy đo được cho là hợp lý."""
    cfg = report.config
    whole_system = "*" in d.scope
    cross_cutting = any(tag in cfg.domains for tag in d.scope) or sig["scope_modules"] >= 2
    keywords = sig["keywords"]
    plausible: set[int] = set()
    if sig["sensitive_subjects"] or "L1" in keywords:
        plausible.add(1)
    if whole_system:
        plausible |= {2, 3}
        if "L1" in keywords:
            plausible.add(1)
    elif cross_cutting:
        plausible.add(3)
        if "L2" in keywords:
            plausible.add(2)
    else:
        plausible |= {4, 5}
    return sorted(plausible)


def llm_suggestion(d: dv.Decision, examples: list[dv.Decision], client, model: str) -> dict:
    """Hỏi Claude layer gợi ý. Trả về {'layer', 'reason'} hoặc {'error'}."""
    import anthropic

    def render(decision: dv.Decision) -> str:
        rules = "\n".join(
            f"- {r.subject}: {r.modality}" + (f" {r.value}" if r.value is not None else "")
            for r in decision.rules
        )
        return (
            f"Tiêu đề: {decision.title or '(không có)'}\n"
            f"Phạm vi: {', '.join(decision.scope)}\n"
            f"Rule:\n{rules or '(không có)'}\n"
            f"Nội dung:\n{decision.body or '(không có)'}"
        )

    system = LLM_SYSTEM
    if examples:
        shown = "\n\n".join(
            f"<vi_du layer=\"{e.layer}\">\n{render(e)}\n</vi_du>" for e in examples
        )
        system += "\n\nCác phân loại đã được người xác nhận, dùng làm ví dụ mẫu:\n\n" + shown
    try:
        response = client.messages.create(
            model=model,
            max_tokens=4096,
            system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            output_config={
                "effort": "low",
                "format": {"type": "json_schema", "schema": LLM_SCHEMA},
            },
            messages=[
                {"role": "user", "content": f"Phân loại quyết định sau.\n\n{render(d)}"}
            ],
        )
    except anthropic.AuthenticationError:
        return {"error": "chưa đăng nhập API: chạy `ant auth login` hoặc đặt ANTHROPIC_API_KEY"}
    except anthropic.RateLimitError:
        return {"error": "bị giới hạn tốc độ, thử lại sau"}
    except anthropic.APIStatusError as exc:
        return {"error": f"API trả lỗi {exc.status_code}: {exc.message}"}
    except anthropic.APIConnectionError:
        return {"error": "không kết nối được tới API"}
    if response.stop_reason != "end_turn":
        return {"error": f"không có kết quả (stop_reason: {response.stop_reason})"}
    text = next((b.text for b in response.content if b.type == "text"), "")
    try:
        data = json.loads(text)
        return {"layer": int(data["layer"]), "reason": str(data["reason"])}
    except (ValueError, KeyError, TypeError):
        return {"error": "kết quả không đúng định dạng"}


def confirmed_decisions(report: dv.Report) -> list[dv.Decision]:
    """Quyết định accepted có layer đã được người xác nhận, xếp theo ID."""
    return sorted(
        (
            d
            for d in report.index.values()
            if d.status == "accepted"
            and d.layer is not None
            and str(d.meta.get("layer_confirmed_by") or "").strip()
        ),
        key=lambda d: d.id,
    )


def make_llm(report: dv.Report, model: str):
    """Trả về hàm hỏi Claude cho từng quyết định, hoặc None nếu thiếu thư viện.

    Quyết định đang được hỏi không bao giờ nằm trong ví dụ mẫu của chính nó.
    """
    try:
        import anthropic
    except ImportError:
        print("--llm cần thư viện anthropic: pip install -r requirements-llm.txt", file=sys.stderr)
        return None
    client = anthropic.Anthropic()
    confirmed = confirmed_decisions(report)

    def llm(d: dv.Decision) -> dict:
        examples = [e for e in confirmed if e is not d][:20]
        return llm_suggestion(d, examples, client, model)

    return llm


def add_model_argument(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--model",
        default=os.environ.get("DECISIONS_LLM_MODEL", DEFAULT_MODEL),
        help=f"model dùng cho --llm (mặc định {DEFAULT_MODEL})",
    )


def classify(report: dv.Report, d: dv.Decision, llm=None, with_git: bool = True) -> dict:
    """llm: hàm nhận Decision, trả về kết quả của llm_suggestion; None để bỏ qua."""
    declared = d.layer
    sig = signals(report, d, with_git)
    from_rubric = rubric_layer(d.meta.get("rubric"))
    plausible = heuristic_layers(report, d, sig)
    confirmed_by = d.meta.get("layer_confirmed_by")

    flags, advisories = [], []
    if declared in (1, 2):
        flags.append(f"mọi quyết định L{declared} cần người xác nhận layer")
    if from_rubric is None:
        advisories.append("chưa có rubric trong front matter")
    elif from_rubric != declared:
        flags.append(f"rubric cho ra L{from_rubric}, khác layer khai báo L{declared}")
    if sig["sensitive_subjects"] and declared != 1:
        flags.append(
            "chủ đề nhạy cảm (" + ", ".join(sig["sensitive_subjects"]) + ") phải được xét cho L1"
        )
    if declared not in plausible:
        advisories.append(
            "tín hiệu máy đo gợi ý " + "/".join(f"L{n}" for n in plausible) + f", khai báo là L{declared}"
        )
    if declared in (4, 5) and sig["in_degree"] >= PROMOTE_IN_DEGREE:
        advisories.append(
            f"có {sig['in_degree']} quyết định phụ thuộc vào đây: cân nhắc nâng xuống layer thấp hơn"
        )
    if declared == 2 and sig["in_degree"] == 0:
        advisories.append("chưa quyết định nào dựa vào nguyên tắc này: cân nhắc đưa lên layer cao hơn")
    if declared in (1, 2) and sig.get("commits_180d", 0) >= CHURN_COMMITS:
        advisories.append(
            f"đổi {sig['commits_180d']} lần trong 180 ngày: layer thấp nên ổn định, cân nhắc đưa lên cao hơn"
        )

    suggested = {"rubric_layer": from_rubric, "heuristic_layers": plausible}
    if llm is not None:
        answer = llm(d)
        if "error" in answer:
            advisories.append(f"LLM không chạy được: {answer['error']}")
        else:
            suggested["llm_layer"] = answer["layer"]
            suggested["llm_reason"] = answer["reason"]
            if answer["layer"] != declared:
                advisories.append(f"LLM gợi ý L{answer['layer']}, khai báo là L{declared}")

    if not flags:
        verdict = "ok"
    elif isinstance(confirmed_by, str) and confirmed_by.strip():
        verdict = "confirmed"
    else:
        verdict = "flag_for_human"

    result = {
        "id": d.id,
        "decision": d.title or d.path,
        "declared_layer": declared,
        "suggested": suggested,
        "signals": sig,
        "verdict": verdict,
    }
    if flags:
        result["needs_confirmation_because"] = flags
    if verdict == "confirmed":
        result["confirmed_by"] = confirmed_by
    if advisories:
        result["advisories"] = advisories
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Gợi ý và đối chiếu layer của quyết định.")
    dv.add_common_arguments(parser)
    parser.add_argument("--only", nargs="+", metavar="ID", help="chỉ xét các quyết định này")
    parser.add_argument("--all", action="store_true", help="in cả quyết định không có cờ")
    parser.add_argument("--llm", action="store_true", help="hỏi thêm Claude (tín hiệu tham khảo)")
    add_model_argument(parser)
    args = parser.parse_args(argv)
    report = dv.load_or_exit(args)
    if report is None:
        return 2

    decisions = [
        d
        for d in sorted(report.index.values(), key=lambda d: (d.layer or 9, d.id))
        if d.status in dv.LIVE_STATUSES and d.layer is not None
    ]
    if args.only:
        unknown = sorted(set(args.only) - set(report.index))
        if unknown:
            print(f"Không tìm thấy quyết định: {', '.join(unknown)}", file=sys.stderr)
            return 2
        decisions = [d for d in decisions if d.id in args.only]

    llm = None
    if args.llm:
        llm = make_llm(report, args.model)
        if llm is None:
            return 2

    results = [classify(report, d, llm) for d in decisions]
    shown = [r for r in results if args.all or r["verdict"] == "flag_for_human" or "advisories" in r]
    if shown:
        print(yaml.safe_dump(shown, sort_keys=False, allow_unicode=True, width=120), end="")

    flagged = [r for r in results if r["verdict"] == "flag_for_human"]
    if args.format == "github":
        for r in flagged:
            path = report.index[r["id"]].path
            reasons = "; ".join(r["needs_confirmation_because"])
            print(f"::error file={path},title=LAYER_CONFIRM::{reasons}")
    counts = {v: sum(1 for r in results if r["verdict"] == v) for v in ("ok", "confirmed", "flag_for_human")}
    summary = (
        f"{len(results)} quyết định: {counts['ok']} khớp, {counts['confirmed']} đã có người "
        f"xác nhận, {counts['flag_for_human']} cần người xác nhận."
    )
    if flagged:
        print(
            f"\nLỗi: {summary}\nNgười có quyền duyệt xem lại layer rồi thêm "
            "`layer_confirmed_by: <tên>` vào front matter, hoặc chuyển file sang layer đúng."
        )
        return 1
    print(f"{chr(10) if shown else ''}OK: {summary}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
