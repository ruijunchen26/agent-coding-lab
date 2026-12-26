"""Tests for Layer 2 per-project scaffolding and version-pinned on-demand skill upgrades."""

from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from aglab.cli import main as cli_main  # noqa: E402
from aglab.project import diff_project, init_project, upgrade_project  # noqa: E402


def _make_sample_repo(base: Path) -> Path:
    repo = base / "source-repo"
    tpl = repo / "templates" / "project"
    (tpl / "docs" / "adr").mkdir(parents=True)
    (tpl / "docs" / "features").mkdir(parents=True)
    (tpl / "docs" / "specs" / "_template").mkdir(parents=True)
    (tpl / "docs" / "handoffs").mkdir(parents=True)
    (tpl / "AGENTS.md").write_text("# Template AGENTS\n", encoding="utf-8")
    (tpl / "CODING_STANDARDS.md").write_text("# Standards\n", encoding="utf-8")
    (tpl / "GLOSSARY.md").write_text("# Glossary\n", encoding="utf-8")
    (tpl / "docs" / "adr" / "0000-template.md").write_text("# ADR\n", encoding="utf-8")
    (tpl / "docs" / "features" / "INDEX.md").write_text("# Index\n", encoding="utf-8")
    (tpl / "docs" / "specs" / "_template" / "spec.md").write_text("# Spec\n", encoding="utf-8")
    (tpl / "docs" / "handoffs" / ".gitkeep").write_text("", encoding="utf-8")

    for name in ("tdd", "code-review"):
        sdir = repo / "skills" / name
        sdir.mkdir(parents=True)
        (sdir / "SKILL.md").write_text(f"# {name} v1\n", encoding="utf-8")
    return repo


class TestProjectIsolation(unittest.TestCase):
    def test_init_scaffolds_minimal_template_without_overwriting_existing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = _make_sample_repo(tmp_path)
            proj = tmp_path / "my-app"
            proj.mkdir()
            (proj / "AGENTS.md").write_text("# Custom Existing AGENTS\n", encoding="utf-8")

            res = init_project(repo, proj, skills_spec="none", home_dir=tmp_path / "home")
            self.assertTrue(res["ok"])
            self.assertEqual((proj / "AGENTS.md").read_text(encoding="utf-8"), "# Custom Existing AGENTS\n")
            self.assertTrue((proj / "GLOSSARY.md").is_file())
            self.assertTrue((proj / "docs" / "adr" / "0000-template.md").is_file())
            self.assertTrue((proj / "docs" / "features" / "INDEX.md").is_file())
            self.assertTrue((proj / "docs" / "specs" / "_template" / "spec.md").is_file())
            self.assertFalse((proj / ".agents" / "aglab.lock.json").exists())

    def test_per_project_pin_diff_upgrade_and_conflict_protection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = _make_sample_repo(tmp_path)
            home = tmp_path / "home"
            proj = tmp_path / "app-one"
            proj.mkdir()

            # Pin tdd + code-review into project
            init_res = init_project(repo, proj, skills_spec="tdd,code-review", home_dir=home)
            self.assertTrue(init_res["ok"])
            self.assertTrue((proj / ".agents" / "aglab.lock.json").is_file())
            self.assertEqual((proj / ".agents" / "skills" / "tdd" / "SKILL.md").read_text(encoding="utf-8"), "# tdd v1\n")

            # Upstream modifies BOTH skills; project remains isolated at v1
            (repo / "skills" / "tdd" / "SKILL.md").write_text("# tdd v2\n", encoding="utf-8")
            (repo / "skills" / "code-review" / "SKILL.md").write_text("# code-review v2\n", encoding="utf-8")
            self.assertEqual((proj / ".agents" / "skills" / "tdd" / "SKILL.md").read_text(encoding="utf-8"), "# tdd v1\n")

            d = diff_project(repo, proj)
            statuses = {s["name"]: s["status"] for s in d["skills"]}
            self.assertEqual(statuses, {"code-review": "outdated", "tdd": "outdated"})

            # Upgrade ONLY tdd; code-review stays on v1
            up = upgrade_project(repo, proj, skill_names=["tdd"], home_dir=home)
            self.assertTrue(up["ok"])
            self.assertEqual((proj / ".agents" / "skills" / "tdd" / "SKILL.md").read_text(encoding="utf-8"), "# tdd v2\n")
            self.assertEqual(
                (proj / ".agents" / "skills" / "code-review" / "SKILL.md").read_text(encoding="utf-8"),
                "# code-review v1\n",
            )

            # Local edit in project blocks upgrade until --force
            (proj / ".agents" / "skills" / "code-review" / "SKILL.md").write_text("# local tweak\n", encoding="utf-8")
            d2 = diff_project(repo, proj)
            statuses2 = {s["name"]: s["status"] for s in d2["skills"]}
            self.assertEqual(statuses2["code-review"], "locally-modified")

            up_blocked = upgrade_project(repo, proj, skill_names=["code-review"], home_dir=home)
            self.assertFalse(up_blocked["ok"])
            self.assertEqual(up_blocked["conflicts"][0]["action"], "LOCAL_CONFLICT")

            up_forced = upgrade_project(repo, proj, skill_names=["code-review"], home_dir=home, force=True)
            self.assertTrue(up_forced["ok"])
            self.assertIsNotNone(up_forced["backup_dir"])
            self.assertEqual(
                (proj / ".agents" / "skills" / "code-review" / "SKILL.md").read_text(encoding="utf-8"),
                "# code-review v2\n",
            )

    def test_cli_project_json_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = _make_sample_repo(tmp_path)
            home = tmp_path / "home"
            proj = tmp_path / "cli-app"
            proj.mkdir()

            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = cli_main(
                    ["--repo", str(repo), "--home", str(home), "init", str(proj), "--skills", "tdd", "--json"]
                )
            self.assertEqual(rc, 0)
            self.assertTrue(json.loads(buf.getvalue())["ok"])

            buf2 = io.StringIO()
            with contextlib.redirect_stdout(buf2):
                rc2 = cli_main(["--repo", str(repo), "--home", str(home), "project", "diff", str(proj), "--json"])
            self.assertEqual(rc2, 0)
            diff_data = json.loads(buf2.getvalue())
            self.assertTrue(diff_data["pinned"])
            self.assertEqual(diff_data["skills"][0]["status"], "up-to-date")


if __name__ == "__main__":
    unittest.main()
