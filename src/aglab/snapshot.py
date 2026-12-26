"""Snapshot copy engine: SHA-256 digests, Managed Blocks, conflict checks, backups."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
from typing import Any, Dict, Optional

MANAGED_BEGIN = "<!-- aglab:begin -->"
MANAGED_END = "<!-- aglab:end -->"
IGNORED_NAMES = {"__pycache__", ".DS_Store"}
IGNORED_SUFFIXES = {".pyc", ".pyo"}


def utc_timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")


def utc_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


def hash_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def _is_ignored(path: Path) -> bool:
    if path.name in IGNORED_NAMES:
        return True
    if path.suffix in IGNORED_SUFFIXES:
        return True
    return False


def hash_tree(root: Path) -> Dict[str, str]:
    """Return sorted relative POSIX path -> SHA-256 digest for all files under root."""
    if not root.is_dir():
        return {}
    digests: Dict[str, str] = {}
    for item in sorted(root.rglob("*")):
        if any(_is_ignored(part_path) for part_path in item.parents if part_path != root and root in part_path.parents):
            continue
        if _is_ignored(item):
            continue
        if item.is_file():
            rel = item.relative_to(root).as_posix()
            digests[rel] = hash_file(item)
    return digests


def tree_digest(file_hashes: Dict[str, str]) -> str:
    payload = "\n".join(f"{rel}:{digest}" for rel, digest in sorted(file_hashes.items()))
    return sha256_text(payload)


def copy_tree_clean(src_dir: Path, dst_dir: Path) -> Dict[str, str]:
    """Replace dst_dir with a clean snapshot copy of src_dir and return file hashes."""
    if dst_dir.exists() or dst_dir.is_symlink():
        if dst_dir.is_dir() and not dst_dir.is_symlink():
            shutil.rmtree(dst_dir)
        else:
            dst_dir.unlink()
    dst_dir.parent.mkdir(parents=True, exist_ok=True)
    for item in sorted(src_dir.rglob("*")):
        if _is_ignored(item):
            continue
        rel = item.relative_to(src_dir)
        if any(part in IGNORED_NAMES for part in rel.parts):
            continue
        target = dst_dir / rel
        if item.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        elif item.is_file():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, target)
    return hash_tree(dst_dir)


def backup_entry(src: Path, session_backup_dir: Path, rel_label: str) -> Path:
    """Copy a file or directory to session_backup_dir / rel_label."""
    dest = session_backup_dir / rel_label
    dest.parent.mkdir(parents=True, exist_ok=True)
    if src.is_dir() and not src.is_symlink():
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(src, dest, symlinks=True)
    else:
        shutil.copy2(src, dest, follow_symlinks=False)
    return dest


def normalize_block_body(body: str) -> str:
    return body.strip("\n") + "\n"


def extract_managed_block(content: str) -> Optional[str]:
    """Extract normalized interior of the Managed Block, or None if absent."""
    begin_idx = content.find(MANAGED_BEGIN)
    end_idx = content.find(MANAGED_END)
    if begin_idx == -1 and end_idx == -1:
        return None
    if begin_idx == -1 or end_idx == -1 or end_idx < begin_idx:
        raise ValueError("Malformed aglab Managed Block markers in rule file.")
    start = begin_idx + len(MANAGED_BEGIN)
    interior = content[start:end_idx]
    return normalize_block_body(interior)


def upsert_managed_block(existing: Optional[str], block_body: str) -> str:
    """Insert or replace ONLY the Managed Block, preserving all external text."""
    body = normalize_block_body(block_body)
    rendered_block = f"{MANAGED_BEGIN}\n{body}{MANAGED_END}"

    if not existing:
        return rendered_block + "\n"

    begin_idx = existing.find(MANAGED_BEGIN)
    end_idx = existing.find(MANAGED_END)
    if begin_idx == -1 and end_idx == -1:
        sep = "\n\n" if existing.endswith("\n") else "\n\n"
        prefix = existing.rstrip("\n")
        if not prefix:
            return rendered_block + "\n"
        return prefix + sep + rendered_block + "\n"

    if begin_idx == -1 or end_idx == -1 or end_idx < begin_idx:
        raise ValueError("Malformed aglab Managed Block markers in rule file.")

    before = existing[:begin_idx]
    after = existing[end_idx + len(MANAGED_END) :]
    result = before + rendered_block + after
    if not result.endswith("\n"):
        result += "\n"
    return result


def remove_managed_block(existing: str) -> Optional[str]:
    """Remove ONLY the Managed Block; return remaining text or None if empty."""
    begin_idx = existing.find(MANAGED_BEGIN)
    end_idx = existing.find(MANAGED_END)
    if begin_idx == -1 and end_idx == -1:
        return existing
    if begin_idx == -1 or end_idx == -1 or end_idx < begin_idx:
        raise ValueError("Malformed aglab Managed Block markers in rule file.")

    before = existing[:begin_idx].rstrip("\n")
    after = existing[end_idx + len(MANAGED_END) :].lstrip("\n")
    if before and after:
        return before + "\n\n" + after
    if before:
        return before + "\n"
    if after:
        return after if after.endswith("\n") else after + "\n"
    return None


def classify_state(
    expected_digest: str,
    current_digest: Optional[str],
    recorded_digest: Optional[str],
) -> str:
    """Three-way snapshot classification for sync/upgrade safety.

    Returns one of:
      - CREATE: destination does not exist yet
      - UNCHANGED: destination matches upstream exactly
      - UPGRADE: managed destination is clean (matches manifest) and upstream changed
      - LOCAL_CONFLICT: managed destination was edited locally outside source repo
      - TAKEOVER_BACKUP: unmanaged pre-existing destination differs from upstream
    """
    if current_digest is None:
        return "CREATE"
    if current_digest == expected_digest:
        return "UNCHANGED"
    if recorded_digest is None:
        return "TAKEOVER_BACKUP"
    if current_digest == recorded_digest:
        return "UPGRADE"
    return "LOCAL_CONFLICT"


def read_json(path: Path) -> Optional[Dict[str, Any]]:
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
