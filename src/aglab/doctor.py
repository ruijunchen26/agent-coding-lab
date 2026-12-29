"""Repository hygiene and deployment health checker (`aglab doctor`)."""

from __future__ import annotations

from pathlib import Path
import re
from typing import Any, Dict, List, Optional, Tuple

from .config import discover_skills, select_targets
from .snapshot import read_json
from .sync import diff_global

MAX_GLOBAL_RULE_LINES = 80
MAX_GLOBAL_RULE_BYTES = 8192
WARN_SKILL_LINES = 250
VALID_INVOCATIONS = {"user", "model"}
BANNED_STRINGS = [
    "/setup-matt-pocock-skills",
]

MD_LINK_RE = re.compile(r"(?<!!)\[[^\]]+\]\(([^)]+)\)")
ROUTING_ROW_RE = re.compile(r"^\|\s*[^|]+\|\s*`([a-z0-9-]+)`\s*\|\s*`(user|model)`\s*\|$", re.MULTILINE)


def parse_frontmatter(text: str) -> Tuple[Optional[Dict[str, Any]], str]:
    """Minimal zero-dependency parser for SKILL.md YAML frontmatter."""
    if not text.startswith("---\n"):
        return None, text
    end_idx = text.find("\n---\n", 4)
    if end_idx == -1:
        return None, text
    raw_yaml = text[4:end_idx]
    body = text[end_idx + 5 :]

    data: Dict[str, Any] = {}
    lines = raw_yaml.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        if not line.startswith(" ") and ":" in line:
            key, val = line.split(":", 1)
            key = key.strip()
            val = val.strip()
            if val in {">-", ">", "|", "|-"}:
                block_lines: List[str] = []
                i += 1
                while i < len(lines) and (lines[i].startswith("  ") or not lines[i].strip()):
                    block_lines.append(lines[i].strip())
                    i += 1
                data[key] = " ".join(part for part in block_lines if part).strip()
                continue
            elif val == "":
                nested: Dict[str, Any] = {}
                i += 1
                while i < len(lines) and (lines[i].startswith("  ") or not lines[i].strip()):
                    subline = lines[i]
                    if subline.startswith("  ") and not subline.startswith("    ") and ":" in subline:
                        skey, sval = subline.strip().split(":", 1)
                        nested[skey.strip()] = sval.strip().strip('"').strip("'")
                    i += 1
                data[key] = nested
                continue
            else:
                data[key] = val.strip('"').strip("'")
        i += 1
    return data, body


def _strip_code_fences(markdown_text: str) -> str:
    lines: List[str] = []
    in_fence = False
    for line in markdown_text.splitlines():
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence:
            lines.append(line)
    return "\n".join(lines)


