"""Layer 2: Per-project scaffolding and version-pinned on-demand skill upgrades."""

from __future__ import annotations

from pathlib import Path
import re
import shutil
from typing import Any, Dict, List, Optional, Tuple

from .config import default_backup_root, discover_skills, get_source_commit
from .snapshot import (
    backup_entry,
    classify_state,
    copy_tree_clean,
    hash_file,
    hash_tree,
    read_json,
    tree_digest,
    utc_iso,
    utc_timestamp,
    write_json,
)

LOCKFILE_RELPATH = Path(".agents/aglab.lock.json")
PROJECT_SKILLS_RELPATH = Path(".agents/skills")
_IGNORED_SCAN_DIRS = {
    ".git",
    ".agents",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    "node_modules",
    ".mypy_cache",
    ".ruff_cache",
    ".pytest_cache",
    "dist",
    "build",
}
_PYTHON_MARKER_FILES = (
    "pyproject.toml",
    "requirements.txt",
    "requirements-dev.txt",
    "setup.py",
    "setup.cfg",
    "Pipfile",
    "poetry.lock",
    "uv.lock",
)
_PYTHON_LINTER_FILES = ("ruff.toml", ".ruff.toml", ".flake8", ".pylintrc")
_PYTHON_TYPECHECK_FILES = ("pyrightconfig.json", "mypy.ini", ".mypy.ini")
_PYPROJECT_LINTER_RE = re.compile(r"^\s*\[tool\.(?:ruff|flake8|pylint)(?:\.|\])", re.MULTILINE)
_PYPROJECT_TYPECHECK_RE = re.compile(r"^\s*\[tool\.(?:pyright|basedpyright|mypy)(?:\.|\])", re.MULTILINE)
_INI_LINTER_RE = re.compile(r"^\s*\[(?:flake8|ruff|pylint)\]", re.MULTILINE)
_INI_TYPECHECK_RE = re.compile(r"^\s*\[mypy(?:\]|:)", re.MULTILINE)


def _parse_skills_spec(repo_root: Path, skills_spec: Optional[str]) -> List[str]:
    if not skills_spec or skills_spec.strip().lower() == "none":
        return []
    available = discover_skills(repo_root)
    raw = skills_spec.strip()
    if raw.lower() == "all":
        return available
    requested = [s.strip() for s in raw.split(",") if s.strip()]
    missing = [s for s in requested if s not in available]
    if missing:
        raise ValueError(f"Unknown skill(s): {', '.join(missing)}. Available: {', '.join(available)}")
    return sorted(set(requested))


def _parse_lang_spec(repo_root: Path, lang_spec: Optional[str]) -> List[str]:
    if not lang_spec or not lang_spec.strip():
        return []
    available = discover_skills(repo_root)
    available_langs = sorted(s[len("lang-") :] for s in available if s.startswith("lang-"))
    requested: List[str] = []
    for raw_item in lang_spec.split(","):
        item = raw_item.strip().lower()
        if not item:
            continue
        if item.startswith("lang-"):
            item = item[len("lang-") :]
        skill_name = f"lang-{item}"
        if skill_name not in available:
            avail_text = ", ".join(available_langs) if available_langs else "none"
            raise ValueError(
                f"Unknown language '{item}' (missing skill '{skill_name}'). Available languages: {avail_text}"
            )
        requested.append(item)
    return sorted(set(requested))


def _has_files_with_suffix(root: Path, suffixes: Tuple[str, ...], max_depth: int = 2) -> bool:
    if not root.is_dir():
        return False
    stack: List[Tuple[Path, int]] = [(root, 0)]
    while stack:
        current, depth = stack.pop()
        try:
            entries = list(current.iterdir())
        except OSError:
            continue
        for entry in entries:
            if entry.is_file() and entry.suffix.lower() in suffixes:
                return True
            if depth < max_depth and entry.is_dir() and not entry.is_symlink():
                if entry.name not in _IGNORED_SCAN_DIRS:
                    stack.append((entry, depth + 1))
    return False


