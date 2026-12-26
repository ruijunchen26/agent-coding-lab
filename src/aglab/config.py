"""Configuration, target mappings, and source repository discovery."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import subprocess
from typing import Dict, List, Optional

AGY_SCOPED_RULE_FRONTMATTER = """---
trigger: model_decision
description: >-
  Apply when writing, designing, debugging, reviewing, testing, or refactoring
  code, working inside a software repository, or planning technical changes.
  Do not apply to non-coding conversations (e.g., language practice, calendar,
  personal notes).
---

<!-- Managed by aglab. Edit source in agent-coding-lab/rules/AGENTS.md and run `aglab sync`. -->
"""


@dataclass(frozen=True)
class ToolTarget:
    name: str
    root_dir: Path
    rule_relpath: str
    rule_mode: str  # "scoped_file" | "managed_block"
    skills_dirname: str = "skills"
    manifest_filename: str = ".aglab-manifest.json"
    default_enabled: bool = False

    @property
    def rule_path(self) -> Path:
        return self.root_dir / self.rule_relpath

    @property
    def skills_dir(self) -> Path:
        return self.root_dir / self.skills_dirname

    @property
    def manifest_path(self) -> Path:
        return self.root_dir / self.manifest_filename


def resolve_repo_root(explicit: Optional[Path] = None) -> Path:
    if explicit is not None:
        return explicit.expanduser().resolve()
    return Path(__file__).resolve().parents[2]


def default_targets(home_dir: Optional[Path] = None) -> Dict[str, ToolTarget]:
    home = (home_dir or Path.home()).expanduser().resolve()
    return {
        "antigravity": ToolTarget(
            name="antigravity",
            root_dir=home / ".gemini" / "config",
            rule_relpath="rules/aglab-coding.md",
            rule_mode="scoped_file",
            default_enabled=True,
        ),
        "claude": ToolTarget(
            name="claude",
            root_dir=home / ".claude",
            rule_relpath="CLAUDE.md",
            rule_mode="managed_block",
            default_enabled=False,
        ),
        "codex": ToolTarget(
            name="codex",
            root_dir=home / ".codex",
            rule_relpath="AGENTS.md",
            rule_mode="managed_block",
            default_enabled=False,
        ),
    }


def select_targets(
    target_names: Optional[List[str]] = None,
    home_dir: Optional[Path] = None,
) -> List[ToolTarget]:
    registry = default_targets(home_dir=home_dir)
    if target_names:
        selected: List[ToolTarget] = []
        for raw_name in target_names:
            name = raw_name.strip().lower()
            if not name:
                continue
            if name not in registry:
                valid = ", ".join(sorted(registry))
                raise ValueError(f"Unknown target '{name}'. Valid targets: {valid}")
            selected.append(registry[name])
        return selected

    selected = []
    for target in registry.values():
        if target.default_enabled or target.root_dir.exists():
            selected.append(target)
    return selected


def default_backup_root(home_dir: Optional[Path] = None) -> Path:
    home = (home_dir or Path.home()).expanduser().resolve()
    return home / ".aglab-backups"


def discover_skills(repo_root: Path) -> List[str]:
    skills_dir = repo_root / "skills"
    if not skills_dir.is_dir():
        return []
    found: List[str] = []
    for entry in sorted(skills_dir.iterdir()):
        if entry.is_dir() and (entry / "SKILL.md").is_file():
            found.append(entry.name)
    return found


def get_source_commit(repo_root: Path) -> str:
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo_root), "rev-parse", "--short", "HEAD"],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return proc.stdout.strip()
    except OSError:
        pass
    return "uncommitted"


def render_agy_scoped_rule(raw_agents_md: str) -> str:
    body = raw_agents_md.strip("\n") + "\n"
    return AGY_SCOPED_RULE_FRONTMATTER + "\n" + body
