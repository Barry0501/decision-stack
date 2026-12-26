import datetime as dt
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))

import decisions_validate as dv  # noqa: E402

TODAY = dt.date(2026, 12, 21)
LAYER_OF = {prefix: layer for layer, prefix in dv.LAYER_PREFIX.items()}
DIR_OF = {layer: name for name, layer in dv.LAYER_DIRS.items()}
CONFIG = {
    "domains": ["api", "mobile"],
    "modules": {"orders": ["api", "mobile"], "billing": ["api"]},
}


def R(rule_id, subject, modality="MUST", value=None):
    rule = {"id": rule_id, "subject": subject, "modality": modality}
    if value is not None:
        rule["value"] = value
    return rule


class RepoCase(unittest.TestCase):
    """Dựng một kho quyết định tạm để test."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        shutil.copytree(REPO / "schemas", self.root / "schemas")
        (self.root / "decisions").mkdir()

    def config(self, **extra):
        data = {**CONFIG, **extra}
        (self.root / dv.CONFIG_FILE).write_text(yaml.safe_dump(data), encoding="utf-8")

    def raw(self, rel, text):
        path = self.root / "decisions" / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def decision(self, decision_id, folder=None, name=None, body="Nội dung.", **meta):
        """Ghi một quyết định hợp lệ theo mặc định; meta ghi đè từng trường."""
        layer = LAYER_OF[decision_id.split("-")[0]]
        data = {
            "id": decision_id,
            "layer": layer,
            "status": "accepted",
            "owners": ["team"],
            "scope": ["*"],
        }
        if layer > 1:
            data["depends_on"] = ["INV-001"]
        else:
            data["rules"] = [R(f"{decision_id}.R1", "money.balance")]
        data.update(meta)
        data = {k: v for k, v in data.items() if v is not None}
        rel = f"{folder or DIR_OF[layer]}/{name or decision_id + '-x.md'}"
        self.raw(rel, "---\n" + yaml.safe_dump(data, allow_unicode=True) + "---\n" + body)

    def waiver(self, waiver_id="WVR-2026-001", name=None, **meta):
        data = {
            "id": waiver_id,
            "target_rule": "STD-API-001.R1",
            "granted_to": "LOC-ORD-001.R1",
            "reason": "Đối tác chưa kịp chuyển đổi.",
            "approver": "kiến trúc sư",
            "expires": "2027-06-30",
        }
        data.update(meta)
        data = {k: v for k, v in data.items() if v is not None}
        path = self.root / "waivers" / (name or f"{waiver_id}.yml")
        path.parent.mkdir(exist_ok=True)
        path.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")

    def base(self):
        self.decision("INV-001")
        self.decision("PRN-001")

    def conflict_pair(self):
        """STD yêu cầu RFC7807, LOC yêu cầu định dạng cũ: LOC bị shadowed."""
        self.decision("INV-001")
        self.decision("STD-API-001", rules=[R("STD-API-001.R1", "api.error.format", value="rfc7807")])
        self.decision("LOC-ORD-001", rules=[R("LOC-ORD-001.R1", "api.error.format", "VALUE", "legacy")])

    def report(self, **kwargs):
        return dv.validate(self.root, today=TODAY, **kwargs)

    def errors(self, **kwargs):
        return sorted(p.code for p in self.report(**kwargs).errors)

    def warnings(self, **kwargs):
        return sorted(p.code for p in self.report(**kwargs).warnings)


class StructureTest(RepoCase):
    def test_repo_samples_are_valid(self):
        self.assertEqual(dv.validate(REPO, today=TODAY).problems, [])

    def test_valid_tree(self):
        self.base()
        self.assertEqual(self.report().problems, [])

    def test_missing_front_matter(self):
        self.raw("L2-principles/PRN-001-a.md", "Không có front matter")
        self.assertEqual(self.errors(), ["FRONTMATTER"])

    def test_schema_missing_field_and_unknown_key(self):
        self.decision("INV-001")
        self.decision("PRN-001", owners=None, depend_on=[])
        self.assertEqual(self.errors(), ["SCHEMA", "SCHEMA"])

    def test_depends_on_required_for_l4_and_l5(self):
        self.decision("INV-001")
        self.decision("STD-API-001", depends_on=None)
        self.assertEqual(self.errors(), [])
        self.decision("SPEC-ORD-001", depends_on=None)
        self.assertEqual(self.errors(), ["SCHEMA"])

    def test_dates_are_accepted_and_checked(self):
        self.decision("INV-001", review_by=dt.date(2027, 6, 30), date="2026-02-30")
        self.assertEqual(self.errors(), ["DATE"])

    def test_layer_must_match_directory(self):
        self.base()
        self.decision("STD-API-001", folder="L4-specs/orders")
        self.assertEqual(self.errors(), ["ID_PREFIX", "LAYER"])

    def test_cannot_lie_about_layer_to_depend_upwards(self):
        """Thư mục quyết định layer hiệu lực, không phải front matter."""
        self.base()
        self.decision("SPEC-ORD-001")
        self.decision("PRN-002", layer=4, depends_on=["SPEC-ORD-001"])
        self.assertEqual(self.errors(), ["DEP_LAYER", "LAYER"])

    def test_unknown_layer_directory(self):
        self.decision("INV-001", folder="misc")
        self.assertEqual(self.errors(), ["LOCATION"])

    def test_filename_must_start_with_id(self):
        self.decision("INV-001", name="no-negative-balance.md")
        self.assertEqual(self.errors(), ["FILENAME"])

    def test_duplicate_id(self):
        self.decision("INV-001", name="INV-001-a.md")
        self.decision("INV-001", name="INV-001-b.md")
        self.assertEqual(self.errors(), ["ID_DUPLICATE"])

    def test_rule_id_must_belong_to_decision(self):
        self.decision("INV-001")
        self.decision(
            "PRN-001",
            rules=[
                R("PRN-002.R1", "auth.session"),
                R("PRN-001.R2", "auth.session"),
                R("PRN-001.R2", "auth.token", "MUST_NOT"),
            ],
        )
        self.assertEqual(self.errors(), ["RULE_ID", "RULE_ID"])

    def test_value_modality_requires_value(self):
        self.decision("INV-001")
        self.decision("PRN-001", rules=[R("PRN-001.R1", "auth.session", "VALUE")])
        self.assertEqual(self.errors(), ["SCHEMA"])

    def test_scope_must_be_registered(self):
        self.config()
        self.decision("INV-001")
        self.decision("SPEC-ORD-001", scope=["orders", "api", "warehouse"])
        problems = self.report().errors
        self.assertEqual([p.code for p in problems], ["SCOPE_UNKNOWN"])
        self.assertIn("warehouse", problems[0].message)


class SubjectCatalogTest(RepoCase):
    CATALOG = {
        "namespaces": {
            "money": {"description": "Tiền và số dư", "sensitive": True},
            "api": {"description": "Hợp đồng API"},
        },
        "subjects": {
            "money.balance": {"description": "Số dư của tài khoản"},
            "api.error.format": {
                "description": "Định dạng thân response lỗi",
                "aliases": ["api.errors.format"],
            },
            "api.page.size": {"description": "Số bản ghi mỗi trang", "values": [20, 50]},
        },
    }

    def catalog(self, **subjects):
        data = {**self.CATALOG, "subjects": {**self.CATALOG["subjects"], **subjects}}
        (self.root / dv.SUBJECTS_FILE).write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")

    def standard(self, subject, **rule):
        self.decision("INV-001")
        self.decision("STD-API-001", rules=[R("STD-API-001.R1", subject, **rule)])

    def test_repo_without_catalog_accepts_any_subject(self):
        self.standard("anything.goes")
        self.assertEqual(self.report().problems, [])

    def test_known_subject(self):
        self.catalog()
        self.standard("api.error.format", value="rfc7807")
        self.assertEqual(self.report().problems, [])

    def test_unknown_subject_suggests_closest_name(self):
        self.catalog()
        self.standard("api.error.formats")
        problems = self.report().errors
        self.assertEqual([p.code for p in problems], ["SUBJECT_UNKNOWN"])
        self.assertIn("'api.error.format'", problems[0].message)

    def test_alias_points_to_canonical_name(self):
        self.catalog()
        self.standard("api.errors.format")
        problems = self.report().errors
        self.assertEqual([p.code for p in problems], ["SUBJECT_ALIAS"])
        self.assertIn("tên chuẩn 'api.error.format'", problems[0].message)

    def test_value_must_be_allowed(self):
        self.catalog()
        self.standard("api.page.size", modality="VALUE", value=30)
        self.assertEqual(self.errors(), ["SUBJECT_VALUE"])
        self.standard("api.page.size", modality="VALUE", value=50)
        self.assertEqual(self.errors(), [])

    def test_draft_rules_are_checked_too(self):
        self.catalog()
        self.decision("INV-001")
        self.decision("STD-API-001", status="draft", rules=[R("STD-API-001.R1", "api.unknown.thing")])
        self.assertEqual(self.errors(), ["SUBJECT_UNKNOWN"])

    def test_catalog_must_be_consistent(self):
        self.catalog(**{
            "ui.date.format": {"description": "Định dạng ngày hiển thị"},
            "api.error.schema": {"description": "Tên khác của lỗi", "aliases": ["api.errors.format", "api.page.size"]},
        })
        self.decision("INV-001")
        problems = self.report().errors
        self.assertEqual([p.code for p in problems], ["SUBJECT_CATALOG"] * 3)
        text = " ".join(p.message for p in problems)
        for expected in ("namespace 'ui'", "được khai cho cả", "trùng với một subject chuẩn"):
            self.assertIn(expected, text)

    def test_catalog_schema(self):
        self.decision("INV-001")
        (self.root / dv.SUBJECTS_FILE).write_text(
            "namespaces: {api: {description: Hợp đồng API}}\nsubjects: {NotValid: {description: x}}\n",
            encoding="utf-8",
        )
        codes = set(self.errors())
        self.assertEqual(codes, {"SUBJECTS_SCHEMA", "SUBJECT_UNKNOWN"})

    def test_sensitive_namespaces_come_from_catalog(self):
        self.catalog()
        self.decision("INV-001")
        self.assertEqual(self.report().config.sensitive_subjects, ("money",))


class DependencyTest(RepoCase):
    def test_dependency_unknown(self):
        self.decision("PRN-001")
        self.assertEqual(self.errors(), ["DEP_UNKNOWN"])

    def test_dependency_on_higher_layer(self):
        self.base()
        self.decision("INV-002", depends_on=["PRN-001"])
        self.assertEqual(self.errors(), ["DEP_LAYER"])

    def test_dependency_on_same_layer_is_allowed(self):
        self.base()
        self.decision("PRN-002", depends_on=["PRN-001"])
        self.assertEqual(self.errors(), [])

    def test_dependency_on_superseded(self):
        self.decision("INV-001")
        self.decision("INV-002", status="superseded", superseded_by="INV-001")
        self.decision("PRN-001", depends_on=["INV-002"])
        self.assertEqual(self.errors(), ["DEP_SUPERSEDED"])

    def test_superseded_requires_existing_successor(self):
        self.decision("INV-001", status="superseded", superseded_by="INV-009")
        self.assertEqual(self.errors(), ["SUPERSEDED_BY"])

    def test_self_dependency(self):
        self.decision("INV-001", depends_on=["INV-001"])
        self.assertEqual(self.errors(), ["DEP_SELF"])

    def test_cycle_in_same_layer(self):
        self.decision("INV-001")
        for this, other in (("PRN-001", "PRN-002"), ("PRN-002", "PRN-003"), ("PRN-003", "PRN-001")):
            self.decision(this, depends_on=["INV-001", other])
        problems = self.report().errors
        self.assertEqual([p.code for p in problems], ["DEP_CYCLE"])
        self.assertIn("PRN-001 -> PRN-002 -> PRN-003 -> PRN-001", problems[0].message)


class InvariantTest(RepoCase):
    def test_invariant_needs_rules(self):
        self.decision("INV-001", rules=None)
        self.assertEqual(self.errors(), ["L1_NO_RULES"])

    def test_retired_invariant_is_exempt(self):
        self.decision("INV-001")
        self.decision("INV-002", status="deprecated", rules=None)
        self.assertEqual(self.errors(), [])

    def test_rule_has_no_check_field(self):
        self.decision("INV-001", rules=[{**R("INV-001.R1", "money.balance"), "check": "checks/a.py"}])
        self.assertEqual(self.errors(), ["SCHEMA"])

    def test_l1_limit(self):
        self.config(limits={"max_l1_decisions": 1})
        self.decision("INV-001")
        self.decision("INV-002")
        self.assertEqual(self.errors(), ["L1_LIMIT"])


class ConflictTest(RepoCase):
    def test_rules_conflict_table(self):
        d = dv.Decision(path="x", dir_layer=3, meta={})
        rule = lambda modality, value=None: dv.Rule("X.R1", "a.b", modality, value, d)  # noqa: E731
        cases = [
            ("MUST", "a", "MUST", "b", True),
            ("MUST", "a", "VALUE", "A", False),
            ("MUST", "a", "MUST", None, False),
            ("SHOULD", "a", "VALUE", "b", True),
            ("MUST", None, "MUST_NOT", None, True),
            ("MUST", "a", "MUST_NOT", None, True),
            ("MUST", "a", "MUST_NOT", "a", True),
            ("MUST", "a", "MUST_NOT", "b", False),
            ("MUST", None, "MUST_NOT", "b", False),
            ("MUST_NOT", None, "MUST_NOT", "b", False),
        ]
        for m1, v1, m2, v2, expected in cases:
            with self.subTest(a=(m1, v1), b=(m2, v2)):
                self.assertEqual(dv.rules_conflict(rule(m1, v1), rule(m2, v2)), expected)
                self.assertEqual(dv.rules_conflict(rule(m2, v2), rule(m1, v1)), expected)

    def test_higher_layer_is_shadowed(self):
        self.conflict_pair()
        problems = self.report().errors
        self.assertEqual([p.code for p in problems], ["SHADOWED"])
        self.assertTrue(problems[0].path.endswith("LOC-ORD-001-x.md"))
        self.assertIn("xin waiver", problems[0].message)

    def test_conflict_with_invariant_offers_no_waiver(self):
        self.decision("INV-001", rules=[R("INV-001.R1", "money.balance.minimum", "VALUE", 0)])
        self.decision("SPEC-ORD-001", rules=[R("SPEC-ORD-001.R1", "money.balance.minimum", "VALUE", -100)])
        problems = self.report().errors
        self.assertEqual([p.code for p in problems], ["SHADOWED"])
        self.assertIn("không có waiver cho L1", problems[0].message)

    def test_draft_rules_do_not_conflict(self):
        self.conflict_pair()
        self.decision("LOC-ORD-001", status="draft", rules=[R("LOC-ORD-001.R1", "api.error.format", "VALUE", "legacy")])
        self.assertEqual(self.errors(), [])

    def test_disjoint_scopes_do_not_conflict(self):
        self.config()
        self.decision("INV-001")
        self.decision("STD-UI-001", scope=["mobile"], rules=[R("STD-UI-001.R1", "ui.date.format", value="dd/mm")])
        self.decision("SPEC-BIL-001", scope=["billing"], rules=[R("SPEC-BIL-001.R1", "ui.date.format", value="iso")])
        self.assertEqual(self.errors(), [])
        self.decision("SPEC-ORD-001", scope=["orders"], rules=[R("SPEC-ORD-001.R1", "ui.date.format", value="iso")])
        self.assertEqual(self.errors(), ["SHADOWED"])

    def test_same_layer_narrower_scope_wins(self):
        self.config()
        self.decision("INV-001")
        self.decision("STD-API-001", scope=["*"], rules=[R("STD-API-001.R1", "api.page.size", "VALUE", 50)])
        self.decision("STD-API-002", scope=["mobile"], rules=[R("STD-API-002.R1", "api.page.size", "VALUE", 20)])
        report = self.report()
        self.assertEqual(report.errors, [])
        self.assertEqual([p.code for p in report.warnings], ["OVERRIDDEN"])
        self.assertEqual(report.resolutions[0].winner.id, "STD-API-002.R1")
        self.assertEqual(report.resolutions[0].kind, "specific")

    def test_same_layer_newer_wins(self):
        self.decision("INV-001")
        self.decision("STD-API-001", date="2026-01-01", rules=[R("STD-API-001.R1", "api.page.size", "VALUE", 50)])
        self.decision("STD-API-002", date="2026-06-01", rules=[R("STD-API-002.R1", "api.page.size", "VALUE", 20)])
        report = self.report()
        self.assertEqual(report.errors, [])
        self.assertEqual(report.resolutions[0].winner.id, "STD-API-002.R1")
        self.assertEqual(report.resolutions[0].kind, "newer")

    def test_same_layer_without_tie_breaker_escalates(self):
        self.decision("INV-001")
        self.decision("STD-API-001", rules=[R("STD-API-001.R1", "api.page.size", "VALUE", 50)])
        self.decision("STD-API-002", rules=[R("STD-API-002.R1", "api.page.size", "VALUE", 20)])
        self.assertEqual(self.errors(), ["CONFLICT_UNRESOLVED"])


class WaiverTest(RepoCase):
    def test_active_waiver_lifts_shadowing(self):
        self.conflict_pair()
        self.waiver()
        report = self.report()
        self.assertEqual(report.problems, [])
        self.assertEqual([(r.kind, r.waiver.id) for r in report.resolutions], [("waived", "WVR-2026-001")])

    def test_waiver_for_decision_covers_its_rules(self):
        self.conflict_pair()
        self.waiver(granted_to="LOC-ORD-001")
        self.assertEqual(self.report().problems, [])

    def test_waiver_for_other_rule_does_not_apply(self):
        self.conflict_pair()
        self.decision("LOC-ORD-002", rules=[R("LOC-ORD-002.R1", "api.other.thing")])
        self.waiver(granted_to="LOC-ORD-002.R1")
        self.assertEqual(self.errors(), ["SHADOWED"])

    def test_expired_waiver_stops_working(self):
        self.conflict_pair()
        self.waiver(expires="2026-12-20")
        self.assertEqual(self.errors(), ["SHADOWED"])
        self.assertEqual(self.warnings(), ["WAIVER_EXPIRED"])
        self.assertEqual(self.errors(strict_dates=True), ["SHADOWED", "WAIVER_EXPIRED"])

    def test_waiver_valid_through_expiry_day(self):
        self.conflict_pair()
        self.waiver(expires=TODAY.isoformat())
        self.assertEqual(self.report().problems, [])

    def test_no_waiver_for_l1(self):
        self.decision("INV-001")
        self.decision("SPEC-ORD-001", rules=[R("SPEC-ORD-001.R1", "orders.x.y")])
        self.waiver(target_rule="INV-001.R1", granted_to="SPEC-ORD-001")
        self.assertEqual(self.errors(), ["WAIVER_L1"])

    def test_waiver_references_must_exist(self):
        self.conflict_pair()
        self.waiver(target_rule="STD-API-999.R1", granted_to="LOC-ORD-999")
        self.assertEqual(self.errors(), ["SHADOWED", "WAIVER_GRANTEE", "WAIVER_TARGET"])

    def test_waiver_needs_reason_approver_and_expiry(self):
        self.conflict_pair()
        self.waiver(reason=None, approver=None, expires=None)
        self.assertEqual(self.errors(), ["SHADOWED", "WAIVER_SCHEMA", "WAIVER_SCHEMA", "WAIVER_SCHEMA"])

    def test_waiver_filename_matches_id(self):
        self.conflict_pair()
        self.waiver(name="legacy-export.yml")
        self.assertEqual(self.errors(), ["SHADOWED", "WAIVER_ID"])


class BodyReferenceTest(RepoCase):
    def test_valid_references(self):
        self.base()
        self.decision("STD-API-001", body="Theo `INV-001` và INV-001.R1, xem STD-API-001.")
        self.assertEqual(self.report().problems, [])

    def test_unknown_decision_or_rule(self):
        self.base()
        self.decision("STD-API-001", body="Theo STD-API-999 và INV-001.R9.")
        self.assertEqual(self.errors(), ["BODY_REF_UNKNOWN", "BODY_REF_UNKNOWN"])

    def test_higher_layer_reference(self):
        self.base()
        self.decision("SPEC-ORD-001")
        self.decision("STD-API-001", body="Ngoại lệ ghi ở `SPEC-ORD-001`.")
        self.assertEqual(self.errors(), ["BODY_REF_LAYER"])

    def test_provenance_quote_may_name_a_higher_layer(self):
        self.base()
        self.decision("SPEC-ORD-001")
        self.decision("STD-API-001", body="> Tách từ `SPEC-ORD-001`.\n\nNội dung.")
        self.assertEqual(self.report().problems, [])
        self.decision("STD-API-002", body="> Tách từ SPEC-ORD-999.")
        self.assertEqual(self.errors(), ["BODY_REF_UNKNOWN"])

    def test_superseded_reference_allowed_only_for_successor(self):
        self.base()
        self.decision("STD-API-001", status="superseded", superseded_by="STD-API-002")
        self.decision("STD-API-002", body="Thay cho STD-API-001.")
        self.assertEqual(self.report().problems, [])
        self.decision("STD-API-003", body="Theo STD-API-001.")
        self.assertEqual(self.errors(), ["BODY_REF_SUPERSEDED"])

    def test_code_blocks_are_ignored(self):
        self.base()
        self.decision("STD-API-001", body="Ví dụ:\n\n```yaml\nid: STD-API-999\n```\n")
        self.assertEqual(self.report().problems, [])


class ReviewDateTest(RepoCase):
    def test_overdue_review(self):
        self.decision("INV-001", review_by="2026-12-20")
        self.assertEqual(self.errors(), [])
        self.assertEqual(self.warnings(), ["REVIEW_OVERDUE"])
        self.assertEqual(self.errors(strict_dates=True), ["REVIEW_OVERDUE"])

    def test_retired_decision_is_not_reviewed(self):
        self.decision("INV-001")
        self.decision("PRN-001", status="deprecated", review_by="2020-01-01")
        self.assertEqual(self.report().problems, [])


class CliTest(RepoCase):
    def test_exit_codes(self):
        self.base()
        args = ["--root", str(self.root), "--today", TODAY.isoformat()]
        self.assertEqual(dv.main(args + ["--format", "text"]), 0)
        self.decision("PRN-002", review_by="2026-01-01")
        self.assertEqual(dv.main(args), 0)
        self.assertEqual(dv.main(args + ["--strict-dates"]), 1)
        self.decision("LOC-ORD-001", layer=2)
        self.assertEqual(dv.main(args + ["--format", "github"]), 1)
        shutil.rmtree(self.root / "decisions")
        self.assertEqual(dv.main(args), 2)


if __name__ == "__main__":
    unittest.main()
