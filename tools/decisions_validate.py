#!/usr/bin/env python3
"""Kiểm tra kho quyết định: cấu trúc, waiver và xung đột giữa các rule.

Cấu trúc
  FRONTMATTER   file có front matter YAML hợp lệ
  SCHEMA        front matter đúng schemas/decision.schema.json
  LOCATION      file nằm trong một thư mục layer đã biết
  LAYER         layer khai báo khớp thư mục chứa file
  ID_PREFIX     tiền tố ID khớp layer (INV=L1 ... LOC=L5)
  FILENAME      tên file bắt đầu bằng ID
  ID_DUPLICATE  ID quyết định không trùng nhau
  RULE_ID       ID rule có dạng <ID quyết định>.R<n> và không trùng
  SCOPE_UNKNOWN scope là "*", một module hoặc một lĩnh vực trong decision-stack.yml
  DATE          ngày tháng là ngày có thật
Danh mục subject (subjects.yml, nếu có)
  SUBJECTS_SCHEMA  danh mục đúng schemas/subjects.schema.json
  SUBJECT_CATALOG  namespace đã khai, alias không trùng tên chuẩn hay alias khác
  SUBJECT_UNKNOWN  rule chỉ dùng subject có trong danh mục
  SUBJECT_ALIAS    rule dùng tên chuẩn, không dùng alias
  SUBJECT_VALUE    giá trị của rule nằm trong `values` của subject
Phụ thuộc
  DEP_UNKNOWN, DEP_SELF, DEP_LAYER, DEP_SUPERSEDED, DEP_CYCLE, SUPERSEDED_BY
Dẫn chiếu trong phần mô tả (bỏ qua khối code)
  BODY_REF_UNKNOWN, BODY_REF_SUPERSEDED, BODY_REF_LAYER
Invariant
  L1_NO_RULES   mỗi invariant có ít nhất một rule
  L1_LIMIT      số invariant không vượt limits.max_l1_decisions
Waiver
  WAIVER_SCHEMA, WAIVER_ID, WAIVER_TARGET, WAIVER_GRANTEE
  WAIVER_L1     không có waiver cho rule L1
  WAIVER_EXPIRED (cảnh báo, lỗi khi --strict-dates) waiver đã hết hạn
Xung đột
  SHADOWED      rule layer cao mâu thuẫn rule layer thấp, không có waiver còn hạn
  CONFLICT_UNRESOLVED  hai rule cùng layer mâu thuẫn, tie-breaker không giải được
  OVERRIDDEN    (cảnh báo) rule thua trong cùng layer do tie-breaker
Thời hạn
  REVIEW_OVERDUE (cảnh báo, lỗi khi --strict-dates) review_by đã qua
Sổ cái (kiểm khi decision-stack.yml có `ledger: true`)
  DATE_MISSING  quyết định accepted thiếu date, hoặc waiver thiếu approved_on
  LEDGER_MISSING, LEDGER_STALE, LEDGER_ORPHAN  sổ không khớp quyết định
  LEDGER        mục sổ sai định dạng, đứt số thứ tự hoặc lùi ngày (luôn kiểm)

Cách dùng:
  python tools/decisions_validate.py [--root .] [--format text|github] [--strict-dates]
Mã thoát: 0 nếu không có lỗi, 1 nếu có lỗi, 2 nếu không chạy được.
"""

from __future__ import annotations

import argparse
import datetime as dt
import difflib
import hashlib
import json
import os
import re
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
LAYER_NAMES = {1: "Invariants", 2: "Principles", 3: "Standards", 4: "Specs", 5: "Local"}
LAYER_PREFIX = {1: "INV", 2: "PRN", 3: "STD", 4: "SPEC", 5: "LOC"}
LIVE_STATUSES = ("draft", "accepted")
CONFIG_FILE = "decision-stack.yml"
SUBJECTS_FILE = "subjects.yml"
LEDGER_DIR = "ledger"
# Quyết định ở các trạng thái này phải có mục sổ cái; draft thì không.
LEDGER_STATUSES = ("accepted", "superseded", "deprecated")


# --------------------------------------------------------------------------
# Mô hình dữ liệu
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Problem:
    path: str
    code: str
    message: str
    severity: str = "error"  # error | warning


