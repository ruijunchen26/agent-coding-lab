"""Tests for `aglab doctor` hygiene gates and JSON output."""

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
from aglab.doctor import run_doctor  # noqa: E402


def _make_healthy_repo(base: Path) -> Path:
    repo = base / "repo"
    (repo / "rules").mkdir(parents=True)
    (repo / "rules" / "AGENTS.md").write_text(
        "# Rules\n\n冲突裁决：用户当轮指令 > 项目级 AGENTS.md > 全局规则。\n",
        encoding="utf-8",
    )
    for name, inv, body in [
        ("alpha", "user", "See [ref.md](ref.md). Use `beta` when testing.\n"),
        ("beta", "model", "Model skill body.\n"),
        ("gamma", "user", "Independent user workflow.\n"),
    ]:
        sdir = repo / "skills" / name
        sdir.mkdir(parents=True)
        (sdir / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: desc for {name}\nmetadata:\n  invocation: {inv}\n---\n\n{body}",
            encoding="utf-8",
        )
    (repo / "skills" / "alpha" / "ref.md").write_text("# Ref\n", encoding="utf-8")
    return repo


class TestDoctor(unittest.TestCase):
    def test_real_repo_passes_doctor(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            res = run_doctor(REPO_ROOT, home_dir=Path(tmp))
            self.assertTrue(res["ok"], f"Real repo failed doctor: {res['errors']}")
            self.assertEqual(res["warnings"], [], f"Real repo had doctor warnings: {res['warnings']}")
            inv_check = next(c for c in res["checks"] if c["check"] == "skills_inventory")
            self.assertEqual(inv_check["count"], 13)

    def test_detects_over_budget_rules_and_missing_precedence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = _make_healthy_repo(tmp_path)
            (repo / "rules" / "AGENTS.md").write_text("\n".join(f"line {i}" for i in range(85)) + "\n", encoding="utf-8")
            res = run_doctor(repo, home_dir=tmp_path / "home")
            self.assertFalse(res["ok"])
            msgs = " ".join(e["message"] for e in res["errors"])
            self.assertIn("85 lines", msgs)
            self.assertIn("冲突裁决：", msgs)

    def test_detects_invalid_invocation_and_user_nesting(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = _make_healthy_repo(tmp_path)
            # Invalid invocation value
            (repo / "skills" / "beta" / "SKILL.md").write_text(
                "---\nname: beta\ndescription: bad\nmetadata:\n  invocation: invalid\n---\n\nbody\n",
                encoding="utf-8",
            )
            # user -> user nesting violation
            (repo / "skills" / "alpha" / "SKILL.md").write_text(
                "---\nname: alpha\ndescription: bad\nmetadata:\n  invocation: user\n---\n\nNow run `gamma` next.\n",
                encoding="utf-8",
            )
            res = run_doctor(repo, home_dir=tmp_path / "home")
            self.assertFalse(res["ok"])
            checks = {e["check"] for e in res["errors"]}
            self.assertIn("skill_invocation", checks)
            self.assertIn("invocation_nesting", checks)

    def test_detects_broken_links_and_stale_references(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = _make_healthy_repo(tmp_path)
            (repo / "skills" / "beta" / "SKILL.md").write_text(
                "---\nname: beta\ndescription: broken\nmetadata:\n  invocation: model\n---\n\n"
                "See [missing.md](missing.md) and run /setup-matt-pocock-skills.\n",
                encoding="utf-8",
            )
            res = run_doctor(repo, home_dir=tmp_path / "home")
            self.assertFalse(res["ok"])
            checks = {e["check"] for e in res["errors"]}
            self.assertIn("markdown_links", checks)
            self.assertIn("stale_references", checks)

    def test_detects_dangling_and_mismatched_routing_table_entries(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = _make_healthy_repo(tmp_path)
            (repo / "rules" / "AGENTS.md").write_text(
                "# Rules\n\n"
                "冲突裁决：用户当轮指令 > 项目级 AGENTS.md > 全局规则。\n\n"
                "| Stage | Skill | Tier |\n"
                "| :--- | :--- | :--- |\n"
                "| Ghost | `missing-skill` | `user` |\n"
                "| Wrong tier | `beta` | `user` |\n",
                encoding="utf-8",
            )
            res = run_doctor(repo, home_dir=tmp_path / "home")
            self.assertFalse(res["ok"])
            routing_msgs = [e["message"] for e in res["errors"] if e["check"] == "routing_table"]
            self.assertEqual(len(routing_msgs), 2)
            self.assertTrue(any("missing-skill" in m for m in routing_msgs))
            self.assertTrue(any("beta" in m for m in routing_msgs))

            # Language packs (`lang-*`) are project-scoped and do not warn when omitted from global routing table
            lang_dir = repo / "skills" / "lang-python"
            lang_dir.mkdir(parents=True)
            (lang_dir / "SKILL.md").write_text(
                "---\nname: lang-python\ndescription: Python pack\nmetadata:\n  invocation: model\n---\n\nbody\n",
                encoding="utf-8",
            )
            (repo / "rules" / "AGENTS.md").write_text(
                "# Rules\n\n"
                "冲突裁决：用户当轮指令 > 项目级 AGENTS.md > 全局规则。\n\n"
                "| Stage | Skill | Tier |\n"
                "| :--- | :--- | :--- |\n"
                "| Alpha | `alpha` | `user` |\n"
                "| Beta | `beta` | `model` |\n"
                "| Gamma | `gamma` | `user` |\n",
                encoding="utf-8",
            )
            res2 = run_doctor(repo, home_dir=tmp_path / "home")
            self.assertTrue(res2["ok"])
            self.assertEqual(res2["warnings"], [])

    def test_cli_doctor_json_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = _make_healthy_repo(tmp_path)
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = cli_main(["--repo", str(repo), "--home", str(tmp_path / "home"), "doctor", "--json"])
            self.assertEqual(rc, 0)
            self.assertTrue(json.loads(buf.getvalue())["ok"])


if __name__ == "__main__":
    unittest.main()