def _read_text_safe(path: Path) -> str:
    if not path.is_file():
        return ""
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def _inspect_python_guardrails(project_dir: Path) -> Dict[str, bool]:
    pyproject_text = _read_text_safe(project_dir / "pyproject.toml")
    cfg_text = "\n".join(
        _read_text_safe(project_dir / name) for name in ("setup.cfg", "tox.ini")
    )
    has_linter = (
        any((project_dir / name).is_file() for name in _PYTHON_LINTER_FILES)
        or bool(_PYPROJECT_LINTER_RE.search(pyproject_text))
        or bool(_INI_LINTER_RE.search(cfg_text))
    )
    has_typecheck = (
        any((project_dir / name).is_file() for name in _PYTHON_TYPECHECK_FILES)
        or bool(_PYPROJECT_TYPECHECK_RE.search(pyproject_text))
        or bool(_INI_TYPECHECK_RE.search(cfg_text))
    )
    return {"linter": has_linter, "typecheck": has_typecheck}


def _detect_languages_and_recommendations(
    repo_root: Path,
    project_dir: Path,
    *,
    requested_langs: List[str],
    pinned_skills: List[str],
    recorded_skills: Dict[str, Any],
) -> Tuple[List[str], List[Dict[str, str]]]:
    detected_languages: List[str] = list(requested_langs)
    is_python = (
        "python" in detected_languages
        or any((project_dir / name).is_file() for name in _PYTHON_MARKER_FILES)
        or _has_files_with_suffix(project_dir, (".py",), max_depth=2)
    )
    if is_python and "python" not in detected_languages:
        detected_languages.append("python")
    detected_languages = sorted(set(detected_languages))

    available_skills = set(discover_skills(repo_root))
    effective_pinned = set(pinned_skills) | set(recorded_skills)
    recommendations: List[Dict[str, str]] = []

    if "python" in detected_languages:
        guardrails = _inspect_python_guardrails(project_dir)
        if not guardrails["linter"]:
            recommendations.append(
                {
                    "kind": "guardrail",
                    "language": "python",
                    "missing": "linter",
                    "message": "Python linter not configured (e.g., ruff). Add [tool.ruff] to pyproject.toml or ruff.toml.",
                }
            )
        if not guardrails["typecheck"]:
            recommendations.append(
                {
                    "kind": "guardrail",
                    "language": "python",
                    "missing": "typecheck",
                    "message": "Python typecheck not configured (e.g., pyright or mypy). Add [tool.pyright] / pyrightconfig.json or [tool.mypy].",
                }
            )
        if (
            "lang-python" in available_skills
            and "lang-python" not in effective_pinned
            and not (project_dir / PROJECT_SKILLS_RELPATH / "lang-python" / "SKILL.md").is_file()
        ):
            recommendations.append(
                {
                    "kind": "skill",
                    "language": "python",
                    "missing": "lang-python",
                    "message": "Python project detected without pinned 'lang-python' skill. Re-run with --lang python (or --skills lang-python) to pin Python guardrails.",
                }
            )

    return detected_languages, recommendations


def _ensure_backup_dir(backup_root: Path, session_ref: List[Optional[Path]]) -> Path:
    if session_ref[0] is None:
        session_ref[0] = backup_root / utc_timestamp()
    return session_ref[0]


def _current_skill_digest(skill_dir: Path) -> Optional[str]:
    if not skill_dir.exists() and not skill_dir.is_symlink():
        return None
    if skill_dir.is_dir():
        return tree_digest(hash_tree(skill_dir))
    return hash_file(skill_dir)