@dataclass
class Config:
    max_l1_decisions: int = 12
    sensitive_subjects: tuple[str, ...] = ("money", "auth", "pii", "legal")
    domains: tuple[str, ...] = ()
    modules: dict[str, tuple[str, ...]] = field(default_factory=dict)
    protected_layers: tuple[int, ...] = (1, 2)
    required_label: str = "low-layer-change"
    adr_dir: str = "adr"
    ledger: bool = False  # bắt buộc ghi sổ cái và ghi ngày
    @property
    def has_registry(self) -> bool:
        return bool(self.modules or self.domains)

    def module_pairs(self, module: str) -> frozenset:
        return frozenset({(module, "")} | {(module, d) for d in self.modules.get(module, ())})

    def expand_scope(self, scope: list[str]):
        """Đổi scope thành tập cặp (module, lĩnh vực). None nghĩa là toàn hệ thống."""
        if "*" in scope:
            return None
        pairs: set[tuple[str, str]] = set()
        for tag in scope:
            if tag in self.modules:
                pairs |= self.module_pairs(tag)
            elif tag in self.domains:
                users = {(m, tag) for m, ds in self.modules.items() if tag in ds}
                pairs |= users or {("", tag)}
            else:
                pairs.add(("?", tag))
        return frozenset(pairs)

    def modules_covered(self, scope: list[str]) -> list[str]:
        expanded = self.expand_scope(scope)
        return sorted(
            m for m in self.modules if expanded is None or expanded & self.module_pairs(m)
        )


def scopes_overlap(a, b) -> bool:
    return a is None or b is None or bool(a & b)


def scope_narrower(a, b) -> bool:
    """a hẹp hơn hẳn b."""
    if a is None:
        return False
    return b is None or a < b


@dataclass
class Rule:
    id: str
    subject: str
    modality: str
    value: object
    decision: "Decision"

    @property
    def layer(self) -> int | None:
        return self.decision.layer

    def describe(self) -> str:
        text = self.modality
        if self.value is not None:
            text += f" {self.value!r}"
        return text


@dataclass
class Decision:
    path: str  # đường dẫn tương đối so với root, dùng "/"
    dir_layer: int | None
    meta: dict
    body: str = ""
    schema_ok: bool = False
    content_hash: str = ""
    rules: list[Rule] = field(default_factory=list)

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
    def status(self) -> str | None:
        value = self.meta.get("status")
        return value if isinstance(value, str) else None

    @property
    def title(self) -> str:
        value = self.meta.get("title")
        return value if isinstance(value, str) else ""

    @property
    def scope(self) -> list[str]:
        value = self.meta.get("scope")
        return [s for s in value if isinstance(s, str)] if isinstance(value, list) else []

    @property
    def depends_on(self) -> list[str]:
        value = self.meta.get("depends_on")
        if not isinstance(value, list):
            return []
        return [d for d in value if isinstance(d, str)]


@dataclass
class Waiver:
    path: str
    meta: dict
    expires: dt.date | None = None
    valid: bool = False  # đúng schema, target và grantee hợp lệ

    @property
    def id(self) -> str | None:
        value = self.meta.get("id")
        return value if isinstance(value, str) else None

    @property
    def target_rule(self) -> str | None:
        return self.meta.get("target_rule")

    @property
    def granted_to(self) -> str | None:
        return self.meta.get("granted_to")

    def active(self, today: dt.date) -> bool:
        return self.valid and self.expires is not None and self.expires >= today


@dataclass
class Resolution:
    """Kết quả phân xử một cặp rule mâu thuẫn."""

    winner: Rule
    loser: Rule
    kind: str  # shadowed | waived | specific | newer | unresolved
    waiver: Waiver | None = None


@dataclass
class Report:
    root: Path
    config: Config
    today: dt.date
    decisions: list[Decision] = field(default_factory=list)
    waivers: list[Waiver] = field(default_factory=list)
    problems: list[Problem] = field(default_factory=list)
    resolutions: list[Resolution] = field(default_factory=list)
    # Sổ cái: {ID quyết định: các mục theo thứ tự ghi}.
    ledger: dict[str, list[dict]] = field(default_factory=dict)
    index: dict[str, Decision] = field(default_factory=dict)
    rules: dict[str, Rule] = field(default_factory=dict)
    # Danh mục subject: {tên chuẩn: mô tả, aliases, values}. None nếu repo chưa có subjects.yml.
    subjects: dict[str, dict] | None = None
    namespaces: dict[str, dict] = field(default_factory=dict)

    def add(self, path: str, code: str, message: str, severity: str = "error") -> None:
        self.problems.append(Problem(path, code, message, severity))

    @property
    def errors(self) -> list[Problem]:
        return [p for p in self.problems if p.severity == "error"]

    @property
    def warnings(self) -> list[Problem]:
        return [p for p in self.problems if p.severity == "warning"]

    def effective_rules(self) -> list[Rule]:
        """Rule của các quyết định đang có hiệu lực (status accepted)."""
        return [r for r in self.rules.values() if r.decision.status == "accepted"]

    def overridden_rule_ids(self) -> set[str]:
        """Rule đã thua một rule khác và không được waiver cứu."""
        return {
            res.loser.id
            for res in self.resolutions
            if res.kind in ("shadowed", "specific", "newer")
        }

    def active_waivers(self) -> list[Waiver]:
        return [w for w in self.waivers if w.active(self.today)]