def run_doctor(
    repo_root: Path,
    *,
    target_names: Optional[List[str]] = None,
    home_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    errors: List[Dict[str, str]] = []
    warnings: List[Dict[str, str]] = []
    checks: List[Dict[str, Any]] = []

    # 1. Global rule budget & conflict precedence clause
    rule_path = repo_root / "rules" / "AGENTS.md"
    if not rule_path.is_file():
        errors.append({"check": "rules_budget", "message": f"Missing {rule_path}"})
    else:
        rule_bytes = rule_path.read_bytes()
        rule_text = rule_bytes.decode("utf-8")
        line_count = len(rule_text.splitlines())
        byte_count = len(rule_bytes)
        ok_lines = line_count <= MAX_GLOBAL_RULE_LINES
        ok_bytes = byte_count <= MAX_GLOBAL_RULE_BYTES
        has_precedence = "冲突裁决：" in rule_text

        checks.append(
            {
                "check": "rules_budget",
                "lines": line_count,
                "max_lines": MAX_GLOBAL_RULE_LINES,
                "bytes": byte_count,
                "max_bytes": MAX_GLOBAL_RULE_BYTES,
                "has_conflict_precedence": has_precedence,
            }
        )
        if not ok_lines:
            errors.append(
                {
                    "check": "rules_budget",
                    "message": f"rules/AGENTS.md has {line_count} lines (max {MAX_GLOBAL_RULE_LINES}).",
                }
            )
        if not ok_bytes:
            errors.append(
                {
                    "check": "rules_budget",
                    "message": f"rules/AGENTS.md is {byte_count} bytes (max {MAX_GLOBAL_RULE_BYTES}).",
                }
            )
        if not has_precedence:
            errors.append(
                {
                    "check": "rules_budget",
                    "message": "rules/AGENTS.md must contain explicit conflict precedence clause ('冲突裁决：').",
                }
            )

    # 2. Skills frontmatter, invocation tier, relative links, length warnings, banned strings
    skill_names = discover_skills(repo_root)
    invocations: Dict[str, str] = {}
    skill_bodies: Dict[str, str] = {}

    for skill_name in skill_names:
        skill_dir = repo_root / "skills" / skill_name
        skill_md = skill_dir / "SKILL.md"
        raw = skill_md.read_text(encoding="utf-8")
        line_count = len(raw.splitlines())
        fm, body = parse_frontmatter(raw)
        skill_bodies[skill_name] = body

        if fm is None:
            errors.append(
                {
                    "check": "skill_frontmatter",
                    "message": f"skills/{skill_name}/SKILL.md is missing YAML frontmatter.",
                }
            )
            continue

        fm_name = fm.get("name")
        fm_desc = fm.get("description")
        meta = fm.get("metadata") if isinstance(fm.get("metadata"), dict) else {}
        invocation = meta.get("invocation")

        if fm_name != skill_name:
            errors.append(
                {
                    "check": "skill_frontmatter",
                    "message": f"skills/{skill_name}/SKILL.md frontmatter name '{fm_name}' does not match directory '{skill_name}'.",
                }
            )
        if not fm_desc:
            errors.append(
                {
                    "check": "skill_frontmatter",
                    "message": f"skills/{skill_name}/SKILL.md is missing non-empty description.",
                }
            )
        if invocation not in VALID_INVOCATIONS:
            errors.append(
                {
                    "check": "skill_invocation",
                    "message": f"skills/{skill_name}/SKILL.md must declare metadata.invocation as 'user' or 'model' (got {invocation!r}).",
                }
            )
        else:
            invocations[skill_name] = invocation

        if line_count > WARN_SKILL_LINES:
            warnings.append(
                {
                    "check": "skill_length",
                    "message": f"skills/{skill_name}/SKILL.md has {line_count} lines (> {WARN_SKILL_LINES}); consider offloading details to references/.",
                }
            )

        # Relative markdown links
        clean_body = _strip_code_fences(body)
        for match in MD_LINK_RE.finditer(clean_body):
            target_link = match.group(1).strip()
            if (
                not target_link
                or target_link.startswith(("http://", "https://", "mailto:", "#", "<", "file://"))
            ):
                continue
            link_path_part = target_link.split("#", 1)[0]
            if not link_path_part:
                continue
            resolved = (skill_dir / link_path_part).resolve()
            if not resolved.exists():
                errors.append(
                    {
                        "check": "markdown_links",
                        "message": f"Broken relative link '{target_link}' in skills/{skill_name}/SKILL.md.",
                    }
                )

        # Banned leftover strings
        for banned in BANNED_STRINGS:
            if banned in raw:
                errors.append(
                    {
                        "check": "stale_references",
                        "message": f"Found banned stale reference '{banned}' in skills/{skill_name}/SKILL.md.",
                    }
                )

    # Also check rules/AGENTS.md for banned strings
    if rule_path.is_file():
        rule_raw = rule_path.read_text(encoding="utf-8")
        for banned in BANNED_STRINGS:
            if banned in rule_raw:
                errors.append(
                    {
                        "check": "stale_references",
                        "message": f"Found banned stale reference '{banned}' in rules/AGENTS.md.",
                    }
                )

    # 3. Forbid user -> user skill invocation nesting
    user_skills = sorted(name for name, inv in invocations.items() if inv == "user")
    for src_skill in user_skills:
        body_no_code = _strip_code_fences(skill_bodies.get(src_skill, ""))
        for other_user_skill in user_skills:
            if other_user_skill == src_skill:
                continue
            pattern = re.compile(
                rf"(?:invoke|call|run|execute|trigger|use(?:\s+the)?)\s+[`'\"]?{re.escape(other_user_skill)}[`'\"]?",
                re.IGNORECASE,
            )
            if pattern.search(body_no_code):
                errors.append(
                    {
                        "check": "invocation_nesting",
                        "message": f"User skill '{src_skill}' instructs invoking user skill '{other_user_skill}' (user -> user nesting is forbidden).",
                    }
                )

    # 3b. Validate routing table in rules/AGENTS.md against discovered skills
    if rule_path.is_file():
        rule_raw = rule_path.read_text(encoding="utf-8")
        routed_entries = ROUTING_ROW_RE.findall(rule_raw)
        routed_map = {name: tier for name, tier in routed_entries}
        for routed_name, routed_tier in routed_entries:
            if routed_name not in invocations:
                errors.append(
                    {
                        "check": "routing_table",
                        "message": f"rules/AGENTS.md routes to skill '{routed_name}', which does not exist in skills/.",
                    }
                )
            elif invocations[routed_name] != routed_tier:
                errors.append(
                    {
                        "check": "routing_table",
                        "message": f"rules/AGENTS.md lists '{routed_name}' as '{routed_tier}', but SKILL.md declares '{invocations[routed_name]}'.",
                    }
                )
        if routed_entries:
            for existing_skill in skill_names:
                if existing_skill not in routed_map and not existing_skill.startswith("lang-"):
                    warnings.append(
                        {
                            "check": "routing_table",
                            "message": f"Skill '{existing_skill}' exists in skills/ but is not listed in rules/AGENTS.md routing table.",
                        }
                    )

    checks.append(
        {
            "check": "skills_inventory",
            "count": len(skill_names),
            "user_skills": user_skills,
            "model_skills": sorted(name for name, inv in invocations.items() if inv == "model"),
        }
    )

    # 4. Synced targets drift check (informational warnings only if manifest exists)
    targets = select_targets(target_names=target_names, home_dir=home_dir)
    synced_targets = [t.name for t in targets if read_json(t.manifest_path) is not None]
    target_drift: List[Dict[str, Any]] = []
    if synced_targets:
        diff_res = diff_global(repo_root, target_names=synced_targets, home_dir=home_dir)
        for trep in diff_res["targets"]:
            rule_status = trep["rule"]["status"]
            if rule_status != "up-to-date":
                warnings.append(
                    {
                        "check": "target_drift",
                        "message": f"[{trep['target']}] rule {trep['rule']['name']} is {rule_status}.",
                    }
                )
            for srep in trep["skills"]:
                if srep["status"] != "up-to-date":
                    warnings.append(
                        {
                            "check": "target_drift",
                            "message": f"[{trep['target']}] skill {srep['name']} is {srep['status']}.",
                        }
                    )
            target_drift.append(trep)

    checks.append({"check": "synced_targets", "targets": target_drift})

    return {
        "ok": len(errors) == 0,
        "command": "doctor",
        "repo_root": str(repo_root),
        "errors": errors,
        "warnings": warnings,
        "checks": checks,
    }
