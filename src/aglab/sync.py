"""Layer 1: Global tool snapshot sync, diff, and remove."""

from __future__ import annotations

from pathlib import Path
import shutil
from typing import Any, Dict, List, Optional

from .config import (
    ToolTarget,
    default_backup_root,
    discover_skills,
    get_source_commit,
    render_agy_scoped_rule,
    select_targets,
)
from .snapshot import (
    backup_entry,
    classify_state,
    copy_tree_clean,
    extract_managed_block,
    hash_file,
    hash_tree,
    normalize_block_body,
    read_json,
    remove_managed_block,
    sha256_text,
    tree_digest,
    upsert_managed_block,
    utc_iso,
    utc_timestamp,
    write_json,
)


def _expected_rule_payload(repo_root: Path, target: ToolTarget) -> tuple[str, str]:
    raw = (repo_root / "rules" / "AGENTS.md").read_text(encoding="utf-8")
    if target.rule_mode == "scoped_file":
        rendered = render_agy_scoped_rule(raw)
        return rendered, sha256_text(rendered)
    if target.rule_mode == "managed_block":
        body = normalize_block_body(raw)
        return body, sha256_text(body)
    raise ValueError(f"Unsupported rule_mode: {target.rule_mode}")


def _current_rule_digest(target: ToolTarget) -> Optional[str]:
    if not target.rule_path.is_file():
        return None
    text = target.rule_path.read_text(encoding="utf-8")
    if target.rule_mode == "scoped_file":
        return sha256_text(text)
    block = extract_managed_block(text)
    if block is None:
        return None
    return sha256_text(block)


def _current_skill_digest(skill_dir: Path) -> Optional[str]:
    if not skill_dir.exists() and not skill_dir.is_symlink():
        return None
    if skill_dir.is_dir():
        return tree_digest(hash_tree(skill_dir))
    return hash_file(skill_dir)


def _resolve_requested_skills(repo_root: Path, skill_names: Optional[List[str]]) -> tuple[List[str], bool]:
    available = discover_skills(repo_root)
    if not skill_names or skill_names == ["all"]:
        return available, True
    missing = [name for name in skill_names if name not in available]
    if missing:
        raise ValueError(f"Unknown skill(s): {', '.join(missing)}. Available: {', '.join(available)}")
    return sorted(set(skill_names)), False


def _ensure_backup_dir(backup_root: Path, session_ref: List[Optional[Path]]) -> Path:
    if session_ref[0] is None:
        session_ref[0] = backup_root / utc_timestamp()
    return session_ref[0]