def init_project(
    repo_root: Path,
    project_dir: Path,
    *,
    skills_spec: str = "none",
    lang_spec: Optional[str] = None,
    dry_run: bool = False,
    force: bool = False,
    home_dir: Optional[Path] = None,
    backup_root: Optional[Path] = None,
) -> Dict[str, Any]:
    target_project = project_dir.expanduser().resolve()
    template_root = repo_root / "templates" / "project"
    if not template_root.is_dir():
        raise FileNotFoundError(f"Project template directory missing: {template_root}")

    requested_langs = _parse_lang_spec(repo_root, lang_spec)
    pinned_skills = sorted(
        set(_parse_skills_spec(repo_root, skills_spec)) | {f"lang-{lang}" for lang in requested_langs}
    )
    source_commit = get_source_commit(repo_root)
    b_root = (backup_root or default_backup_root(home_dir=home_dir)).expanduser().resolve()
    session_backup_ref: List[Optional[Path]] = [None]

    template_actions: List[Dict[str, Any]] = []
    for src_file in sorted(template_root.rglob("*")):
        if not src_file.is_file():
            continue
        rel = src_file.relative_to(template_root)
        dst_file = target_project / rel
        if dst_file.exists():
            if not force:
                template_actions.append(
                    {
                        "kind": "template",
                        "path": str(dst_file),
                        "relpath": rel.as_posix(),
                        "action": "SKIP_EXISTING",
                    }
                )
                continue
            action_rec: Dict[str, Any] = {
                "kind": "template",
                "path": str(dst_file),
                "relpath": rel.as_posix(),
                "action": "OVERWRITE",
            }
            if not dry_run:
                bdir = _ensure_backup_dir(b_root, session_backup_ref)
                bpath = backup_entry(dst_file, bdir, f"project/{target_project.name}/{rel.as_posix()}")
                action_rec["backup"] = str(bpath)
                dst_file.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_file, dst_file)
            else:
                action_rec["would_backup"] = True
            template_actions.append(action_rec)
        else:
            if not dry_run:
                dst_file.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_file, dst_file)
            template_actions.append(
                {
                    "kind": "template",
                    "path": str(dst_file),
                    "relpath": rel.as_posix(),
                    "action": "CREATE",
                }
            )

    lock_path = target_project / LOCKFILE_RELPATH
    existing_lock = read_json(lock_path) or {}
    recorded_skills: Dict[str, Any] = dict(existing_lock.get("skills") or {})
    new_lock_skills = dict(recorded_skills)
    skill_actions: List[Dict[str, Any]] = []
    conflicts: List[Dict[str, Any]] = []

    for skill_name in pinned_skills:
        src_skill_dir = repo_root / "skills" / skill_name
        dst_skill_dir = target_project / PROJECT_SKILLS_RELPATH / skill_name
        expected_digest = tree_digest(hash_tree(src_skill_dir))
        current_digest = _current_skill_digest(dst_skill_dir)
        recorded_digest = (recorded_skills.get(skill_name) or {}).get("digest")

        state = classify_state(expected_digest, current_digest, recorded_digest)
        item_action: Dict[str, Any] = {
            "kind": "skill",
            "name": skill_name,
            "path": str(dst_skill_dir),
            "action": state,
        }
        if state == "LOCAL_CONFLICT" and not force:
            item_action["blocked"] = True
            conflicts.append(item_action)
        elif state != "UNCHANGED" or skill_name not in recorded_skills:
            if not dry_run:
                if state in {"LOCAL_CONFLICT", "TAKEOVER_BACKUP"} and (
                    dst_skill_dir.exists() or dst_skill_dir.is_symlink()
                ):
                    bdir = _ensure_backup_dir(b_root, session_backup_ref)
                    bpath = backup_entry(
                        dst_skill_dir,
                        bdir,
                        f"project/{target_project.name}/.agents/skills/{skill_name}",
                    )
                    item_action["backup"] = str(bpath)
                copied_hashes = (
                    copy_tree_clean(src_skill_dir, dst_skill_dir)
                    if state != "UNCHANGED"
                    else hash_tree(dst_skill_dir)
                )
                new_lock_skills[skill_name] = {
                    "digest": tree_digest(copied_hashes),
                    "files": copied_hashes,
                }
            elif state in {"LOCAL_CONFLICT", "TAKEOVER_BACKUP"}:
                item_action["would_backup"] = True
        skill_actions.append(item_action)

    if not dry_run and (pinned_skills or existing_lock):
        write_json(
            lock_path,
            {
                "version": 1,
                "source_repo": str(repo_root),
                "source_commit": source_commit,
                "updated_at": utc_iso(),
                "skills": new_lock_skills,
            },
        )

    detected_languages, recommendations = _detect_languages_and_recommendations(
        repo_root,
        target_project,
        requested_langs=requested_langs,
        pinned_skills=pinned_skills,
        recorded_skills=new_lock_skills,
    )

    return {
        "ok": len(conflicts) == 0,
        "command": "init",
        "dry_run": dry_run,
        "force": force,
        "project_dir": str(target_project),
        "source_repo": str(repo_root),
        "source_commit": source_commit,
        "lockfile": str(lock_path) if (pinned_skills or existing_lock) else None,
        "backup_dir": str(session_backup_ref[0]) if session_backup_ref[0] else None,
        "detected_languages": detected_languages,
        "recommendations": recommendations,
        "templates": template_actions,
        "skills": skill_actions,
        "conflicts": conflicts,
    }


