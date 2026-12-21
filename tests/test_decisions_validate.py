import shutil
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))

import decisions_validate as dv  # noqa: E402

INV = """
    id: INV-001
    layer: 1
    status: accepted
    owners: [arch]
    scope: ["*"]
"""
PRN = """
    id: PRN-001
    layer: 2
    status: accepted
    owners: [arch]
    scope: ["*"]
    depends_on: [INV-001]
"""


class ValidateTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        (self.root / "schemas").mkdir()
        shutil.copy(REPO / "schemas" / "decision.schema.json", self.root / "schemas")
        (self.root / "decisions").mkdir()

    def write(self, rel, front_matter, body="Nội dung."):
        path = self.root / "decisions" / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "---\n" + textwrap.dedent(front_matter).strip() + "\n---\n" + body,
            encoding="utf-8",
        )

    def codes(self):
        return sorted(p.code for p in dv.validate(self.root).problems)

    def base(self):
        self.write("L1-invariants/INV-001-a.md", INV)
        self.write("L2-principles/PRN-001-b.md", PRN)

    def test_repo_samples_are_valid(self):
        self.assertEqual(dv.validate(REPO).problems, [])

    def test_valid_tree(self):
        self.base()
        self.assertEqual(self.codes(), [])

    def test_missing_front_matter(self):
        path = self.root / "decisions" / "L1-invariants" / "INV-001-a.md"
        path.parent.mkdir(parents=True)
        path.write_text("Không có front matter", encoding="utf-8")
        self.assertEqual(self.codes(), ["FRONTMATTER"])

    def test_schema_missing_field_and_unknown_key(self):
        self.write(
            "L1-invariants/INV-001-a.md",
            """
            id: INV-001
            layer: 1
            status: accepted
            scope: ["*"]
            depend_on: []
            """,
        )
        self.assertEqual(self.codes(), ["SCHEMA", "SCHEMA"])

    def test_depends_on_required_above_l1(self):
        self.base()
        self.write(
            "L3-standards/STD-API-001-c.md",
            """
            id: STD-API-001
            layer: 3
            status: accepted
            owners: [platform]
            scope: [api]
            """,
        )
        self.assertEqual(self.codes(), ["SCHEMA"])

    def test_review_by_date_is_accepted(self):
        self.write("L1-invariants/INV-001-a.md", INV + "    review_by: 2027-06-30\n")
        self.assertEqual(self.codes(), [])

    def test_layer_must_match_directory(self):
        self.base()
        self.write(
            "L4-specs/orders/STD-API-001-c.md",
            """
            id: STD-API-001
            layer: 3
            status: accepted
            owners: [platform]
            scope: [api]
            depends_on: [PRN-001]
            """,
        )
        self.assertEqual(self.codes(), ["ID_PREFIX", "LAYER"])

    def test_cannot_lie_about_layer_to_depend_upwards(self):
        """Thư mục quyết định layer hiệu lực, không phải front matter."""
        self.base()
        self.write(
            "L4-specs/orders/SPEC-ORD-001-c.md",
            """
            id: SPEC-ORD-001
            layer: 4
            status: accepted
            owners: [orders]
            scope: [orders]
            depends_on: [INV-001]
            """,
        )
        self.write(
            "L2-principles/PRN-002-d.md",
            """
            id: PRN-002
            layer: 4
            status: accepted
            owners: [arch]
            scope: ["*"]
            depends_on: [SPEC-ORD-001]
            """,
        )
        self.assertEqual(self.codes(), ["DEP_LAYER", "LAYER"])

    def test_unknown_layer_directory(self):
        self.write("misc/INV-001-a.md", INV)
        self.assertEqual(self.codes(), ["LOCATION"])

    def test_filename_must_start_with_id(self):
        self.write("L1-invariants/no-negative-balance.md", INV)
        self.assertEqual(self.codes(), ["FILENAME"])

    def test_duplicate_id(self):
        self.write("L1-invariants/INV-001-a.md", INV)
        self.write("L1-invariants/INV-001-b.md", INV)
        self.assertEqual(self.codes(), ["ID_DUPLICATE"])

    def test_rule_id_must_belong_to_decision(self):
        self.write(
            "L1-invariants/INV-001-a.md",
            INV
            + """
    rules:
      - {id: INV-002.R1, subject: money.balance, modality: MUST}
      - {id: INV-001.R2, subject: money.balance, modality: MUST}
      - {id: INV-001.R2, subject: money.transfer, modality: MUST_NOT}
    """,
        )
        self.assertEqual(self.codes(), ["RULE_ID", "RULE_ID"])

    def test_value_modality_requires_value(self):
        self.write(
            "L1-invariants/INV-001-a.md",
            INV + "    rules:\n      - {id: INV-001.R1, subject: money.balance, modality: VALUE}\n",
        )
        self.assertEqual(self.codes(), ["SCHEMA"])

    def test_dependency_unknown(self):
        self.write("L2-principles/PRN-001-b.md", PRN)
        self.assertEqual(self.codes(), ["DEP_UNKNOWN"])

    def test_dependency_on_higher_layer(self):
        self.base()
        self.write(
            "L1-invariants/INV-002-c.md",
            INV.replace("INV-001", "INV-002") + "    depends_on: [PRN-001]\n",
        )
        self.assertEqual(self.codes(), ["DEP_LAYER"])

    def test_dependency_on_same_layer_is_allowed(self):
        self.base()
        self.write(
            "L2-principles/PRN-002-c.md",
            PRN.replace("PRN-001", "PRN-002").replace("[INV-001]", "[PRN-001]"),
        )
        self.assertEqual(self.codes(), [])

    def test_dependency_on_superseded(self):
        self.write("L1-invariants/INV-001-a.md", INV)
        self.write(
            "L1-invariants/INV-002-old.md",
            INV.replace("INV-001", "INV-002").replace("accepted", "superseded")
            + "    superseded_by: INV-001\n",
        )
        self.write("L2-principles/PRN-001-b.md", PRN.replace("[INV-001]", "[INV-002]"))
        self.assertEqual(self.codes(), ["DEP_SUPERSEDED"])

    def test_superseded_requires_existing_successor(self):
        self.write(
            "L1-invariants/INV-001-a.md",
            INV.replace("accepted", "superseded") + "    superseded_by: INV-009\n",
        )
        self.assertEqual(self.codes(), ["SUPERSEDED_BY"])

    def test_self_dependency(self):
        self.write("L1-invariants/INV-001-a.md", INV + "    depends_on: [INV-001]\n")
        self.assertEqual(self.codes(), ["DEP_SELF"])

    def test_cycle_in_same_layer(self):
        self.write("L1-invariants/INV-001-a.md", INV)
        for this, other in (("PRN-001", "PRN-002"), ("PRN-002", "PRN-003"), ("PRN-003", "PRN-001")):
            self.write(
                f"L2-principles/{this}-x.md",
                PRN.replace("PRN-001", this).replace("[INV-001]", f"[INV-001, {other}]"),
            )
        problems = dv.validate(self.root).problems
        self.assertEqual([p.code for p in problems], ["DEP_CYCLE"])
        self.assertIn("PRN-001 -> PRN-002 -> PRN-003 -> PRN-001", problems[0].message)

    def test_cli_exit_codes(self):
        self.base()
        self.assertEqual(dv.main(["--root", str(self.root), "--format", "text"]), 0)
        self.write("L5-local/orders/LOC-ORD-001-x.md", PRN.replace("PRN-001", "LOC-ORD-001"))
        self.assertEqual(dv.main(["--root", str(self.root), "--format", "github"]), 1)
        shutil.rmtree(self.root / "decisions")
        self.assertEqual(dv.main(["--root", str(self.root)]), 2)


if __name__ == "__main__":
    unittest.main()