def sync_global(
    repo_root: Path,
    *,
    target_names: Optional[List[str]] = None,
    skill_names: Optional[List[str]] = None,
    dry_run: bool = False,
    force: bool = False,
    home_dir: Optional[Path] = None,
    backup_root: Optional[Path] = None,
) -> Dict[str, Any]:
    targets = select_targets(target_names=target_names, home_dir=home_dir)
    selected_skills, is_full_skill_sync = _resolve_requested_skills(repo_root, skill_names)
    source_commit = get_source_commit(repo_root)
    b_root = (backup_root or default_backup_root(home_dir=home_dir)).expanduser().resolve()
    session_backup_ref: List[Optional[Path]] = [None]

    target_reports: List[Dict[str, Any]] = []
    all_conflicts: List[Dict[str, Any]] = []

    for target in targets:
        manifest = read_json(target.manifest_path) or {
            "version": 1,
            "source_repo": str(repo_root),
            "source_commit": source_commit,
            "updated_at": utc_iso(),
            "rule": None,
            "skills": {},
        }
        recorded_rule = manifest.get("rule") or {}
        recorded_skills: Dict[str, Any] = dict(manifest.get("skills") or {})

        actions: List[Dict[str, Any]] = []
        new_manifest_skills = dict(recorded_skills)
        new_manifest_rule = dict(recorded_rule) if recorded_rule else None

        # 1. Rule sync
        rule_payload, expected_rule_digest = _expected_rule_payload(repo_root, target)
        current_rule_digest = _current_rule_digest(target)
        recorded_rule_digest = recorded_rule.get("digest")
        rule_state = classify_state(expected_rule_digest, current_rule_digest, recorded_rule_digest)

        rule_action: Dict[str, Any] = {
            "kind": "rule",
            "name": target.rule_relpath,
            "mode": target.rule_mode,
            "path": str(target.rule_path),
            "action": rule_state,
        }

        if rule_state == "LOCAL_CONFLICT" and not force:
            rule_action["blocked"] = True
            all_conflicts.append({"target": target.name, **rule_action})
        elif rule_state != "UNCHANGED" or not recorded_rule:
            if not dry_run:
                if rule_state in {"LOCAL_CONFLICT", "TAKEOVER_BACKUP"} and target.rule_path.exists():
                    bdir = _ensure_backup_dir(b_root, session_backup_ref)
                    bpath = backup_entry(target.rule_path, bdir, f"{target.name}/{target.rule_relpath}")
                    rule_action["backup"] = str(bpath)
                target.rule_path.parent.mkdir(parents=True, exist_ok=True)
                if target.rule_mode == "scoped_file":
                    target.rule_path.write_text(rule_payload, encoding="utf-8")
                else:
                    existing_text = (
                        target.rule_path.read_text(encoding="utf-8")
                        if target.rule_path.is_file()
                        else None
                    )
                    updated_text = upsert_managed_block(existing_text, rule_payload)
                    target.rule_path.write_text(updated_text, encoding="utf-8")
                new_manifest_rule = {
                    "relpath": target.rule_relpath,
                    "mode": target.rule_mode,
                    "digest": expected_rule_digest,
                }
            elif rule_state in {"LOCAL_CONFLICT", "TAKEOVER_BACKUP"}:
                rule_action["would_backup"] = True
        actions.append(rule_action)

        # 2. Skills sync
        for skill_name in selected_skills:
            src_skill_dir = repo_root / "skills" / skill_name
            dst_skill_dir = target.skills_dir / skill_name
            src_hashes = hash_tree(src_skill_dir)
            expected_digest = tree_digest(src_hashes)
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
                all_conflicts.append({"target": target.name, **item_action})
            elif state != "UNCHANGED" or skill_name not in recorded_skills:
                if not dry_run:
                    if state in {"LOCAL_CONFLICT", "TAKEOVER_BACKUP"} and (
                        dst_skill_dir.exists() or dst_skill_dir.is_symlink()
                    ):
                        bdir = _ensure_backup_dir(b_root, session_backup_ref)
                        bpath = backup_entry(dst_skill_dir, bdir, f"{target.name}/skills/{skill_name}")
                        item_action["backup"] = str(bpath)
                    if state != "UNCHANGED":
                        copied_hashes = copy_tree_clean(src_skill_dir, dst_skill_dir)
                    else:
                        copied_hashes = hash_tree(dst_skill_dir)
                    new_manifest_skills[skill_name] = {
                        "digest": tree_digest(copied_hashes),
                        "files": copied_hashes,
                    }
                elif state in {"LOCAL_CONFLICT", "TAKEOVER_BACKUP"}:
                    item_action["would_backup"] = True
            actions.append(item_action)

        # 3. Prune deleted upstream skills only on full sync
        if is_full_skill_sync:
            for managed_skill in sorted(list(recorded_skills)):
                if managed_skill in selected_skills:
                    continue
                dst_skill_dir = target.skills_dir / managed_skill
                current_digest = _current_skill_digest(dst_skill_dir)
                recorded_digest = (recorded_skills.get(managed_skill) or {}).get("digest")
                prune_action: Dict[str, Any] = {
                    "kind": "skill",
                    "name": managed_skill,
                    "path": str(dst_skill_dir),
                    "action": "PRUNE",
                }
                if current_digest is not None and recorded_digest and current_digest != recorded_digest and not force:
                    prune_action["action"] = "LOCAL_CONFLICT"
                    prune_action["blocked"] = True
                    all_conflicts.append({"target": target.name, **prune_action})
                else:
                    if not dry_run:
                        if dst_skill_dir.exists() or dst_skill_dir.is_symlink():
                            if current_digest != recorded_digest:
                                bdir = _ensure_backup_dir(b_root, session_backup_ref)
                                bpath = backup_entry(
                                    dst_skill_dir, bdir, f"{target.name}/skills/{managed_skill}"
                                )
                                prune_action["backup"] = str(bpath)
                            if dst_skill_dir.is_dir() and not dst_skill_dir.is_symlink():
                                shutil.rmtree(dst_skill_dir)
                            else:
                                dst_skill_dir.unlink()
                        new_manifest_skills.pop(managed_skill, None)
                actions.append(prune_action)

        if not dry_run:
            updated_manifest = {
                "version": 1,
                "source_repo": str(repo_root),
                "source_commit": source_commit,
                "updated_at": utc_iso(),
                "rule": new_manifest_rule,
                "skills": new_manifest_skills,
            }
            write_json(target.manifest_path, updated_manifest)

        target_reports.append(
            {
                "target": target.name,
                "root_dir": str(target.root_dir),
                "manifest_path": str(target.manifest_path),
                "actions": actions,
            }
        )

    return {
        "ok": len(all_conflicts) == 0,
        "command": "sync",
        "dry_run": dry_run,
        "force": force,
        "source_repo": str(repo_root),
        "source_commit": source_commit,
        "backup_dir": str(session_backup_ref[0]) if session_backup_ref[0] else None,
        "targets": target_reports,
        "conflicts": all_conflicts,
    }