def diff_project(repo_root: Path, project_dir: Path) -> Dict[str, Any]:
    target_project = project_dir.expanduser().resolve()
    lock_path = target_project / LOCKFILE_RELPATH
    lock_data = read_json(lock_path)
    available = discover_skills(repo_root)
    source_commit = get_source_commit(repo_root)

    if not lock_data:
        return {
            "ok": True,
            "command": "project diff",
            "project_dir": str(target_project),
            "lockfile": str(lock_path),
            "pinned": False,
            "source_commit": source_commit,
            "skills": [],
            "available_unpinned": available,
        }

    recorded_skills: Dict[str, Any] = lock_data.get("skills") or {}
    skills_report: List[Dict[str, Any]] = []

    for skill_name in sorted(recorded_skills):
        dst_skill_dir = target_project / PROJECT_SKILLS_RELPATH / skill_name
        src_skill_dir = repo_root / "skills" / skill_name
        recorded_digest = (recorded_skills.get(skill_name) or {}).get("digest")
        current_digest = _current_skill_digest(dst_skill_dir)

        if not (src_skill_dir / "SKILL.md").is_file():
            status = "removed-upstream"
        elif current_digest is None:
            status = "missing-locally"
        else:
            expected_digest = tree_digest(hash_tree(src_skill_dir))
            state = classify_state(expected_digest, current_digest, recorded_digest)
            status = {
                "UNCHANGED": "up-to-date",
                "UPGRADE": "outdated",
                "LOCAL_CONFLICT": "locally-modified",
                "TAKEOVER_BACKUP": "unmanaged-existing",
                "CREATE": "missing-locally",
            }.get(state, state.lower())

        skills_report.append(
            {
                "name": skill_name,
                "status": status,
                "path": str(dst_skill_dir),
            }
        )

    unpinned = [name for name in available if name not in recorded_skills]

    return {
        "ok": True,
        "command": "project diff",
        "project_dir": str(target_project),
        "lockfile": str(lock_path),
        "pinned": True,
        "locked_commit": lock_data.get("source_commit"),
        "source_commit": source_commit,
        "skills": skills_report,
        "available_unpinned": unpinned,
    }


