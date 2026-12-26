"""Tests for Layer 1 global snapshot sync, Managed Blocks, conflict protection, and remove."""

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
from aglab.snapshot import MANAGED_BEGIN, MANAGED_END  # noqa: E402
from aglab.sync import diff_global, remove_global, sync_global  # noqa: E402


def _make_sample_repo(base: Path) -> Path:
    repo = base / "source-repo"
    (repo / "rules").mkdir(parents=True)
    (repo / "rules" / "AGENTS.md").write_text(
        "# Global Rules\n\n冲突裁决：用户当轮指令 > 项目级 AGENTS.md > 全局规则。\n\n- Rule v1\n",
        encoding="utf-8",
    )
    for skill_name, inv in [("tdd", "model"), ("write-spec", "user")]:
        sdir = repo / "skills" / skill_name
        sdir.mkdir(parents=True)
        (sdir / "SKILL.md").write_text(
            f"---\nname: {skill_name}\ndescription: test skill\nmetadata:\n  invocation: {inv}\n---\n\n# {skill_name} v1\n",
            encoding="utf-8",
        )
    return repo


class TestGlobalSync(unittest.TestCase):
    def test_agy_scoped_rule_preserves_gemini_md_and_unmanaged_skills(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = _make_sample_repo(tmp_path)
            home = tmp_path / "home"
            agy = home / ".gemini" / "config"
            agy.mkdir(parents=True)

            # Pre-existing private GEMINI.md and unmanaged skill (english-coach)
            private_gemini = "# Private machine notes\nKeep me untouched.\n"
            (agy / "GEMINI.md").write_text(private_gemini, encoding="utf-8")
            unmanaged = agy / "skills" / "english-coach"
            unmanaged.mkdir(parents=True)
            (unmanaged / "SKILL.md").write_text("# English Coach\n", encoding="utf-8")

            # Pre-existing unmanaged tdd skill (simulating initial takeover)
            old_tdd = agy / "skills" / "tdd"
            old_tdd.mkdir(parents=True)
            (old_tdd / "SKILL.md").write_text("# Old upstream tdd\n", encoding="utf-8")

            # 1. Dry-run makes zero mutations
            dry = sync_global(repo, home_dir=home, dry_run=True)
            self.assertTrue(dry["ok"])
            self.assertFalse((agy / "rules" / "aglab-coding.md").exists())
            self.assertEqual((old_tdd / "SKILL.md").read_text(encoding="utf-8"), "# Old upstream tdd\n")
            self.assertFalse((agy / ".aglab-manifest.json").exists())

            # 2. Real sync takes over tdd with backup, installs write-spec & scoped rule
            res = sync_global(repo, home_dir=home)
            self.assertTrue(res["ok"])
            self.assertIsNotNone(res["backup_dir"])
            self.assertEqual((agy / "GEMINI.md").read_text(encoding="utf-8"), private_gemini)
            self.assertEqual((unmanaged / "SKILL.md").read_text(encoding="utf-8"), "# English Coach\n")

            scoped_rule = (agy / "rules" / "aglab-coding.md").read_text(encoding="utf-8")
            self.assertIn("trigger: model_decision", scoped_rule)
            self.assertIn("冲突裁决：", scoped_rule)
            self.assertIn("# tdd v1", (old_tdd / "SKILL.md").read_text(encoding="utf-8"))
            self.assertTrue((Path(res["backup_dir"]) / "antigravity" / "skills" / "tdd" / "SKILL.md").is_file())

            # 3. Copy isolation: editing source repo does NOT mutate live target until explicit sync
            (repo / "skills" / "tdd" / "SKILL.md").write_text(
                "---\nname: tdd\ndescription: test\nmetadata:\n  invocation: model\n---\n\n# tdd v2\n",
                encoding="utf-8",
            )
            self.assertIn("# tdd v1", (old_tdd / "SKILL.md").read_text(encoding="utf-8"))

            d = diff_global(repo, home_dir=home)
            tdd_diff = next(s for s in d["targets"][0]["skills"] if s["name"] == "tdd")
            self.assertEqual(tdd_diff["status"], "outdated")

            # Explicit sync upgrades only when called
            res2 = sync_global(repo, skill_names=["tdd"], home_dir=home)
            self.assertTrue(res2["ok"])
            self.assertIn("# tdd v2", (old_tdd / "SKILL.md").read_text(encoding="utf-8"))

            # 4. Remove cleans managed items but preserves GEMINI.md and english-coach
            rem = remove_global(repo, home_dir=home)
            self.assertTrue(rem["ok"])
            self.assertFalse((agy / "rules" / "aglab-coding.md").exists())
            self.assertFalse((agy / "skills" / "tdd").exists())
            self.assertFalse((agy / "skills" / "write-spec").exists())
            self.assertTrue((agy / "GEMINI.md").is_file())
            self.assertTrue((unmanaged / "SKILL.md").is_file())

    def test_claude_and_codex_managed_block_coexistence_and_conflict(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = _make_sample_repo(tmp_path)
            home = tmp_path / "home"
            (home / ".claude").mkdir(parents=True)
            (home / ".codex").mkdir(parents=True)

            claude_md = home / ".claude" / "CLAUDE.md"
            codex_md = home / ".codex" / "AGENTS.md"
            claude_md.write_text("# My Personal Claude Prefs\nAlways use concise tone.\n", encoding="utf-8")
            codex_md.write_text("# My Codex Notes\n", encoding="utf-8")

            res = sync_global(repo, target_names=["claude", "codex"], home_dir=home)
            self.assertTrue(res["ok"])
            c_text = claude_md.read_text(encoding="utf-8")
            self.assertIn("# My Personal Claude Prefs", c_text)
            self.assertIn(MANAGED_BEGIN, c_text)
            self.assertIn(MANAGED_END, c_text)
            self.assertIn("- Rule v1", c_text)

            # Edit OUTSIDE managed block -> must NOT trigger conflict on upstream update
            claude_md.write_text(c_text + "\n# Footer added by user\n", encoding="utf-8")
            (repo / "rules" / "AGENTS.md").write_text(
                "# Global Rules\n\n冲突裁决：用户当轮指令 > 项目级 AGENTS.md > 全局规则。\n\n- Rule v2\n",
                encoding="utf-8",
            )
            res_up = sync_global(repo, target_names=["claude"], home_dir=home)
            self.assertTrue(res_up["ok"])
            c_after = claude_md.read_text(encoding="utf-8")
            self.assertIn("# My Personal Claude Prefs", c_after)
            self.assertIn("# Footer added by user", c_after)
            self.assertIn("- Rule v2", c_after)

            # Edit INSIDE managed block -> MUST block with LOCAL_CONFLICT unless --force
            tampered = c_after.replace("- Rule v2", "- Rule hacked locally")
            claude_md.write_text(tampered, encoding="utf-8")
            res_conflict = sync_global(repo, target_names=["claude"], home_dir=home)
            self.assertFalse(res_conflict["ok"])
            self.assertEqual(len(res_conflict["conflicts"]), 1)
            self.assertEqual(res_conflict["conflicts"][0]["action"], "LOCAL_CONFLICT")
            self.assertIn("- Rule hacked locally", claude_md.read_text(encoding="utf-8"))

            # Force backs up and resolves conflict while STILL preserving external user text
            res_force = sync_global(repo, target_names=["claude"], home_dir=home, force=True)
            self.assertTrue(res_force["ok"])
            self.assertIsNotNone(res_force["backup_dir"])
            c_fixed = claude_md.read_text(encoding="utf-8")
            self.assertIn("- Rule v2", c_fixed)
            self.assertIn("# My Personal Claude Prefs", c_fixed)
            self.assertIn("# Footer added by user", c_fixed)

            # Remove strips ONLY managed block, keeping user text intact
            rem = remove_global(repo, target_names=["claude", "codex"], home_dir=home)
            self.assertTrue(rem["ok"])
            c_removed = claude_md.read_text(encoding="utf-8")
            self.assertNotIn(MANAGED_BEGIN, c_removed)
            self.assertIn("# My Personal Claude Prefs", c_removed)
            self.assertIn("# Footer added by user", c_removed)
            self.assertIn("# My Codex Notes", codex_md.read_text(encoding="utf-8"))

    def test_cli_json_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = _make_sample_repo(tmp_path)
            home = tmp_path / "home"
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = cli_main(["--repo", str(repo), "--home", str(home), "sync", "--dry-run", "--json"])
            self.assertEqual(rc, 0)
            payload = json.loads(buf.getvalue())
            self.assertTrue(payload["ok"])
            self.assertTrue(payload["dry_run"])
            self.assertEqual(payload["targets"][0]["target"], "antigravity")


if __name__ == "__main__":
    unittest.main()