def _status_label(state: str) -> str:
    mapping = {
        "CREATE": "not-installed",
        "UNCHANGED": "up-to-date",
        "UPGRADE": "outdated",
        "LOCAL_CONFLICT": "locally-modified",
        "TAKEOVER_BACKUP": "unmanaged-existing",
    }
    return mapping.get(state, state.lower())


def diff_global(
    repo_root: Path,
    *,
    target_names: Optional[List[str]] = None,
    home_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    targets = select_targets(target_names=target_names, home_dir=home_dir)
    available_skills = discover_skills(repo_root)
    source_commit = get_source_commit(repo_root)
    reports: List[Dict[str, Any]] = []

    for target in targets:
        manifest = read_json(target.manifest_path) or {}
        recorded_rule = manifest.get("rule") or {}
        recorded_skills = manifest.get("skills") or {}

        _, expected_rule_digest = _expected_rule_payload(repo_root, target)
        current_rule_digest = _current_rule_digest(target)
        rule_state = classify_state(expected_rule_digest, current_rule_digest, recorded_rule.get("digest"))

        skills_diff: List[Dict[str, Any]] = []
        for skill_name in available_skills:
            src_skill_dir = repo_root / "skills" / skill_name
            dst_skill_dir = target.skills_dir / skill_name
            expected_digest = tree_digest(hash_tree(src_skill_dir))
            current_digest = _current_skill_digest(dst_skill_dir)
            recorded_digest = (recorded_skills.get(skill_name) or {}).get("digest")
            state = classify_state(expected_digest, current_digest, recorded_digest)
            skills_diff.append(
                {
                    "name": skill_name,
                    "status": _status_label(state),
                    "path": str(dst_skill_dir),
                }
            )

        for orphan in sorted(set(recorded_skills) - set(available_skills)):
            skills_diff.append(
                {
                    "name": orphan,
                    "status": "removed-upstream",
                    "path": str(target.skills_dir / orphan),
                }
            )

        reports.append(
            {
                "target": target.name,
                "root_dir": str(target.root_dir),
                "installed_commit": manifest.get("source_commit"),
                "rule": {
                    "name": target.rule_relpath,
                    "mode": target.rule_mode,
                    "status": _status_label(rule_state),
                    "path": str(target.rule_path),
                },
                "skills": skills_diff,
            }
        )

    return {
        "ok": True,
        "command": "diff",
        "source_repo": str(repo_root),
        "source_commit": source_commit,
        "targets": reports,
    }


def remove_global(
    repo_root: Path,
    *,
    target_names: Optional[List[str]] = None,
    dry_run: bool = False,
    force: bool = False,
    home_dir: Optional[Path] = None,
    backup_root: Optional[Path] = None,
) -> Dict[str, Any]:
    targets = select_targets(target_names=target_names, home_dir=home_dir)
    b_root = (backup_root or default_backup_root(home_dir=home_dir)).expanduser().resolve()
    session_backup_ref: List[Optional[Path]] = [None]

    target_reports: List[Dict[str, Any]] = []
    all_conflicts: List[Dict[str, Any]] = []

    for target in targets:
        manifest = read_json(target.manifest_path)
        actions: List[Dict[str, Any]] = []
        if not manifest:
            target_reports.append(
                {
                    "target": target.name,
                    "root_dir": str(target.root_dir),
                    "actions": [],
                    "note": "No aglab manifest found; nothing removed.",
                }
            )
            continue

        remaining_rule = manifest.get("rule")
        remaining_skills: Dict[str, Any] = dict(manifest.get("skills") or {})

        # 1. Remove managed rule
        recorded_rule = manifest.get("rule")
        if recorded_rule:
            current_rule_digest = _current_rule_digest(target)
            recorded_digest = recorded_rule.get("digest")
            rule_action: Dict[str, Any] = {
                "kind": "rule",
                "name": target.rule_relpath,
                "mode": target.rule_mode,
                "path": str(target.rule_path),
                "action": "REMOVE",
            }
            if current_rule_digest is None:
                rule_action["action"] = "ALREADY_ABSENT"
                if not dry_run:
                    remaining_rule = None
            elif recorded_digest and current_rule_digest != recorded_digest and not force:
                rule_action["action"] = "LOCAL_CONFLICT"
                rule_action["blocked"] = True
                all_conflicts.append({"target": target.name, **rule_action})
            else:
                if not dry_run:
                    if recorded_digest and current_rule_digest != recorded_digest and target.rule_path.exists():
                        bdir = _ensure_backup_dir(b_root, session_backup_ref)
                        bpath = backup_entry(target.rule_path, bdir, f"{target.name}/{target.rule_relpath}")
                        rule_action["backup"] = str(bpath)
                    if target.rule_mode == "scoped_file":
                        if target.rule_path.exists():
                            target.rule_path.unlink()
                    else:
                        if target.rule_path.is_file():
                            text = target.rule_path.read_text(encoding="utf-8")
                            stripped = remove_managed_block(text)
                            if stripped is None:
                                target.rule_path.unlink()
                            else:
                                target.rule_path.write_text(stripped, encoding="utf-8")
                    remaining_rule = None
            actions.append(rule_action)

        # 2. Remove managed skills
        for skill_name in sorted(list(remaining_skills)):
            dst_skill_dir = target.skills_dir / skill_name
            current_digest = _current_skill_digest(dst_skill_dir)
            recorded_digest = (remaining_skills.get(skill_name) or {}).get("digest")
            item_action: Dict[str, Any] = {
                "kind": "skill",
                "name": skill_name,
                "path": str(dst_skill_dir),
                "action": "REMOVE",
            }
            if current_digest is None:
                item_action["action"] = "ALREADY_ABSENT"
                if not dry_run:
                    remaining_skills.pop(skill_name, None)
            elif recorded_digest and current_digest != recorded_digest and not force:
                item_action["action"] = "LOCAL_CONFLICT"
                item_action["blocked"] = True
                all_conflicts.append({"target": target.name, **item_action})
            else:
                if not dry_run:
                    if recorded_digest and current_digest != recorded_digest:
                        bdir = _ensure_backup_dir(b_root, session_backup_ref)
                        bpath = backup_entry(dst_skill_dir, bdir, f"{target.name}/skills/{skill_name}")
                        item_action["backup"] = str(bpath)
                    if dst_skill_dir.is_dir() and not dst_skill_dir.is_symlink():
                        shutil.rmtree(dst_skill_dir)
                    elif dst_skill_dir.exists() or dst_skill_dir.is_symlink():
                        dst_skill_dir.unlink()
                    remaining_skills.pop(skill_name, None)
            actions.append(item_action)

        if not dry_run:
            if not remaining_rule and not remaining_skills:
                if target.manifest_path.exists():
                    target.manifest_path.unlink()
            else:
                manifest["rule"] = remaining_rule
                manifest["skills"] = remaining_skills
                manifest["updated_at"] = utc_iso()
                write_json(target.manifest_path, manifest)

        target_reports.append(
            {
                "target": target.name,
                "root_dir": str(target.root_dir),
                "actions": actions,
            }
        )

    return {
        "ok": len(all_conflicts) == 0,
        "command": "remove",
        "dry_run": dry_run,
        "force": force,
        "backup_dir": str(session_backup_ref[0]) if session_backup_ref[0] else None,
        "targets": target_reports,
        "conflicts": all_conflicts,
    }