def upgrade_project(
    repo_root: Path,
    project_dir: Path,
    *,
    skill_names: Optional[List[str]] = None,
    dry_run: bool = False,
    force: bool = False,
    home_dir: Optional[Path] = None,
    backup_root: Optional[Path] = None,
) -> Dict[str, Any]:
    target_project = project_dir.expanduser().resolve()
    lock_path = target_project / LOCKFILE_RELPATH
    lock_data = read_json(lock_path) or {
        "version": 1,
        "source_repo": str(repo_root),
        "source_commit": get_source_commit(repo_root),
        "updated_at": utc_iso(),
        "skills": {},
    }
    recorded_skills: Dict[str, Any] = dict(lock_data.get("skills") or {})
    available = discover_skills(repo_root)

    if not skill_names or skill_names == ["all"]:
        target_skills = sorted(recorded_skills) if recorded_skills else available
    else:
        missing = [name for name in skill_names if name not in available]
        if missing:
            raise ValueError(f"Unknown skill(s): {', '.join(missing)}. Available: {', '.join(available)}")
        target_skills = sorted(set(skill_names))

    source_commit = get_source_commit(repo_root)
    b_root = (backup_root or default_backup_root(home_dir=home_dir)).expanduser().resolve()
    session_backup_ref: List[Optional[Path]] = [None]

    new_lock_skills = dict(recorded_skills)
    actions: List[Dict[str, Any]] = []
    conflicts: List[Dict[str, Any]] = []

    for skill_name in target_skills:
        src_skill_dir = repo_root / "skills" / skill_name
        dst_skill_dir = target_project / PROJECT_SKILLS_RELPATH / skill_name
        if not (src_skill_dir / "SKILL.md").is_file():
            actions.append(
                {
                    "kind": "skill",
                    "name": skill_name,
                    "path": str(dst_skill_dir),
                    "action": "REMOVED_UPSTREAM",
                }
            )
            continue

        expected_digest = tree_digest(hash_tree(src_skill_dir))
        current_digest = _current_skill_digest(dst_skill_dir)
        recorded_digest = (recorded_skills.get(skill_name) or {}).get("digest")

        state = classify_state(expected_digest, current_digest, recorded_digest)
        item_action: Dict[str, Any] = {
            "kind": "skill",
            "name": skill_name,
            "path": str(dst_skill_dir),
            "action": state,
        }
        if state == "LOCAL_CONFLICT" and not force:
            item_action["blocked"] = True
            conflicts.append(item_action)
        elif state != "UNCHANGED" or skill_name not in recorded_skills:
            if not dry_run:
                if state in {"LOCAL_CONFLICT", "TAKEOVER_BACKUP"} and (
                    dst_skill_dir.exists() or dst_skill_dir.is_symlink()
                ):
                    bdir = _ensure_backup_dir(b_root, session_backup_ref)
                    bpath = backup_entry(
                        dst_skill_dir,
                        bdir,
                        f"project/{target_project.name}/.agents/skills/{skill_name}",
                    )
                    item_action["backup"] = str(bpath)
                copied_hashes = (
                    copy_tree_clean(src_skill_dir, dst_skill_dir)
                    if state != "UNCHANGED"
                    else hash_tree(dst_skill_dir)
                )
                new_lock_skills[skill_name] = {
                    "digest": tree_digest(copied_hashes),
                    "files": copied_hashes,
                }
            elif state in {"LOCAL_CONFLICT", "TAKEOVER_BACKUP"}:
                item_action["would_backup"] = True
        actions.append(item_action)

    if not dry_run:
        write_json(
            lock_path,
            {
                "version": 1,
                "source_repo": str(repo_root),
                "source_commit": source_commit,
                "updated_at": utc_iso(),
                "skills": new_lock_skills,
            },
        )

    return {
        "ok": len(conflicts) == 0,
        "command": "project upgrade",
        "dry_run": dry_run,
        "force": force,
        "project_dir": str(target_project),
        "lockfile": str(lock_path),
        "source_commit": source_commit,
        "backup_dir": str(session_backup_ref[0]) if session_backup_ref[0] else None,
        "actions": actions,
        "conflicts": conflicts,
    }
