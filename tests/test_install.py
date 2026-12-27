import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(REPO / "scripts"))

import decisions_validate as dv  # noqa: E402
import check_version  # noqa: E402
import install  # noqa: E402


class InstallTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name).resolve()
        self.folder = self.project / "decision-stack"

    def run_tool(self, *args):
        return subprocess.run(
            [sys.executable, str(self.folder / "tools" / args[0]), *args[1:]],
            capture_output=True,
            text=True,
        )

    def test_fresh_install_passes_the_tools(self):
        install.install(self.project, update=False)
        self.assertTrue((self.project / ".github/workflows/decisions.yml").is_file())
        self.assertEqual(list((self.folder / "adr").iterdir()), [self.folder / "adr/TEMPLATE.md"])
        for args in (["decisions_generate.py"], ["decisions_validate.py"], ["decisions_generate.py", "--check"]):
            result = self.run_tool(*args)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_update_keeps_project_data_and_root_files(self):
        install.install(self.project, update=False)
        config = self.folder / "subjects.yml"
        workflow = self.project / ".github/workflows/decisions.yml"
        tool = self.folder / "tools/decisions_validate.py"
        for file in (config, workflow, tool):
            file.write_text("của dự án\n", encoding="utf-8")
        report = install.install(self.project, update=True)
        self.assertEqual(config.read_text(encoding="utf-8"), "của dự án\n")
        self.assertEqual(workflow.read_text(encoding="utf-8"), "của dự án\n")
        self.assertNotEqual(tool.read_text(encoding="utf-8"), "của dự án\n")
        self.assertTrue(any("Giữ nguyên .github/workflows/decisions.yml" in line for line in report))

    def test_refuses_wrong_state(self):
        with self.assertRaises(ValueError):
            install.install(self.project, update=True)
        self.folder.mkdir()
        with self.assertRaises(ValueError):
            install.install(self.project, update=False)
        with self.assertRaises(ValueError):
            install.install(REPO, update=False)

    def test_annotation_path_includes_subfolder(self):
        self.folder.mkdir()
        problem = dv.Problem("decisions/a.md", "X", "m")
        out = io.StringIO()
        previous = Path.cwd()
        os.chdir(self.folder)
        try:
            with mock.patch.dict(os.environ, {"GITHUB_WORKSPACE": str(self.project)}):
                with contextlib.redirect_stdout(out):
                    dv.print_problems([problem], "github")
        finally:
            os.chdir(previous)
        self.assertIn("file=decision-stack/decisions/a.md,", out.getvalue())


class VersionTest(unittest.TestCase):
    def test_shipped_changes_need_a_higher_version(self):
        self.assertIsNotNone(check_version.problem(["tools/decisions_ledger.py"], "0.3.0", "0.3.0"))
        self.assertIsNotNone(check_version.problem(["commands/save.md"], "0.3.0", "0.2.9"))
        self.assertIsNone(check_version.problem(["tools/decisions_ledger.py"], "0.9.0", "0.10.0"))

    def test_other_changes_do_not(self):
        changed = ["README.md", "tests/test_tools.py", "decisions/L1-invariants/INV-001-x.md", "scripts/check_version.py"]
        self.assertIsNone(check_version.problem(changed, "0.3.0", "0.3.0"))


if __name__ == "__main__":
    unittest.main()
