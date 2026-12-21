import contextlib
import io
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(REPO / "tests"))

import decisions_classify as dc  # noqa: E402
import decisions_generate as dg  # noqa: E402
import decisions_process as dp  # noqa: E402
import decisions_validate as dv  # noqa: E402
import run_checks as rc  # noqa: E402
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

    def test_graph_and_coverage(self):
        self.base()
        files = dg.render(self.report())
        self.assertIn("PRN_001 --> INV_001", files["generated/precedence-graph.md"])
        self.assertIn("1/1 rule", files["generated/check-coverage.md"])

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
        texts = {self.ADR: "Sửa INV-001 vì ..."}
        self.assertEqual(self.codes(changes, self.LABEL, texts), ["PROCESS_ADR_REF"])
        texts = {self.ADR: "Sửa INV-001 và bỏ PRN-001."}
        self.assertEqual(self.codes(changes, self.LABEL, texts), [])

    def test_similar_id_does_not_count_as_mention(self):
        changes = [("M", self.L1), ("A", self.ADR)]
        self.assertEqual(self.codes(changes, self.LABEL, {self.ADR: "Sửa INV-0010."}), ["PROCESS_ADR_REF"])

    def test_template_or_deleted_adr_does_not_count(self):
        changes = [("M", self.L1), ("M", "adr/TEMPLATE.md"), ("D", self.ADR)]
        self.assertEqual(self.codes(changes, self.LABEL), ["PROCESS_ADR"])

    def test_moving_a_decision_out_of_l1_is_a_low_layer_change(self):
        changes = dp.parse_name_status(
            f"R087\t{self.L1}\tdecisions/L4-specs/orders/SPEC-ORD-009-balance.md\nM\tREADME.md\n"
        )
        self.assertEqual(changes[0], ("D", self.L1))
        self.assertEqual(self.codes(changes), ["PROCESS_ADR", "PROCESS_LABEL"])

    def test_protected_layers_are_configurable(self):
        config = dv.Config(protected_layers=(1,), required_label="arch-approved")
        problems = dp.check_process([("M", self.L2)], set(), {}, config)
        self.assertEqual(problems, [])
        problems = dp.check_process([("M", self.L1), ("A", self.ADR)], {"arch-approved"}, {self.ADR: "INV-001"}, config)
        self.assertEqual(problems, [])


