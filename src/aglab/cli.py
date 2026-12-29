"""CLI entrypoint for `aglab` (all subcommands support `--json`)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any, Dict, List, Optional

from . import __version__
from .config import resolve_repo_root
from .doctor import run_doctor
from .project import diff_project, init_project, upgrade_project
from .sync import diff_global, remove_global, sync_global


def _parse_csv(raw: Optional[str]) -> Optional[List[str]]:
    if not raw:
        return None
    items = [part.strip() for part in raw.split(",") if part.strip()]
    return items or None


def _print_human(result: Dict[str, Any]) -> None:
    cmd = result.get("command")
    if cmd in {"sync", "remove"}:
        mode = "DRY-RUN" if result.get("dry_run") else "APPLIED"
        print(f"[aglab {cmd}] {mode} (commit={result.get('source_commit', '-')})")
        if result.get("backup_dir"):
            print(f"  backup: {result['backup_dir']}")
        for trep in result.get("targets", []):
            print(f"\nTarget: {trep['target']} ({trep['root_dir']})")
            if trep.get("note"):
                print(f"  {trep['note']}")
            for act in trep.get("actions", []):
                flag = " [BLOCKED]" if act.get("blocked") else ""
                bnote = " (would backup)" if act.get("would_backup") else ""
                if act.get("backup"):
                    bnote = f" (backup: {act['backup']})"
                print(f"  {act['action']:16s} {act['kind']:5s} {act['name']}{flag}{bnote}")
        if result.get("conflicts"):
            print(f"\nConflicts ({len(result['conflicts'])}): re-run with --force to back up and overwrite.")
        return

    if cmd == "diff":
        print(f"[aglab diff] source_commit={result.get('source_commit')}")
        for trep in result.get("targets", []):
            print(
                f"\nTarget: {trep['target']} ({trep['root_dir']}) "
                f"[installed_commit={trep.get('installed_commit') or 'none'}]"
            )
            rule = trep["rule"]
            print(f"  {rule['status']:18s} rule  {rule['name']} ({rule['mode']})")
            for srep in trep["skills"]:
                print(f"  {srep['status']:18s} skill {srep['name']}")
        return

    if cmd == "init":
        mode = "DRY-RUN" if result.get("dry_run") else "APPLIED"
        print(f"[aglab init] {mode} -> {result['project_dir']}")
        if result.get("detected_languages"):
            print(f"  languages: {', '.join(result['detected_languages'])}")
        for t in result.get("templates", []):
            print(f"  {t['action']:16s} template {t['relpath']}")
        for s in result.get("skills", []):
            flag = " [BLOCKED]" if s.get("blocked") else ""
            print(f"  {s['action']:16s} skill    {s['name']}{flag}")
        if result.get("lockfile"):
            print(f"  lockfile: {result['lockfile']}")
        if result.get("recommendations"):
            print("\nRecommendations:")
            for rec in result["recommendations"]:
                print(f"  - [{rec['kind']}:{rec['missing']}] {rec['message']}")
        return

    if cmd == "project diff":
        print(f"[aglab project diff] {result['project_dir']}")
        if not result.get("pinned"):
            print("  No project-pinned skills (.agents/aglab.lock.json not found).")
        else:
            print(
                f"  locked_commit={result.get('locked_commit')} "
                f"source_commit={result.get('source_commit')}"
            )
            for s in result.get("skills", []):
                print(f"  {s['status']:18s} {s['name']}")
        if result.get("available_unpinned"):
            print(f"  unpinned available: {', '.join(result['available_unpinned'])}")
        return

    if cmd == "project upgrade":
        mode = "DRY-RUN" if result.get("dry_run") else "APPLIED"
        print(f"[aglab project upgrade] {mode} -> {result['project_dir']}")
        if result.get("backup_dir"):
            print(f"  backup: {result['backup_dir']}")
        for act in result.get("actions", []):
            flag = " [BLOCKED]" if act.get("blocked") else ""
            print(f"  {act['action']:16s} skill {act['name']}{flag}")
        if result.get("conflicts"):
            print(f"\nConflicts ({len(result['conflicts'])}): re-run with --force to back up and overwrite.")
        return

    if cmd == "doctor":
        status = "OK" if result.get("ok") else "FAILED"
        print(f"[aglab doctor] {status} ({result['repo_root']})")
        for chk in result.get("checks", []):
            if chk["check"] == "rules_budget":
                print(
                    f"  rules/AGENTS.md: {chk['lines']}/{chk['max_lines']} lines, "
                    f"{chk['bytes']}/{chk['max_bytes']} bytes, "
                    f"conflict_precedence={chk['has_conflict_precedence']}"
                )
            elif chk["check"] == "skills_inventory":
                print(
                    f"  skills: {chk['count']} total "
                    f"(user={len(chk['user_skills'])}, model={len(chk['model_skills'])})"
                )
        for err in result.get("errors", []):
            print(f"  ERROR [{err['check']}]: {err['message']}")
        for warn in result.get("warnings", []):
            print(f"  WARN  [{warn['check']}]: {warn['message']}")
        return

    print(json.dumps(result, indent=2, ensure_ascii=False))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="aglab",
        description="Manage agent-coding-lab rules, skills, and isolated snapshot releases.",
    )
    parser.add_argument("--version", action="version", version=f"aglab {__version__}")
    parser.add_argument("--repo", type=Path, default=None, help="Override agent-coding-lab repo root.")
    parser.add_argument("--home", type=Path, default=None, help="Override user home directory.")

    sub = parser.add_subparsers(dest="subcommand", required=True)

    # sync
    p_sync = sub.add_parser("sync", help="Copy rules and skills to global tool targets.")
    p_sync.add_argument("--targets", type=str, default=None, help="Comma-separated targets (antigravity,claude,codex).")
    p_sync.add_argument("--skills", type=str, default=None, help="'all' or comma-separated skill names.")
    p_sync.add_argument("--dry-run", action="store_true", help="Preview changes without modifying files.")
    p_sync.add_argument("--force", action="store_true", help="Back up and overwrite locally modified managed files.")
    p_sync.add_argument("--json", action="store_true", help="Emit structured JSON output.")

    # diff
    p_diff = sub.add_parser("diff", help="Compare installed global targets against agent-coding-lab.")
    p_diff.add_argument("--targets", type=str, default=None, help="Comma-separated targets.")
    p_diff.add_argument("--json", action="store_true", help="Emit structured JSON output.")

    # remove
    p_rm = sub.add_parser("remove", help="Remove aglab-managed files from global targets.")
    p_rm.add_argument("--targets", type=str, default=None, help="Comma-separated targets.")
    p_rm.add_argument("--dry-run", action="store_true", help="Preview removals without modifying files.")
    p_rm.add_argument("--force", action="store_true", help="Back up and remove locally modified managed files.")
    p_rm.add_argument("--json", action="store_true", help="Emit structured JSON output.")

    # init
    p_init = sub.add_parser("init", help="Scaffold project docs and optionally pin isolated skill snapshots.")
    p_init.add_argument("project_dir", type=Path, help="Target project directory.")
    p_init.add_argument(
        "--skills",
        type=str,
        default="none",
        help="Skills to pin into .agents/skills/ ('none', 'all', or comma-separated names).",
    )
    p_init.add_argument(
        "--lang",
        type=str,
        default=None,
        help="Language pack(s) to pin into .agents/skills/ (e.g., 'python' pins 'lang-python').",
    )
    p_init.add_argument("--dry-run", action="store_true", help="Preview changes without writing.")
    p_init.add_argument("--force", action="store_true", help="Back up and overwrite conflicting existing files.")
    p_init.add_argument("--json", action="store_true", help="Emit structured JSON output.")

    # project (diff / upgrade)
    p_proj = sub.add_parser("project", help="Inspect or upgrade project-pinned skill snapshots.")
    p_proj_sub = p_proj.add_subparsers(dest="project_cmd", required=True)

    p_pdiff = p_proj_sub.add_parser("diff", help="Diff project-pinned skills against agent-coding-lab.")
    p_pdiff.add_argument("project_dir", type=Path, help="Target project directory.")
    p_pdiff.add_argument("--json", action="store_true", help="Emit structured JSON output.")

    p_pup = p_proj_sub.add_parser("upgrade", help="Upgrade project-pinned skills on demand.")
    p_pup.add_argument("project_dir", type=Path, help="Target project directory.")
    p_pup.add_argument("--skills", type=str, default=None, help="'all' or comma-separated skill names.")
    p_pup.add_argument("--dry-run", action="store_true", help="Preview upgrades without writing.")
    p_pup.add_argument("--force", action="store_true", help="Back up and overwrite locally modified skills.")
    p_pup.add_argument("--json", action="store_true", help="Emit structured JSON output.")

    # doctor
    p_doc = sub.add_parser("doctor", help="Validate rules budget, skill metadata, links, and sync health.")
    p_doc.add_argument("--targets", type=str, default=None, help="Comma-separated targets to inspect.")
    p_doc.add_argument("--json", action="store_true", help="Emit structured JSON output.")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    repo_root = resolve_repo_root(args.repo)
    home_dir = args.home

    try:
        if args.subcommand == "sync":
            result = sync_global(
                repo_root,
                target_names=_parse_csv(args.targets),
                skill_names=_parse_csv(args.skills),
                dry_run=args.dry_run,
                force=args.force,
                home_dir=home_dir,
            )
        elif args.subcommand == "diff":
            result = diff_global(
                repo_root,
                target_names=_parse_csv(args.targets),
                home_dir=home_dir,
            )
        elif args.subcommand == "remove":
            result = remove_global(
                repo_root,
                target_names=_parse_csv(args.targets),
                dry_run=args.dry_run,
                force=args.force,
                home_dir=home_dir,
            )
        elif args.subcommand == "init":
            result = init_project(
                repo_root,
                args.project_dir,
                skills_spec=args.skills,
                lang_spec=args.lang,
                dry_run=args.dry_run,
                force=args.force,
                home_dir=home_dir,
            )
        elif args.subcommand == "project":
            if args.project_cmd == "diff":
                result = diff_project(repo_root, args.project_dir)
            elif args.project_cmd == "upgrade":
                result = upgrade_project(
                    repo_root,
                    args.project_dir,
                    skill_names=_parse_csv(args.skills),
                    dry_run=args.dry_run,
                    force=args.force,
                    home_dir=home_dir,
                )
            else:
                parser.error(f"Unknown project command: {args.project_cmd}")
                return 2
        elif args.subcommand == "doctor":
            result = run_doctor(
                repo_root,
                target_names=_parse_csv(args.targets),
                home_dir=home_dir,
            )
        else:
            parser.error(f"Unknown command: {args.subcommand}")
            return 2
    except Exception as exc:
        err_payload = {"ok": False, "error": str(exc)}
        if getattr(args, "json", False):
            print(json.dumps(err_payload, indent=2, ensure_ascii=False))
        else:
            print(f"Error: {exc}", file=sys.stderr)
        return 1

    if getattr(args, "json", False):
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        _print_human(result)

    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