# --------------------------------------------------------------------------
# Đọc file
# --------------------------------------------------------------------------


def _plain(value):
    """PyYAML đổi 2027-06-30 thành date; đưa về chuỗi để JSON Schema kiểm tra."""
    if isinstance(value, (dt.date, dt.datetime)):
        return value.isoformat()
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_plain(v) for v in value]
    return value


def parse_date(value) -> dt.date | None:
    if not isinstance(value, str):
        return None
    try:
        return dt.date.fromisoformat(value)
    except ValueError:
        return None


def parse_front_matter(text: str) -> tuple[dict, str]:
    """Trả về (front matter, phần thân). Ném ValueError nếu thiếu hoặc hỏng."""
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
    return _plain(data), "\n".join(lines[end + 1:]).strip()


def load_config(root: Path) -> Config:
    file = root / CONFIG_FILE
    if not file.is_file():
        return Config()
    data = yaml.safe_load(file.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        raise ValueError(f"{CONFIG_FILE} phải là một mapping YAML")
    default = Config()
    limits = data.get("limits") or {}
    process = data.get("process") or {}
    modules = data.get("modules") or {}
    return Config(
        max_l1_decisions=int(limits.get("max_l1_decisions", default.max_l1_decisions)),
        sensitive_subjects=tuple(data.get("sensitive_subjects", default.sensitive_subjects)),
        domains=tuple(data.get("domains") or ()),
        modules={str(m): tuple(ds or ()) for m, ds in modules.items()},
        protected_layers=tuple(process.get("protected_layers", default.protected_layers)),
        required_label=str(process.get("required_label", default.required_label)),
        adr_dir=str(process.get("adr_dir", default.adr_dir)).strip("/"),
        ledger=data.get("ledger") is True,
    )


def _schema_path(error) -> str:
    return ".".join(str(p) for p in error.absolute_path) or "(gốc)"


def _load_schema(root: Path, name: str) -> Draft202012Validator:
    schema = json.loads((root / "schemas" / name).read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def load_decisions(report: Report, validator: Draft202012Validator) -> None:
    decisions_dir = report.root / "decisions"
    for file in sorted(decisions_dir.rglob("*.md")):
        rel = file.relative_to(report.root).as_posix()
        top = file.relative_to(decisions_dir).parts[0]
        dir_layer = LAYER_DIRS.get(top)
        if dir_layer is None:
            report.add(
                rel,
                "LOCATION",
                "file phải nằm trong một thư mục layer: " + ", ".join(LAYER_DIRS),
            )
        try:
            text = file.read_text(encoding="utf-8")
            meta, body = parse_front_matter(text)
        except (ValueError, UnicodeDecodeError) as exc:
            report.add(rel, "FRONTMATTER", str(exc))
            continue

        decision = Decision(path=rel, dir_layer=dir_layer, meta=meta, body=body)
        decision.content_hash = content_hash(text)
        errors = sorted(validator.iter_errors(meta), key=lambda e: list(e.absolute_path))
        for error in errors:
            report.add(rel, "SCHEMA", f"{_schema_path(error)}: {error.message}")
        decision.schema_ok = not errors
        for key in ("review_by", "date"):
            if isinstance(meta.get(key), str) and parse_date(meta[key]) is None:
                report.add(rel, "DATE", f"{key}: '{meta[key]}' không phải ngày hợp lệ")

        raw_rules = meta.get("rules")
        for raw in raw_rules if isinstance(raw_rules, list) else []:
            if not isinstance(raw, dict):
                continue
            if all(isinstance(raw.get(k), str) for k in ("id", "subject", "modality")):
                decision.rules.append(
                    Rule(
                        id=raw["id"],
                        subject=raw["subject"],
                        modality=raw["modality"],
                        value=raw.get("value"),
                        decision=decision,
                    )
                )
        report.decisions.append(decision)


# --------------------------------------------------------------------------
# Sổ cái: mỗi mục là một file ledger/<ID>/NNNN.yml, chỉ ghi thêm
# --------------------------------------------------------------------------


def content_hash(text: str) -> str:
    """Mã băm không đổi theo kiểu xuống dòng hay khoảng trắng cuối dòng."""
    normalized = "\n".join(line.rstrip() for line in text.splitlines()).rstrip("\n")
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def snapshot(d: Decision) -> dict:
    """Những gì sổ cái chụp lại của một quyết định tại thời điểm ghi."""
    rules = []
    for r in d.rules:
        rule = {"id": r.id, "subject": r.subject, "modality": r.modality}
        if r.value is not None:
            rule["value"] = r.value
        rules.append(rule)
    confirmed = d.meta.get("layer_confirmed_by")
    return {
        "status": d.status,
        "layer_confirmed_by": confirmed if isinstance(confirmed, str) else None,
        "rules": rules,
        "content_hash": d.content_hash,
    }


def load_ledger(report: Report) -> None:
    ledger_dir = report.root / LEDGER_DIR
    if not ledger_dir.is_dir():
        return
    validator = _load_schema(report.root, "ledger.schema.json")
    for file in sorted(ledger_dir.rglob("*")):
        if not file.is_file() or file.name.startswith("."):
            continue
        rel = file.relative_to(report.root).as_posix()
        parts = file.relative_to(ledger_dir).parts
        if len(parts) != 2 or not re.fullmatch(r"\d{4}\.yml", parts[1]):
            report.add(rel, "LEDGER", f"mục sổ cái phải có dạng {LEDGER_DIR}/<ID>/NNNN.yml")
            continue
        try:
            entry = _plain(yaml.safe_load(file.read_text(encoding="utf-8")))
        except (yaml.YAMLError, UnicodeDecodeError, ValueError) as exc:
            report.add(rel, "LEDGER", f"không đọc được: {exc}")
            continue
        errors = sorted(validator.iter_errors(entry), key=lambda e: list(e.absolute_path))
        for error in errors:
            report.add(rel, "LEDGER", f"{_schema_path(error)}: {error.message}")
        if errors:
            continue
        if entry["decision"] != parts[0]:
            report.add(rel, "LEDGER", f"mục ghi cho '{entry['decision']}' nhưng nằm trong thư mục '{parts[0]}'")
            continue
        if parse_date(entry["date"]) is None:
            report.add(rel, "LEDGER", f"date: '{entry['date']}' không phải ngày hợp lệ")
            continue
        entry["seq"] = int(parts[1][:4])
        entry["path"] = rel
        report.ledger.setdefault(parts[0], []).append(entry)

    for decision_id, entries in report.ledger.items():
        entries.sort(key=lambda e: e["seq"])
        for number, entry in enumerate(entries, start=1):
            if entry["seq"] != number:
                report.add(entry["path"], "LEDGER", f"số thứ tự phải liên tục: thiếu mục {number:04d}")
                break
        for previous, entry in zip(entries, entries[1:]):
            if entry["date"] < previous["date"]:
                report.add(entry["path"], "LEDGER", f"ngày {entry['date']} sớm hơn mục trước ({previous['date']})")


def check_ledger(report: Report) -> None:
    """Mỗi quyết định phải khớp với mục sổ cái mới nhất của nó."""
    if not report.config.ledger:
        return
    record = "python tools/decisions_ledger.py record"
    for d in report.index.values():
        if d.status == "accepted" and not d.meta.get("date"):
            report.add(d.path, "DATE_MISSING", "quyết định accepted phải có 'date'")
        entries = report.ledger.get(d.id)
        if not entries:
            if d.status in LEDGER_STATUSES:
                report.add(d.path, "LEDGER_MISSING", f"chưa có mục sổ cái: {record} {d.id} --reason \"...\"")
            continue
        latest = entries[-1]
        if any(latest.get(key) != value for key, value in snapshot(d).items()):
            report.add(
                d.path,
                "LEDGER_STALE",
                f"đã đổi so với {latest['path']}: {record} {d.id} --reason \"...\"",
            )
    for decision_id, entries in report.ledger.items():
        if decision_id not in report.index and entries[-1]["event"] != "removed":
            report.add(
                entries[-1]["path"],
                "LEDGER_ORPHAN",
                f"'{decision_id}' không còn file: {record} {decision_id} --reason \"...\"",
            )


# --------------------------------------------------------------------------
# Kiểm tra cấu trúc và phụ thuộc
# --------------------------------------------------------------------------


def check_local(report: Report) -> None:
    """Kiểm tra trong phạm vi từng file."""
    cfg = report.config
    for d in report.decisions:
        declared = d.meta.get("layer")
        if d.dir_layer is not None and isinstance(declared, int) and declared != d.dir_layer:
            report.add(
                d.path,
                "LAYER",
                f"front matter khai layer {declared} nhưng file nằm trong thư mục L{d.dir_layer}",
            )
        if cfg.has_registry:
            for tag in d.scope:
                if tag != "*" and tag not in cfg.modules and tag not in cfg.domains:
                    report.add(
                        d.path,
                        "SCOPE_UNKNOWN",
                        f"scope '{tag}' chưa được khai trong {CONFIG_FILE} (modules hoặc domains)",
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

        seen: set[str] = set()
        for rule in d.rules:
            if not rule.id.startswith(f"{d.id}.R"):
                report.add(d.path, "RULE_ID", f"rule '{rule.id}' phải có dạng '{d.id}.R<số>'")
            if rule.id in seen:
                report.add(d.path, "RULE_ID", f"rule '{rule.id}' bị trùng trong file")
            seen.add(rule.id)


def build_index(report: Report) -> None:
    for d in report.decisions:
        if d.id is None:
            continue
        if d.id in report.index:
            report.add(
                d.path, "ID_DUPLICATE", f"ID '{d.id}' đã được dùng ở {report.index[d.id].path}"
            )
            continue
        report.index[d.id] = d
        for rule in d.rules:
            report.rules.setdefault(rule.id, rule)


def check_dependencies(report: Report) -> None:
    index = report.index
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
            if dep.status == "superseded":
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


def check_cycles(report: Report) -> None:
    """Vòng chỉ có thể xuất hiện trong cùng layer, nhưng vẫn làm đồ thị vô nghĩa."""
    index = report.index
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


# ID quyết định, có thể kèm số rule, khi được nhắc trong phần mô tả.
BODY_REF = re.compile(r"\b((?:INV|PRN|STD|SPEC|LOC)(?:-[A-Z][A-Z0-9]*)?-\d{3})(\.R\d+)?\b")
# Khối code là ví dụ, không phải dẫn chiếu.
CODE_FENCE = re.compile(r"^(```|~~~).*?^\1", re.MULTILINE | re.DOTALL)


# Dòng trích dẫn "> ..." dùng để ghi nguồn gốc, không phải chỗ dựa vào.
QUOTE_LINE = re.compile(r"^[ \t]*>.*$", re.MULTILINE)


def check_body_references(report: Report) -> None:
    """ID nhắc trong văn xuôi phải tồn tại, còn hiệu lực và không ở layer cao hơn."""
    for d in report.decisions:
        if d.status not in ("draft", "accepted"):
            continue
        text = CODE_FENCE.sub("", d.body)
        refs = {m.groups(default="") for m in BODY_REF.finditer(text)}
        relied_on = {m.groups(default="") for m in BODY_REF.finditer(QUOTE_LINE.sub("", text))}
        for decision_id, rule_suffix in sorted(refs):
            if decision_id == d.id and not rule_suffix:
                continue
            ref = decision_id + rule_suffix
            target = report.index.get(decision_id)
            if target is None or (rule_suffix and ref not in report.rules):
                report.add(d.path, "BODY_REF_UNKNOWN", f"phần mô tả nhắc '{ref}' không tồn tại")
                continue
            if target.status == "superseded" and target.meta.get("superseded_by") != d.id:
                report.add(
                    d.path,
                    "BODY_REF_SUPERSEDED",
                    f"phần mô tả nhắc '{ref}' đã superseded",
                )
            if (
                (decision_id, rule_suffix) in relied_on
                and d.layer is not None
                and target.layer is not None
                and target.layer > d.layer
            ):
                report.add(
                    d.path,
                    "BODY_REF_LAYER",
                    f"L{d.layer} không được dựa vào '{ref}' ở L{target.layer}: "
                    "chỉ được nhắc tới layer thấp hơn hoặc bằng",
                )


# --------------------------------------------------------------------------
# Danh mục subject
# --------------------------------------------------------------------------


def load_subjects(report: Report) -> None:
    file = report.root / SUBJECTS_FILE
    if not file.is_file():
        return
    try:
        data = yaml.safe_load(file.read_text(encoding="utf-8"))
    except (yaml.YAMLError, UnicodeDecodeError) as exc:
        report.add(SUBJECTS_FILE, "SUBJECTS_SCHEMA", f"YAML không hợp lệ: {exc}")
        report.subjects = {}
        return
    errors = sorted(
        _load_schema(report.root, "subjects.schema.json").iter_errors(data),
        key=lambda e: list(e.absolute_path),
    )
    for error in errors:
        report.add(SUBJECTS_FILE, "SUBJECTS_SCHEMA", f"{_schema_path(error)}: {error.message}")
    if errors:
        report.subjects = {}
        return

    report.namespaces = data["namespaces"]
    report.subjects = data["subjects"]
    report.config.sensitive_subjects = tuple(
        name for name, ns in report.namespaces.items() if ns.get("sensitive") is True
    )
    alias_owner: dict[str, str] = {}
    for subject, entry in report.subjects.items():
        namespace = subject.split(".")[0]
        if namespace not in report.namespaces:
            report.add(
                SUBJECTS_FILE,
                "SUBJECT_CATALOG",
                f"subject '{subject}': namespace '{namespace}' chưa được khai trong namespaces",
            )
        for alias in entry.get("aliases", []):
            if alias in report.subjects:
                report.add(
                    SUBJECTS_FILE,
                    "SUBJECT_CATALOG",
                    f"alias '{alias}' của '{subject}' trùng với một subject chuẩn",
                )
            elif alias in alias_owner:
                report.add(
                    SUBJECTS_FILE,
                    "SUBJECT_CATALOG",
                    f"alias '{alias}' được khai cho cả '{alias_owner[alias]}' và '{subject}'",
                )
            alias_owner.setdefault(alias, subject)


def check_subjects(report: Report) -> None:
    """Mọi rule dùng đúng tên chuẩn trong danh mục."""
    if report.subjects is None:
        return
    catalog = report.subjects
    aliases = {a: s for s, e in catalog.items() for a in e.get("aliases", [])}
    for d in report.decisions:
        for rule in d.rules:
            entry = catalog.get(rule.subject)
            if entry is None:
                if rule.subject in aliases:
                    report.add(
                        d.path,
                        "SUBJECT_ALIAS",
                        f"rule '{rule.id}': '{rule.subject}' là alias, hãy dùng tên chuẩn "
                        f"'{aliases[rule.subject]}'",
                    )
                    continue
                near = difflib.get_close_matches(rule.subject, list(catalog) + list(aliases), n=3, cutoff=0.6)
                near = list(dict.fromkeys(aliases.get(n, n) for n in near))
                hint = (
                    "Có phải ý bạn là: " + ", ".join(f"'{n}'" for n in near) + "? Nếu không, "
                    if near
                    else "Nếu đây là subject mới, "
                )
                report.add(
                    d.path,
                    "SUBJECT_UNKNOWN",
                    f"rule '{rule.id}': subject '{rule.subject}' chưa có trong {SUBJECTS_FILE}. "
                    f"{hint}thêm nó vào danh mục trong cùng PR",
                )
                continue
            allowed = entry.get("values")
            if allowed and rule.value is not None and _norm(rule.value) not in {_norm(v) for v in allowed}:
                report.add(
                    d.path,
                    "SUBJECT_VALUE",
                    f"rule '{rule.id}': giá trị {rule.value!r} không nằm trong các giá trị cho phép "
                    f"của '{rule.subject}': " + ", ".join(repr(v) for v in allowed),
                )


# --------------------------------------------------------------------------
# Invariant
# --------------------------------------------------------------------------


def check_invariants(report: Report) -> None:
    live_l1 = [d for d in report.decisions if d.layer == 1 and d.status in LIVE_STATUSES]
    for d in live_l1:
        if not d.rules:
            report.add(d.path, "L1_NO_RULES", "invariant phải có ít nhất một rule có cấu trúc")

    limit = report.config.max_l1_decisions
    if len(live_l1) > limit:
        report.add(
            "decisions/L1-invariants",
            "L1_LIMIT",
            f"có {len(live_l1)} invariant, vượt giới hạn {limit} "
            f"(limits.max_l1_decisions trong {CONFIG_FILE}). Giữ L1 thật ít và thật rõ.",
        )


# --------------------------------------------------------------------------
# Waiver (bước 3)
# --------------------------------------------------------------------------


def load_waivers(report: Report, strict_dates: bool) -> None:
    waivers_dir = report.root / "waivers"
    if not waivers_dir.is_dir():
        return
    files = sorted(list(waivers_dir.glob("*.yml")) + list(waivers_dir.glob("*.yaml")))
    if not files:
        return
    validator = _load_schema(report.root, "waiver.schema.json")
    seen: dict[str, str] = {}
    for file in files:
        rel = file.relative_to(report.root).as_posix()
        try:
            data = yaml.safe_load(file.read_text(encoding="utf-8"))
        except (yaml.YAMLError, UnicodeDecodeError) as exc:
            report.add(rel, "WAIVER_SCHEMA", f"YAML không hợp lệ: {exc}")
            continue
        if not isinstance(data, dict):
            report.add(rel, "WAIVER_SCHEMA", "waiver phải là một mapping YAML")
            continue
        waiver = Waiver(path=rel, meta=_plain(data))
        report.waivers.append(waiver)
        before = len(report.errors)
        for error in sorted(validator.iter_errors(waiver.meta), key=lambda e: list(e.absolute_path)):
            report.add(rel, "WAIVER_SCHEMA", f"{_schema_path(error)}: {error.message}")
        if len(report.errors) > before:
            continue

        if report.config.ledger and not waiver.meta.get("approved_on"):
            report.add(rel, "DATE_MISSING", "waiver phải ghi 'approved_on' (ngày duyệt)")
        if waiver.meta.get("approved_on") and parse_date(waiver.meta["approved_on"]) is None:
            report.add(rel, "DATE", f"approved_on: '{waiver.meta['approved_on']}' không phải ngày hợp lệ")
        if waiver.id != file.stem:
            report.add(rel, "WAIVER_ID", f"tên file phải là '{waiver.id}.yml'")
        if waiver.id in seen:
            report.add(rel, "WAIVER_ID", f"ID '{waiver.id}' đã được dùng ở {seen[waiver.id]}")
        seen.setdefault(waiver.id, rel)

        waiver.expires = parse_date(waiver.meta["expires"])
        if waiver.expires is None:
            report.add(rel, "DATE", f"expires: '{waiver.meta['expires']}' không phải ngày hợp lệ")

        target = report.rules.get(waiver.target_rule)
        if target is None:
            report.add(rel, "WAIVER_TARGET", f"target_rule '{waiver.target_rule}' không tồn tại")
        elif target.layer == 1:
            report.add(
                rel,
                "WAIVER_L1",
                f"'{waiver.target_rule}' là invariant L1: không có waiver cho L1",
            )
        grantee = waiver.granted_to
        known = grantee in report.rules or grantee in report.index or grantee in report.config.modules
        if not known:
            report.add(
                rel,
                "WAIVER_GRANTEE",
                f"granted_to '{grantee}' không phải ID rule, ID quyết định hay module đã khai",
            )
        waiver.valid = len(report.errors) == before
        if waiver.valid and waiver.expires < report.today:
            report.add(
                rel,
                "WAIVER_EXPIRED",
                f"waiver hết hạn từ {waiver.expires.isoformat()}: gia hạn có người duyệt, "
                "hoặc sửa phần lệch chuẩn rồi xóa waiver",
                "error" if strict_dates else "warning",
            )


def find_waiver(report: Report, winner: Rule, loser: Rule) -> Waiver | None:
    grantees = {loser.id, loser.decision.id}
    for waiver in report.active_waivers():
        if waiver.target_rule == winner.id and waiver.granted_to in grantees:
            return waiver
    return None


# --------------------------------------------------------------------------
# Xung đột (bước 5)
# --------------------------------------------------------------------------


def _norm(value) -> str | None:
    return None if value is None else str(value).strip().casefold()


def rules_conflict(a: Rule, b: Rule) -> bool:
    """Hai rule cùng subject có mâu thuẫn chắc chắn không.

    MUST, SHOULD, VALUE là yêu cầu; MUST_NOT là cấm. Chỉ báo khi chắc chắn:
    hai yêu cầu có giá trị khác nhau, hoặc một bên cấm đúng thứ bên kia yêu cầu.
    """
    a_neg, b_neg = a.modality == "MUST_NOT", b.modality == "MUST_NOT"
    va, vb = _norm(a.value), _norm(b.value)
    if a_neg and b_neg:
        return False
    if not a_neg and not b_neg:
        return va is not None and vb is not None and va != vb
    forbidden, required = (va, vb) if a_neg else (vb, va)
    return forbidden is None or forbidden == required


def check_conflicts(report: Report) -> None:
    cfg = report.config
    by_subject: dict[str, list[Rule]] = {}
    for rule in report.effective_rules():
        if rule.layer is not None:
            by_subject.setdefault(rule.subject, []).append(rule)

    for subject in sorted(by_subject):
        rules = sorted(by_subject[subject], key=lambda r: (r.layer, r.id))
        for i, a in enumerate(rules):
            for b in rules[i + 1:]:
                scope_a = cfg.expand_scope(a.decision.scope)
                scope_b = cfg.expand_scope(b.decision.scope)
                if not scopes_overlap(scope_a, scope_b) or not rules_conflict(a, b):
                    continue
                if a.layer != b.layer:
                    winner, loser = (a, b) if a.layer < b.layer else (b, a)
                    waiver = find_waiver(report, winner, loser)
                    if waiver is not None:
                        report.resolutions.append(Resolution(winner, loser, "waived", waiver))
                        continue
                    report.resolutions.append(Resolution(winner, loser, "shadowed"))
                    hint = (
                        "không có waiver cho L1, phải sửa rule này"
                        if winner.layer == 1
                        else "sửa rule này hoặc xin waiver có thời hạn"
                    )
                    report.add(
                        loser.decision.path,
                        "SHADOWED",
                        f"rule '{loser.id}' ({loser.describe()}) mâu thuẫn với '{winner.id}' "
                        f"({winner.describe()}) ở L{winner.layer} về '{subject}'. "
                        f"Layer thấp thắng: {hint}",
                    )
                    continue

                winner = loser = None
                kind = "unresolved"
                if scope_narrower(scope_a, scope_b):
                    winner, loser, kind = a, b, "specific"
                elif scope_narrower(scope_b, scope_a):
                    winner, loser, kind = b, a, "specific"
                else:
                    date_a = parse_date(a.decision.meta.get("date"))
                    date_b = parse_date(b.decision.meta.get("date"))
                    if date_a and date_b and date_a != date_b:
                        winner, loser = (a, b) if date_a > date_b else (b, a)
                        kind = "newer"
                if winner is None:
                    report.resolutions.append(Resolution(a, b, "unresolved"))
                    report.add(
                        b.decision.path,
                        "CONFLICT_UNRESOLVED",
                        f"rule '{b.id}' ({b.describe()}) mâu thuẫn với '{a.id}' ({a.describe()}) "
                        f"cùng L{a.layer} về '{subject}'. Tie-breaker không giải được "
                        "(scope không hẹp hơn, thiếu hoặc trùng 'date'): cần người quyết định",
                    )
                    continue
                report.resolutions.append(Resolution(winner, loser, kind))
                reason = "scope hẹp hơn" if kind == "specific" else "quyết định mới hơn"
                report.add(
                    loser.decision.path,
                    "OVERRIDDEN",
                    f"rule '{loser.id}' bị '{winner.id}' ghi đè về '{subject}' ({reason})",
                    "warning",
                )


def check_review_dates(report: Report, strict_dates: bool) -> None:
    for d in report.decisions:
        due = parse_date(d.meta.get("review_by"))
        if due is not None and d.status in LIVE_STATUSES and due < report.today:
            report.add(
                d.path,
                "REVIEW_OVERDUE",
                f"quá hạn xem xét lại từ {due.isoformat()}: xem lại rồi cập nhật review_by",
                "error" if strict_dates else "warning",
            )


# --------------------------------------------------------------------------
# Điểm vào
# --------------------------------------------------------------------------


def validate(root: Path, today: dt.date | None = None, strict_dates: bool = False) -> Report:
    root = Path(root)
    report = Report(root=root, config=load_config(root), today=today or dt.date.today())
    load_decisions(report, _load_schema(root, "decision.schema.json"))
    check_local(report)
    build_index(report)
    load_subjects(report)
    check_subjects(report)
    check_dependencies(report)
    check_cycles(report)
    check_body_references(report)
    check_invariants(report)
    load_waivers(report, strict_dates)
    check_conflicts(report)
    check_review_dates(report, strict_dates)
    load_ledger(report)
    check_ledger(report)
    report.problems.sort(key=lambda p: (p.severity, p.path, p.code, p.message))
    return report


def _github_escape(text: str) -> str:
    return text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def _annotation_prefix() -> str:
    """GitHub cần đường dẫn từ gốc repo, còn kho có thể nằm trong thư mục con."""
    workspace = os.environ.get("GITHUB_WORKSPACE")
    cwd = Path.cwd().resolve()
    if not workspace or not cwd.is_relative_to(Path(workspace).resolve()):
        return ""
    relative = cwd.relative_to(Path(workspace).resolve()).as_posix()
    return "" if relative == "." else f"{relative}/"


def print_problems(problems: list[Problem], fmt: str) -> None:
    prefix = _annotation_prefix()
    for p in problems:
        if fmt == "github":
            print(f"::{p.severity} file={prefix}{p.path},title={p.code}::{_github_escape(p.message)}")
        else:
            note = "cảnh báo: " if p.severity == "warning" else ""
            print(f"{p.path}: [{p.code}] {note}{p.message}")


def add_common_arguments(parser: argparse.ArgumentParser) -> None:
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
    parser.add_argument(
        "--today",
        type=dt.date.fromisoformat,
        default=None,
        help="ngày dùng để xét hạn waiver và review_by (mặc định: hôm nay)",
    )


def load_or_exit(args) -> Report | None:
    """Chạy validate cho các công cụ khác; in lỗi và trả None nếu không chạy được."""
    root = args.root.resolve()
    if not (root / "decisions").is_dir():
        print(f"Không tìm thấy thư mục decisions/ trong {root}", file=sys.stderr)
        return None
    try:
        return validate(root, today=args.today, strict_dates=getattr(args, "strict_dates", False))
    except (OSError, ValueError, yaml.YAMLError) as exc:
        print(f"Không đọc được schema hoặc cấu hình: {exc}", file=sys.stderr)
        return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Kiểm tra kho quyết định.")
    add_common_arguments(parser)
    parser.add_argument(
        "--strict-dates",
        action="store_true",
        help="coi waiver hết hạn và review_by quá hạn là lỗi (dùng cho job hằng đêm)",
    )
    args = parser.parse_args(argv)
    report = load_or_exit(args)
    if report is None:
        return 2

    print_problems(report.problems, args.format)
    count = len(report.decisions)
    errors, warnings = report.errors, report.warnings
    if errors:
        files = len({p.path for p in errors})
        print(
            f"\nLỗi: {len(errors)} vấn đề trong {files} file, {len(warnings)} cảnh báo "
            f"({count} quyết định đã đọc)."
        )
        return 1
    per_layer = {n: 0 for n in LAYER_PREFIX}
    for d in report.decisions:
        if d.layer in per_layer:
            per_layer[d.layer] += 1
    summary = ", ".join(f"L{n}: {c}" for n, c in per_layer.items())
    active = len(report.active_waivers())
    print(
        f"{chr(10) if warnings else ''}OK: {count} quyết định hợp lệ ({summary}), "
        f"{active} waiver còn hạn, {len(warnings)} cảnh báo."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