class RunChecksTest(RepoCase):
    def test_sample_checks_pass_on_good_fixture_and_fail_on_bad(self):
        base = ["--root", str(REPO), "--today", TODAY.isoformat(), "--strict", "--module", "orders", "--target"]
        code, output = quiet(rc.main, base + [str(REPO / "tests/fixtures/good-app")])
        self.assertEqual(code, 0, output)
        code, output = quiet(rc.main, base + [str(REPO / "tests/fixtures/bad-app")])
        self.assertEqual(code, 1)
        for expected in ("thiếu CHECK (balance >= 0)", "không yêu cầu xác thực", "application/problem+json",
                         "@rule STD-API-999.R1", "CHƯA PHỦ SPEC-ORD-004.R2", "chưa phủ LOC-ORD-022.R1"):
            self.assertIn(expected, output)

    def failing_standard(self):
        self.config()
        self.decision("INV-001")
        self.check_file("checks/L3/fail.py", "import sys\nprint('sai định dạng')\nsys.exit(1)\n")
        self.decision("STD-API-001", scope=["api"], rules=[R("STD-API-001.R1", "api.error.format", check="checks/L3/fail.py")])
        (self.root / "app").mkdir()
        return ["--root", str(self.root), "--today", TODAY.isoformat(), "--target", str(self.root / "app")]

    def test_failing_check_fails_the_run(self):
        code, output = quiet(rc.main, self.failing_standard())
        self.assertEqual(code, 1)
        self.assertIn("VI PHẠM checks/L3/fail.py (STD-API-001.R1)", output)
        self.assertIn("sai định dạng", output)

    def test_module_waiver_excuses_failure_until_it_expires(self):
        args = self.failing_standard()
        self.waiver(granted_to="orders")
        code, output = quiet(rc.main, args + ["--module", "orders"])
        self.assertEqual(code, 0, output)
        self.assertIn("MIỄN", output)
        self.assertEqual(quiet(rc.main, args + ["--module", "billing"])[0], 1)
        self.waiver(granted_to="orders", expires="2026-01-01")
        self.assertEqual(quiet(rc.main, args + ["--module", "orders"])[0], 1)

    def coverage_repo(self):
        self.config()
        self.decision("INV-001")
        self.decision("SPEC-ORD-001", scope=["orders"], rules=[R("SPEC-ORD-001.R1", "orders.approval.role")])
        self.decision("SPEC-BIL-001", scope=["billing"], rules=[R("SPEC-BIL-001.R1", "billing.invoice.number")])
        self.decision("LOC-ORD-001", scope=["orders"], rules=[R("LOC-ORD-001.R1", "orders.list.page_size")])
        self.app = self.root / "app"
        self.app.mkdir()
        return ["--root", str(self.root), "--today", TODAY.isoformat(), "--target", str(self.app)]

    def test_required_layer_rule_without_evidence_fails(self):
        args = self.coverage_repo() + ["--module", "orders"]
        code, output = quiet(rc.main, args)
        self.assertEqual(code, 1)
        self.assertIn("Độ phủ (module orders): 1/3", output)
        self.assertIn("CHƯA PHỦ SPEC-ORD-001.R1", output)
        self.assertIn("chưa phủ LOC-ORD-001.R1", output)  # L5 không bắt buộc
        self.assertNotIn("SPEC-BIL-001.R1", output)  # rule của module khác
        self.assertEqual(quiet(rc.main, args + ["--no-coverage"])[0], 0)

    def test_annotated_test_counts_as_evidence(self):
        args = self.coverage_repo() + ["--module", "orders"]
        (self.app / "approval_test.py").write_text("# @rule SPEC-ORD-001.R1\n", encoding="utf-8")
        code, output = quiet(rc.main, args)
        self.assertEqual(code, 0, output)
        self.assertIn("Độ phủ (module orders): 2/3", output)

    def test_without_module_every_rule_is_in_scope(self):
        args = self.coverage_repo()
        (self.app / "approval_test.py").write_text("# @rule SPEC-ORD-001.R1\n", encoding="utf-8")
        code, output = quiet(rc.main, args)
        self.assertEqual(code, 1)
        self.assertIn("CHƯA PHỦ SPEC-BIL-001.R1", output)

    def test_required_layers_are_configurable(self):
        args = self.coverage_repo() + ["--module", "orders"]
        self.config(coverage={"required_layers": [1, 5]})
        code, output = quiet(rc.main, args)
        self.assertEqual(code, 1)
        self.assertIn("CHƯA PHỦ LOC-ORD-001.R1", output)
        self.assertIn("chưa phủ SPEC-ORD-001.R1", output)

    def test_overridden_and_waived_rules_need_no_evidence(self):
        self.config()
        self.decision("INV-001")
        self.check_file("checks/L3/ok.py")
        self.decision("STD-API-001", scope=["api"], rules=[R("STD-API-001.R1", "api.error.format", value="rfc7807", check="checks/L3/ok.py")])
        self.decision("SPEC-ORD-001", scope=["orders"], status="accepted",
                      rules=[R("SPEC-ORD-001.R1", "api.error.format", "VALUE", "legacy")])
        self.decision("SPEC-ORD-002", scope=["orders"], rules=[R("SPEC-ORD-002.R1", "orders.export.limit")])
        (self.root / "app").mkdir()
        self.waiver("WVR-2026-002", target_rule="SPEC-ORD-002.R1", granted_to="orders")
        args = ["--root", str(self.root), "--today", TODAY.isoformat(), "--target", str(self.root / "app"), "--module", "orders"]
        code, output = quiet(rc.main, args)
        # SPEC-ORD-001.R1 bị STD ghi đè nên không cần bằng chứng; SPEC-ORD-002.R1 được miễn.
        self.assertEqual(code, 0, output)
        self.assertNotIn("CHƯA PHỦ", output)

    def test_unsupported_check_type_is_skipped_unless_strict(self):
        self.decision("INV-001")
        self.check_file("checks/L3/errors.rego", "package x\n")
        self.decision("STD-API-001", rules=[R("STD-API-001.R1", "api.error.format", check="checks/L3/errors.rego")])
        (self.root / "app").mkdir()
        args = ["--root", str(self.root), "--target", str(self.root / "app")]
        code, output = quiet(rc.main, args)
        self.assertEqual(code, 0)
        self.assertIn("BỎ QUA", output)
        self.assertEqual(quiet(rc.main, args + ["--strict"])[0], 1)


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


if __name__ == "__main__":
    unittest.main()
