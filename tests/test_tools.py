import contextlib
import datetime as dt
import io
import json
import sys
import unicodedata
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(REPO / "tests"))

import decisions_classify as dc  # noqa: E402
import decisions_eval as de  # noqa: E402
import decisions_generate as dg  # noqa: E402
import decisions_ledger as dl  # noqa: E402
import decisions_process as dp  # noqa: E402
import decisions_query as dq  # noqa: E402
import decisions_validate as dv  # noqa: E402
from test_decisions_validate import TODAY, R, RepoCase  # noqa: E402


def quiet(function, *args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = function(*args)
    return code, out.getvalue()


class GenerateTest(RepoCase):
    def args(self, *extra):
        return ["--root", str(self.root), "--today", TODAY.isoformat(), *extra]

    def test_repo_generated_files_are_current(self):
        report = dv.validate(REPO, today=TODAY)
        self.assertEqual(dg.stale_files(REPO, dg.render(report)), [])

    def test_effective_rules_apply_precedence_and_waivers(self):
        self.config()
        self.conflict_pair()
        self.decision("SPEC-BIL-001", scope=["billing"], rules=[R("SPEC-BIL-001.R1", "billing.invoice.number")])
        self.waiver()
        files = dg.render(self.report())
        orders = files["generated/effective-rules/orders.md"]
        self.assertIn("Có hiệu lực nhờ waiver WVR-2026-001", orders)
        self.assertIn("Miễn cho `LOC-ORD-001.R1`", orders)
        self.assertNotIn("SPEC-BIL-001", orders)
        self.assertIn("SPEC-BIL-001.R1", files["generated/effective-rules/billing.md"])

    def test_overridden_rule_is_listed_as_not_in_force(self):
        self.config()
        self.decision("INV-001")
        self.decision("STD-API-001", scope=["*"], rules=[R("STD-API-001.R1", "api.page.size", "VALUE", 50)])
        self.decision("STD-API-002", scope=["mobile"], rules=[R("STD-API-002.R1", "api.page.size", "VALUE", 20)])
        files = dg.render(self.report())
        orders = files["generated/effective-rules/orders.md"]
        self.assertIn("## Không có hiệu lực (1)", orders)
        self.assertIn("Bị `STD-API-002.R1` ghi đè (scope hẹp hơn thắng)", orders)
        # billing không có lĩnh vực mobile nên rule chung vẫn hiệu lực ở đó.
        self.assertNotIn("Không có hiệu lực", files["generated/effective-rules/billing.md"])

    def test_graph(self):
        self.base()
        files = dg.render(self.report())
        self.assertIn("PRN_001 --> INV_001", files["generated/precedence-graph.md"])

    def test_subjects_page_lists_usage(self):
        (self.root / dv.SUBJECTS_FILE).write_text(
            "namespaces:\n  money: {description: Tiền và số dư, sensitive: true}\n"
            "subjects:\n  money.balance: {description: Số dư của tài khoản}\n"
            "  money.refund.window: {description: Thời hạn hoàn tiền, aliases: [money.refund.days]}\n",
            encoding="utf-8",
        )
        self.decision("INV-001")
        page = dg.render(self.report())["generated/subjects.md"]
        self.assertIn("## `money` (nhạy cảm)", page)
        self.assertIn("`INV-001.R1` (L1)", page)
        self.assertIn("chưa dùng", page)
        self.assertIn("`money.refund.days`", page)

    def test_no_subjects_page_without_catalog(self):
        self.base()
        self.assertNotIn("generated/subjects.md", dg.render(self.report()))

    def test_check_mode_detects_stale_and_extra_files(self):
        self.config()
        self.base()
        self.assertEqual(quiet(dg.main, self.args("--check"))[0], 1)
        self.assertEqual(quiet(dg.main, self.args())[0], 0)
        self.assertEqual(quiet(dg.main, self.args("--check"))[0], 0)
        (self.root / "generated/effective-rules/removed-module.md").write_text("cũ", encoding="utf-8")
        code, output = quiet(dg.main, self.args("--check"))
        self.assertEqual(code, 1)
        self.assertIn("removed-module.md (thừa)", output)
        self.assertEqual(quiet(dg.main, self.args())[0], 0)
        self.assertFalse((self.root / "generated/effective-rules/removed-module.md").exists())

    def test_refuses_to_generate_from_broken_repo(self):
        self.decision("PRN-001")
        self.assertEqual(quiet(dg.main, self.args())[0], 1)
        self.assertFalse((self.root / "generated").exists())


class ProcessTest(unittest.TestCase):
    L1 = "decisions/L1-invariants/INV-001-no-negative-balance.md"
    L2 = "decisions/L2-principles/PRN-001-least-privilege.md"
    ADR = "adr/ADR-0007-balance.md"
    LABEL = {"low-layer-change"}
    OK = "- Trạng thái: chấp nhận\n"

    def codes(self, changes, labels=frozenset(), adr_texts=None):
        problems = dp.check_process(changes, set(labels), adr_texts or {}, dv.Config())
        return sorted(p.code for p in problems)

    def test_high_layer_changes_need_nothing(self):
        changes = [("M", "decisions/L3-standards/api/STD-API-012-error-format.md"), ("A", "waivers/WVR-2026-001.yml")]
        self.assertEqual(self.codes(changes), [])

    def test_low_layer_change_needs_adr_and_label(self):
        self.assertEqual(self.codes([("M", self.L1)]), ["PROCESS_ADR", "PROCESS_LABEL"])

    def test_adr_must_mention_each_changed_decision(self):
        changes = [("M", self.L1), ("D", self.L2), ("A", self.ADR)]
        texts = {self.ADR: self.OK + "Sửa INV-001 vì ..."}
        self.assertEqual(self.codes(changes, self.LABEL, texts), ["PROCESS_ADR_REF"])
        texts = {self.ADR: self.OK + "Sửa INV-001 và bỏ PRN-001."}
        self.assertEqual(self.codes(changes, self.LABEL, texts), [])

    def test_similar_id_does_not_count_as_mention(self):
        changes = [("M", self.L1), ("A", self.ADR)]
        self.assertEqual(self.codes(changes, self.LABEL, {self.ADR: self.OK + "Sửa INV-0010."}), ["PROCESS_ADR_REF"])

    def test_template_or_deleted_adr_does_not_count(self):
        changes = [("M", self.L1), ("M", "adr/TEMPLATE.md"), ("D", self.ADR)]
        self.assertEqual(self.codes(changes, self.LABEL), ["PROCESS_ADR"])

    def test_moving_a_decision_out_of_l1_is_a_low_layer_change(self):
        changes = dp.parse_name_status(
            f"R087\t{self.L1}\tdecisions/L4-specs/orders/SPEC-ORD-009-balance.md\nM\tREADME.md\n"
        )
        self.assertEqual(changes[0], ("D", self.L1))
        self.assertEqual(self.codes(changes), ["PROCESS_ADR", "PROCESS_LABEL"])

    def test_changed_adr_must_be_decided(self):
        changes = [("A", self.ADR)]
        for text in ["- Trạng thái: đề xuất\n", "- Trạng thái: đề xuất | chấp nhận | từ chối\n", "Không có dòng trạng thái"]:
            self.assertEqual(self.codes(changes, adr_texts={self.ADR: text}), ["PROCESS_ADR_STATUS"], text)
        for text in [self.OK, "- Trạng thái: Từ chối\r\n", unicodedata.normalize("NFD", self.OK)]:
            self.assertEqual(self.codes(changes, adr_texts={self.ADR: text}), [], text)

    def test_rejected_adr_does_not_cover_a_change(self):
        changes = [("M", self.L1), ("A", self.ADR)]
        texts = {self.ADR: "- Trạng thái: từ chối\nSửa INV-001."}
        self.assertEqual(self.codes(changes, self.LABEL, texts), ["PROCESS_ADR"])

    def test_protected_layers_are_configurable(self):
        config = dv.Config(protected_layers=(1,), required_label="arch-approved")
        problems = dp.check_process([("M", self.L2)], set(), {}, config)
        self.assertEqual(problems, [])
        problems = dp.check_process([("M", self.L1), ("A", self.ADR)], {"arch-approved"}, {self.ADR: self.OK + "INV-001"}, config)
        self.assertEqual(problems, [])


class ClassifyTest(RepoCase):
    RUBRIC = dict.fromkeys(
        ["harmful_if_violated", "machine_checkable", "cross_module_guidance", "shared_convention", "single_module_behavior"],
        False,
    )

    def rubric(self, **true):
        return {**self.RUBRIC, **dict.fromkeys(true, True)}

    def classify(self, decision_id, llm=None):
        report = self.report()
        self.assertEqual(report.errors, [])
        return dc.classify(report, report.index[decision_id], llm, with_git=False)

    def test_rubric_layer(self):
        self.assertIsNone(dc.rubric_layer(None))
        self.assertEqual(dc.rubric_layer(self.rubric(harmful_if_violated=1, machine_checkable=1)), 1)
        # Gây hại nhưng không kiểm chứng được bằng máy thì không vào L1.
        self.assertEqual(dc.rubric_layer(self.rubric(harmful_if_violated=1, shared_convention=1)), 3)
        self.assertEqual(dc.rubric_layer(self.rubric(cross_module_guidance=1, shared_convention=1)), 2)
        self.assertEqual(dc.rubric_layer(self.rubric(single_module_behavior=1)), 4)
        self.assertEqual(dc.rubric_layer(self.rubric()), 5)

    def test_matching_standard_is_ok(self):
        self.config()
        self.decision("INV-001")
        self.decision("STD-API-001", scope=["api"], rubric=self.rubric(shared_convention=1),
                      rules=[R("STD-API-001.R1", "api.error.format", value="rfc7807")])
        result = self.classify("STD-API-001")
        self.assertEqual(result["verdict"], "ok")
        self.assertEqual(result["suggested"], {"rubric_layer": 3, "heuristic_layers": [3]})
        self.assertNotIn("advisories", result)

    def test_low_layers_always_need_confirmation(self):
        self.decision("INV-001", rubric=self.rubric(harmful_if_violated=1, machine_checkable=1))
        self.assertEqual(self.classify("INV-001")["verdict"], "flag_for_human")
        self.decision("INV-001", rubric=self.rubric(harmful_if_violated=1, machine_checkable=1), layer_confirmed_by="An")
        result = self.classify("INV-001")
        self.assertEqual((result["verdict"], result["confirmed_by"]), ("confirmed", "An"))

    def test_sensitive_rule_declared_too_high_is_flagged(self):
        """Ví dụ trong tài liệu: 'không cho phép sửa số dư trực tiếp' khai ở L4."""
        self.config()
        self.decision("INV-001")
        self.decision("SPEC-ORD-001", scope=["orders"], body="Không cho phép sửa số dư trực tiếp.",
                      rubric=self.rubric(harmful_if_violated=1, machine_checkable=1),
                      rules=[R("SPEC-ORD-001.R1", "money.balance.direct_edit", "MUST_NOT")])
        result = self.classify("SPEC-ORD-001")
        self.assertEqual(result["verdict"], "flag_for_human")
        self.assertEqual(result["suggested"]["rubric_layer"], 1)
        self.assertEqual(result["signals"]["keywords"], {"L1": ["không cho phép"]})
        self.assertEqual(len(result["needs_confirmation_because"]), 2)

    def test_machine_signals_and_llm_are_advisory_only(self):
        self.config()
        self.decision("INV-001")
        self.decision("STD-API-001", scope=["orders"], rubric=self.rubric(shared_convention=1))
        result = self.classify("STD-API-001", llm=lambda d: {"layer": 4, "reason": "chỉ một module"})
        self.assertEqual(result["verdict"], "ok")
        self.assertEqual(result["suggested"]["llm_layer"], 4)
        self.assertEqual(len(result["advisories"]), 2)
        result = self.classify("STD-API-001", llm=lambda d: {"error": "hết quota"})
        self.assertEqual(result["verdict"], "ok")
        self.assertIn("LLM không chạy được: hết quota", result["advisories"])

    def test_widely_depended_on_spec_suggests_promotion(self):
        self.decision("INV-001")
        self.decision("SPEC-ORD-001", scope=["orders"])
        for n in (1, 2, 3):
            self.decision(f"LOC-ORD-00{n}", scope=["orders"], depends_on=["SPEC-ORD-001"])
        result = self.classify("SPEC-ORD-001")
        self.assertEqual(result["signals"]["in_degree"], 3)
        self.assertTrue(any("cân nhắc nâng" in a for a in result["advisories"]))

    def test_cli_fails_only_on_unconfirmed_flags(self):
        args = ["--root", str(self.root), "--today", TODAY.isoformat()]
        self.decision("INV-001")
        code, output = quiet(dc.main, args)
        self.assertEqual(code, 1)
        self.assertIn("flag_for_human", output)
        self.decision("INV-001", layer_confirmed_by="An")
        self.assertEqual(quiet(dc.main, args)[0], 0)
        self.assertEqual(quiet(dc.main, args + ["--only", "INV-404"])[0], 2)

    def test_llm_request_and_parsing(self):
        try:
            import anthropic  # noqa: F401
        except ImportError:
            self.skipTest("chưa cài anthropic")
        self.decision("INV-001", title="Số dư không âm", layer_confirmed_by="An")
        self.decision("SPEC-ORD-001", title="Luồng duyệt", scope=["orders"])
        report = self.report()
        calls = []

        def create(**kwargs):
            calls.append(kwargs)
            block = SimpleNamespace(type="text", text='{"layer": 4, "rubric_question": 4, "reason": "một module"}')
            return SimpleNamespace(stop_reason="end_turn", content=[block])

        client = SimpleNamespace(messages=SimpleNamespace(create=create))
        answer = dc.llm_suggestion(report.index["SPEC-ORD-001"], [report.index["INV-001"]], client, dc.DEFAULT_MODEL)
        self.assertEqual(answer, {"layer": 4, "reason": "một module"})
        request = calls[0]
        self.assertEqual(request["model"], dc.DEFAULT_MODEL)
        self.assertEqual(request["output_config"]["format"]["type"], "json_schema")
        self.assertIn('<vi_du layer="1">', request["system"][0]["text"])
        user = request["messages"][0]["content"]
        self.assertIn("Luồng duyệt", user)
        self.assertNotIn("layer: 4", user)  # không lộ layer khai báo cho model

        client.messages.create = lambda **kw: SimpleNamespace(stop_reason="refusal", content=[])
        self.assertIn("error", dc.llm_suggestion(report.index["SPEC-ORD-001"], [], client, dc.DEFAULT_MODEL))


class EvalTest(RepoCase):
    def gold(self):
        self.config()
        self.decision("INV-001", layer_confirmed_by="an")
        self.decision("STD-API-001", scope=["*"], layer_confirmed_by="an",
                      rules=[R("STD-API-001.R1", "api.page.size", "VALUE", 50)])
        self.decision("STD-API-002", scope=["*"], rules=[R("STD-API-002.R1", "api.sort.order", "VALUE", "asc")])

    def test_only_confirmed_decisions_are_scored(self):
        self.gold()
        result = de.evaluate(self.report())
        self.assertEqual([d.id for d in result["gold"]], ["INV-001", "STD-API-001"])
        self.assertNotIn("llm", result["sources"])

    def test_llm_examples_leave_out_the_decision_being_scored(self):
        self.gold()
        seen = {}

        def fake(d, examples, client, model):
            seen[d.id] = [e.id for e in examples]
            return {"layer": d.layer, "reason": ""}

        anthropic = SimpleNamespace(Anthropic=lambda: None)
        with mock.patch.dict(sys.modules, {"anthropic": anthropic}), mock.patch.object(dc, "llm_suggestion", fake):
            report = self.report()
            de.evaluate(report, dc.make_llm(report, "m"))
        self.assertEqual(seen, {"INV-001": ["STD-API-001"], "STD-API-001": ["INV-001"]})

    def test_wrong_direction_and_errors(self):
        self.gold()
        answers = {"INV-001": {"layer": 3, "reason": ""}, "STD-API-001": {"error": "hỏng"}}
        result = de.evaluate(self.report(), llm=lambda d: answers[d.id])
        llm = de.score(result["sources"]["llm"]["answers"])
        self.assertEqual((llm["total"], llm["correct"], llm["too_low"], llm["too_high"]), (1, 0, 0, 1))
        text = de.render(result)
        self.assertIn("sai INV-001: đúng là L1, trả lời L3", text)
        self.assertIn("bỏ qua STD-API-001: hỏng", text)

    def test_cli_without_confirmed_decisions(self):
        self.config()
        self.base()
        code, output = quiet(de.main, ["--root", str(self.root), "--today", TODAY.isoformat()])
        self.assertEqual(code, 0)
        self.assertIn("không có gì để đo", output)


class LedgerTest(RepoCase):
    ID = "STD-API-001"

    def setUp(self):
        super().setUp()
        self.config(ledger=True)
        self.decision("INV-001", date="2026-12-01")
        self.standard(50)

    def standard(self, size, **meta):
        meta.setdefault("date", "2026-12-01")
        self.decision(self.ID, rules=[R(f"{self.ID}.R1", "api.page.size", "VALUE", size)], **meta)

    def record(self, *ids, today=TODAY, reason="Lý do thay đổi"):
        return quiet(
            dl.main,
            ["record", *(ids or ["--all"]), "--reason", reason, "--by", "an",
             "--root", str(self.root), "--today", today.isoformat()],
        )

    def events(self, decision_id=ID):
        return [e["event"] for e in self.report().ledger[decision_id]]

    def test_missing_until_opened(self):
        self.assertEqual(self.errors(), ["LEDGER_MISSING", "LEDGER_MISSING"])
        self.assertEqual(self.record()[0], 0)
        self.assertEqual(self.errors(), [])
        self.assertEqual(self.events(), ["opened"])
        self.assertIn("sổ đã khớp", self.record(self.ID)[1].casefold())

    def test_change_needs_a_new_entry_and_shows_in_history(self):
        self.record()
        self.standard(20)
        self.assertEqual(self.errors(), ["LEDGER_STALE"])
        self.assertEqual(self.record(self.ID)[0], 0)
        self.assertEqual(self.errors(), [])
        self.assertEqual(self.events(), ["opened", "amended"])
        page = dg.render(self.report())["generated/ledger.md"]
        self.assertIn("`api.page.size` VALUE `50` | `api.page.size` VALUE `20`", page)

    def test_confirmation_status_change_and_removal(self):
        self.record()
        self.standard(50, layer_confirmed_by="an")
        self.record(self.ID)
        self.standard(50, layer_confirmed_by="an", status="deprecated")
        self.record(self.ID)
        (self.root / "decisions/L3-standards" / f"{self.ID}-x.md").unlink()
        self.assertEqual(self.errors(), ["LEDGER_ORPHAN"])
        self.record(self.ID)
        self.assertEqual(self.errors(), [])
        self.assertEqual(self.events(), ["opened", "confirmed", "deprecated", "removed"])

    def test_draft_is_not_recorded(self):
        self.standard(50, status="draft")
        code, output = self.record(self.ID)
        self.assertEqual(code, 2)
        self.assertIn("draft", output)

    def test_dates(self):
        self.standard(50, date=None)
        self.assertIn("DATE_MISSING", self.errors())
        self.standard(50)
        self.record()
        self.standard(20)
        code, output = self.record(self.ID, today=TODAY.replace(day=1))
        self.assertEqual(code, 2)
        self.assertIn("sớm hơn", output)

    def test_waiver_needs_approval_date(self):
        self.decision("LOC-ORD-001", date="2026-12-01",
                      rules=[R("LOC-ORD-001.R1", "api.page.size", "VALUE", 10)])
        self.waiver()
        self.assertIn("DATE_MISSING", self.errors())
        self.waiver(approved_on="2026-12-01")
        self.assertNotIn("DATE_MISSING", self.errors())

    def test_forged_or_broken_entries_are_rejected(self):
        self.record()
        entry = self.root / "ledger" / self.ID / "0001.yml"
        entry.write_text(entry.read_text(encoding="utf-8").replace("value: 50", "value: 99"), encoding="utf-8")
        self.assertEqual(self.errors(), ["LEDGER_STALE"])
        entry.rename(entry.with_name("0002.yml"))
        self.assertIn("LEDGER", self.errors())

    def test_not_enforced_unless_enabled(self):
        self.config()
        self.assertEqual(self.errors(), [])

    def test_existing_entries_are_append_only(self):
        path = f"ledger/{self.ID}/0001.yml"
        self.assertEqual(dp.check_process([("A", path)], set(), {}, dv.Config()), [])
        for status in ("M", "D"):
            problems = dp.check_process([(status, path)], set(), {}, dv.Config())
            self.assertEqual([p.code for p in problems], ["PROCESS_LEDGER"])


class QueryTest(RepoCase):
    def setUp(self):
        super().setUp()
        self.config(ledger=True)
        self.decision("INV-001", date="2026-12-01")
        self.decision("STD-API-001", date="2026-12-01", scope=["*"], body="Giá sàn.",
                      rules=[R("STD-API-001.R1", "api.page.size", "VALUE", 50)])
        self.decision("STD-API-002", date="2026-12-01", scope=["mobile"],
                      rules=[R("STD-API-002.R1", "api.page.size", "VALUE", 20)])

    def query(self, *args):
        return quiet(dq.main, [*args, "--root", str(self.root), "--today", TODAY.isoformat()])

    def rules(self, *args):
        code, output = self.query(*args, "--json")
        self.assertEqual(code, 0, output)
        return {r["rule"]: r for r in json.loads(output[output.index("["):])}

    def record(self):
        quiet(dl.main, ["record", "--all", "--reason", "Mở sổ", "--by", "an",
                        "--root", str(self.root), "--today", TODAY.isoformat()])

    def test_filters(self):
        self.record()
        self.assertEqual(set(self.rules("--subject", "api")), {"STD-API-001.R1", "STD-API-002.R1"})
        self.assertEqual(set(self.rules("--subject", "api.page.siz")), set())
        self.assertEqual(set(self.rules("--layer", "1")), {"INV-001.R1"})
        self.assertEqual(set(self.rules("--text", "GIÁ SÀN")), {"STD-API-001.R1"})
        self.assertEqual(set(self.rules("STD-API-002.R1")), {"STD-API-002.R1"})

    def test_module_applies_scope_and_precedence(self):
        self.record()
        orders = self.rules("--module", "orders", "--subject", "api")
        self.assertEqual(orders["STD-API-001.R1"]["overridden_by"], "STD-API-002.R1")
        billing = self.rules("--module", "billing", "--subject", "api")
        self.assertEqual(set(billing), {"STD-API-001.R1"})
        self.assertIsNone(billing["STD-API-001.R1"]["overridden_by"])

    def test_draft_is_hidden_unless_asked(self):
        self.decision("STD-API-003", status="draft", rules=[R("STD-API-003.R1", "api.sort", value="asc")])
        self.assertNotIn("STD-API-003.R1", self.rules())
        self.assertIn("STD-API-003.R1", self.rules("--status", "all"))
        self.assertIn("STD-API-003.R1", self.rules("STD-API-003"))

    def test_as_of_reads_the_ledger(self):
        self.record()
        self.decision("STD-API-001", date="2026-12-01", rules=[R("STD-API-001.R1", "api.page.size", "VALUE", 99)])
        later = TODAY + dt.timedelta(days=5)
        quiet(dl.main, ["record", "STD-API-001", "--reason", "Tăng cỡ trang", "--by", "an",
                        "--root", str(self.root), "--today", later.isoformat()])
        value = lambda day: self.rules("STD-API-001", "--as-of", day.isoformat())["STD-API-001.R1"]["value"]  # noqa: E731
        self.assertEqual(value(TODAY), 50)
        self.assertEqual(value(later), 99)
        self.assertEqual(self.rules("--as-of", (TODAY - dt.timedelta(days=1)).isoformat()), {})
        self.assertEqual(self.query("--as-of", TODAY.isoformat(), "--module", "orders")[0], 2)

    def test_decision_view_and_unknown_names(self):
        self.record()
        code, output = self.query("STD-API-001")
        self.assertEqual(code, 0)
        for part in ("Giá sàn.", "Lịch sử:", "api.page.size"):
            self.assertIn(part, output)
        self.assertEqual(self.query("STD-API-999")[0], 2)
        self.assertEqual(self.query("--module", "kho")[0], 2)


if __name__ == "__main__":
    unittest.main()
