#!/usr/bin/env python3
"""Coherence linter for PersonaOS vaults.

Walks the resolved vault, parses frontmatter, and reports six categories of
structural integrity findings: dangling links, orphans, stale active goals,
permission integrity, missing inverse edges, broken provenance.

Read-only — never writes to the vault. Installs itself as a git pre-commit
hook via --install-hook. See PERSONAOS.md §6 (v0.2 tooling) and
../schemas/_edges.md for the contract.

Stdlib only. Tested on Python 3.8+.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import stat
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

# ----------------------------------------------------------------------------
# Constants
# ----------------------------------------------------------------------------

ENTITY_DIRS = ("profile", "people", "goals", "projects", "questions", "metrics",
               "events", "notes", "permissions", "recaps", "orgs", "values")

ENTITY_ID_RE = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)+$")
WIKILINK_RE = re.compile(r"\[\[([^\]\|]+?)\]\]")

CHECKS = ("dangling", "orphans", "stale_goals", "permissions",
          "bidirectional", "provenance")

DEFAULT_SEVERITY: Dict[str, str] = {
    "dangling": "error",
    "permissions": "error",
    "orphans": "warn",
    "stale_goals": "warn",
    "bidirectional": "warn",
    "provenance": "skip",
}

DEFAULT_STALE_DAYS = 30

REFERENCE_FIELDS = ("links", "applies_to", "participants", "members")
PROVENANCE_FIELDS = ("derived_from",)        # flat list of ids


# ----------------------------------------------------------------------------
# YAML subset parser
# ----------------------------------------------------------------------------

class ParseError(Exception):
    pass


def parse_frontmatter(text: str) -> Optional[Dict[str, Any]]:
    """Return parsed frontmatter dict, or None if the file has no frontmatter.

    Raises ParseError on malformed frontmatter.
    """
    if not text.startswith("---"):
        return None
    # Strip first line ("---" optionally followed by content; but we expect bare ---)
    # find next "---" line
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return None
    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        raise ParseError("frontmatter not closed by --- line")
    body_lines = lines[1:end_idx]
    return _parse_yaml_block(body_lines)


def _parse_yaml_block(lines: List[str]) -> Dict[str, Any]:
    result: Dict[str, Any] = {}
    i = 0
    while i < len(lines):
        line = lines[i]
        # skip blank and comment lines
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        # top-level keys have no leading whitespace
        if line[:1] in (" ", "\t"):
            # orphan indented line at top level — skip silently
            i += 1
            continue
        if ":" not in line:
            i += 1
            continue
        key, _, rest = line.partition(":")
        key = key.strip()
        rest = rest.strip()
        if rest:
            result[key] = _parse_inline_value(rest)
            i += 1
        else:
            value, i = _parse_block(lines, i + 1)
            result[key] = value
    return result


def _parse_inline_value(rest: str) -> Any:
    if rest.startswith("[") and rest.endswith("]"):
        inner = rest[1:-1].strip()
        if not inner:
            return []
        return [_strip_quotes(s.strip()) for s in inner.split(",")]
    return _strip_quotes(rest)


def _strip_quotes(s: str) -> str:
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ("'", '"'):
        return s[1:-1]
    return s


def _parse_block(lines: List[str], start: int) -> Tuple[Any, int]:
    """Parse the indented block starting at lines[start]. Returns (value, next_i).

    Block forms supported:
      - List of scalars (each item begins with `- `)
      - List of single-key maps (`- key: value`)
      - List of multi-key maps (subsequent indented `key: value` lines)
      - Empty (next line is top-level or EOF) → returns None
    """
    items: List[Any] = []
    i = start
    while i < len(lines):
        line = lines[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        stripped = line.lstrip()
        indent = len(line) - len(stripped)
        if indent == 0:
            break
        if stripped.startswith("- "):
            item_text = stripped[2:].strip()
            if not item_text:
                # bare `-` with content on next lines: rare; treat as empty dict
                items.append({})
                i += 1
                continue
            if ":" in item_text and not item_text.startswith("[") \
                    and not _looks_like_url(item_text):
                k, _, v = item_text.partition(":")
                d = {k.strip(): _parse_inline_value(v.strip())} if v.strip() \
                    else {k.strip(): None}
                items.append(d)
            else:
                items.append(_strip_quotes(item_text))
            i += 1
        else:
            # continuation of previous map item — add another key
            if items and isinstance(items[-1], dict) and ":" in stripped:
                k, _, v = stripped.partition(":")
                items[-1][k.strip()] = _parse_inline_value(v.strip())
                i += 1
            else:
                # unrecognised indented line — skip
                i += 1
    return items, i


def _looks_like_url(s: str) -> bool:
    return s.startswith("http://") or s.startswith("https://")


# ----------------------------------------------------------------------------
# Vault path resolution
# ----------------------------------------------------------------------------

def product_dir() -> Path:
    """Resolve the product directory from this script's location.

    Script lives at <product>/.personaos/hooks/coherence.py.
    """
    return Path(__file__).resolve().parent.parent.parent


def read_dotenv(path: Path) -> Dict[str, str]:
    if not path.is_file():
        return {}
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            continue
        k, _, v = line.partition("=")
        k = k.strip()
        v = v.strip()
        if v.startswith(("'", '"')) and v.endswith(("'", '"')):
            v = v[1:-1]
        out[k] = v
    return out


def resolve_vault(arg_vault: Optional[str]) -> Path:
    """Per PERSONAOS.md §2 — env > .env > error."""
    if arg_vault:
        return _resolve_vault_path(arg_vault)
    env_val = os.environ.get("PERSONAOS_VAULT_PATH")
    if env_val:
        return _resolve_vault_path(env_val)
    dotenv = read_dotenv(product_dir() / ".env")
    if dotenv.get("PERSONAOS_VAULT_PATH"):
        return _resolve_vault_path(dotenv["PERSONAOS_VAULT_PATH"])
    raise SystemExit(
        "coherence: PERSONAOS_VAULT_PATH is not set in env or "
        f"{product_dir() / '.env'}; pass --vault explicitly."
    )


def _resolve_vault_path(value: str) -> Path:
    if value.startswith("~"):
        return Path(os.path.expanduser(value)).resolve()
    p = Path(value)
    if p.is_absolute():
        return p.resolve()
    return (product_dir() / p).resolve()


# ----------------------------------------------------------------------------
# Configuration
# ----------------------------------------------------------------------------

@dataclass
class Config:
    severity: Dict[str, str] = field(default_factory=lambda: dict(DEFAULT_SEVERITY))
    stale_days: int = DEFAULT_STALE_DAYS

    @classmethod
    def from_env_and_dotenv(cls) -> "Config":
        cfg = cls()
        merged: Dict[str, str] = {}
        merged.update(read_dotenv(product_dir() / ".env"))
        merged.update({k: v for k, v in os.environ.items() if k.startswith("LINT_")})
        env_keys = {
            "LINT_DANGLING": "dangling",
            "LINT_PERMISSIONS": "permissions",
            "LINT_ORPHANS": "orphans",
            "LINT_STALE_GOALS": "stale_goals",
            "LINT_BIDIRECTIONAL": "bidirectional",
            "LINT_PROVENANCE": "provenance",
        }
        for env_key, check in env_keys.items():
            raw = merged.get(env_key)
            if raw is None:
                continue
            raw = raw.strip().lower()
            if raw in ("error", "warn", "skip"):
                cfg.severity[check] = raw
        if merged.get("LINT_STALE_DAYS"):
            try:
                cfg.stale_days = int(merged["LINT_STALE_DAYS"])
            except ValueError:
                pass
        return cfg


# ----------------------------------------------------------------------------
# Entity walking
# ----------------------------------------------------------------------------

@dataclass
class Entity:
    id: str
    type: str
    path: Path
    relpath: str            # relative to vault
    mtime: float
    frontmatter: Dict[str, Any]
    body: str
    parse_error: Optional[str] = None


def walk_entities(vault: Path) -> List[Entity]:
    out: List[Entity] = []
    for sub in ENTITY_DIRS:
        d = vault / sub
        if not d.is_dir():
            continue
        for path in sorted(d.glob("*.md")):
            ent = _load_entity(vault, path)
            if ent is not None:
                out.append(ent)
    return out


def _load_entity(vault: Path, path: Path) -> Optional[Entity]:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return None
    relpath = str(path.relative_to(vault))
    mtime = path.stat().st_mtime
    fm: Dict[str, Any] = {}
    body = text
    parse_error = None
    try:
        parsed = parse_frontmatter(text)
        if parsed is None:
            # no frontmatter at all — treat as id-less
            return None
        fm = parsed
        # body is text after closing ---
        body = _body_after_frontmatter(text)
    except ParseError as e:
        parse_error = str(e)
    ent_id = (fm.get("id") if isinstance(fm.get("id"), str) else None) or path.stem
    ent_type = (fm.get("type") if isinstance(fm.get("type"), str) else None) \
        or _type_from_path(path)
    return Entity(id=ent_id, type=ent_type, path=path, relpath=relpath,
                  mtime=mtime, frontmatter=fm, body=body,
                  parse_error=parse_error)


def _body_after_frontmatter(text: str) -> str:
    if not text.startswith("---"):
        return text
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return text
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return "\n".join(lines[i + 1:])
    return text


def _type_from_path(path: Path) -> str:
    # fallback: derive type from parent directory
    parent = path.parent.name
    return {
        "profile": "profile", "people": "person", "goals": "goal",
        "projects": "project", "questions": "question", "metrics": "metric",
        "events": "event", "notes": "note", "permissions": "permission",
        "recaps": "recap", "orgs": "org", "values": "value",
    }.get(parent, "unknown")


# ----------------------------------------------------------------------------
# Index
# ----------------------------------------------------------------------------

@dataclass
class Index:
    by_id: Dict[str, Entity]
    referenced_by: Dict[str, List[Tuple[Entity, str, str]]]
    # referenced_by[target_id] = [(source_entity, channel, source_field), ...]
    # channel ∈ {"links", "edges:<type>", "body", "applies_to", "derived_from"}


def build_index(entities: List[Entity]) -> Index:
    by_id: Dict[str, Entity] = {}
    for ent in entities:
        if ent.id in by_id:
            # duplicate id — keep first; collision will surface as a finding via dangling/etc.
            continue
        by_id[ent.id] = ent
    referenced_by: Dict[str, List[Tuple[Entity, str, str]]] = {}
    for ent in entities:
        for target, channel, field_name in _refs_from(ent):
            referenced_by.setdefault(target, []).append((ent, channel, field_name))
    return Index(by_id=by_id, referenced_by=referenced_by)


def _refs_from(ent: Entity) -> Iterable[Tuple[str, str, str]]:
    fm = ent.frontmatter
    for fld in REFERENCE_FIELDS:
        for tgt in _list_of_ids(fm.get(fld)):
            yield tgt, fld, fld
    for fld in PROVENANCE_FIELDS:
        for tgt in _list_of_ids(fm.get(fld)):
            yield tgt, fld, fld
    edges = fm.get("edges")
    if isinstance(edges, list):
        for entry in edges:
            if isinstance(entry, dict):
                for etype, tgt in entry.items():
                    if isinstance(tgt, str) and ENTITY_ID_RE.match(tgt):
                        yield tgt, f"edges:{etype}", "edges"
    for m in WIKILINK_RE.finditer(ent.body):
        target = m.group(1).strip()
        if ENTITY_ID_RE.match(target):
            yield target, "body", "body"


def _list_of_ids(value: Any) -> List[str]:
    if not isinstance(value, list):
        return []
    out: List[str] = []
    for item in value:
        if isinstance(item, str) and ENTITY_ID_RE.match(item):
            out.append(item)
    return out


# ----------------------------------------------------------------------------
# Edge metadata
# ----------------------------------------------------------------------------

@dataclass
class EdgeMeta:
    inverse: Dict[str, str] = field(default_factory=dict)
    symmetric: Set[str] = field(default_factory=set)


def load_edge_metadata(product_dir_: Path) -> EdgeMeta:
    """Parse the 'Inverses and symmetry' table from _edges.md."""
    path = product_dir_ / ".personaos" / "schemas" / "_edges.md"
    meta = EdgeMeta()
    if not path.is_file():
        return meta
    in_table = False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## ") and "Inverses and symmetry" in line:
            in_table = True
            continue
        if in_table and line.startswith("## "):
            break
        if not in_table:
            continue
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 3:
            continue
        type_cell, inv_cell, sym_cell = cells[0], cells[1], cells[2]
        m = re.match(r"^`([a-z][a-z0-9_]*)`$", type_cell)
        if not m:
            continue
        etype = m.group(1)
        inv_match = re.match(r"^`([a-z][a-z0-9_]*)`$", inv_cell)
        if inv_match:
            meta.inverse[etype] = inv_match.group(1)
        if sym_cell.lower() == "yes":
            meta.symmetric.add(etype)
    return meta


# ----------------------------------------------------------------------------
# Findings
# ----------------------------------------------------------------------------

@dataclass
class Finding:
    check: str
    severity: str        # error | warn (skip never reaches here)
    relpath: str
    entity_id: str
    field: str
    target: Optional[str]
    message: str

    def as_dict(self) -> Dict[str, Any]:
        return {
            "check": self.check, "severity": self.severity,
            "path": self.relpath, "entity": self.entity_id,
            "field": self.field, "target": self.target,
            "message": self.message,
        }


# ----------------------------------------------------------------------------
# Checks
# ----------------------------------------------------------------------------

def check_dangling(index: Index, sev: str) -> List[Finding]:
    out: List[Finding] = []
    for ent in index.by_id.values():
        if ent.type == "permission":
            continue  # check_permissions handles these
        for target, channel, field_name in _refs_from(ent):
            if channel.startswith("derived_from"):
                continue  # check_provenance handles
            if target in index.by_id:
                continue
            out.append(Finding(
                check="dangling", severity=sev,
                relpath=ent.relpath, entity_id=ent.id,
                field=channel, target=target,
                message=f"{channel} → {target} not found",
            ))
    return out


def check_orphans(index: Index, sev: str, today_ts: float) -> List[Finding]:
    out: List[Finding] = []
    for ent in index.by_id.values():
        if ent.type in ("profile", "permission", "recap"):
            continue
        if ent.id in index.referenced_by and index.referenced_by[ent.id]:
            continue
        if ent.type == "note":
            # only flag if expired
            expires = ent.frontmatter.get("expires")
            if not _is_expired_note(expires, today_ts):
                continue
        out.append(Finding(
            check="orphans", severity=sev,
            relpath=ent.relpath, entity_id=ent.id,
            field="-", target=None,
            message="no incoming references" + _orphan_suffix(ent),
        ))
    return out


def _orphan_suffix(ent: Entity) -> str:
    if ent.type == "note":
        expires = ent.frontmatter.get("expires")
        if isinstance(expires, str) and expires not in ("", "never"):
            return f", expired {expires}"
    return ""


def _is_expired_note(expires: Any, today_ts: float) -> bool:
    if expires == "never" or expires is None:
        return False
    if not isinstance(expires, str):
        return False
    try:
        # expires is YYYY-MM-DD; compare to today (UTC midnight)
        et = time.mktime(time.strptime(expires, "%Y-%m-%d"))
    except (ValueError, OverflowError):
        return False
    return today_ts > et


def check_stale_goals(index: Index, sev: str, days: int,
                      vault: Path, now_ts: float) -> List[Finding]:
    out: List[Finding] = []
    threshold_secs = days * 86400
    for ent in index.by_id.values():
        if ent.type != "goal":
            continue
        state = _latest_value(ent.frontmatter.get("state"))
        if state != "active":
            continue
        last = _last_activity_ts(ent, vault, index)
        if now_ts - last <= threshold_secs:
            continue
        days_stale = int((now_ts - last) // 86400)
        last_iso = time.strftime("%Y-%m-%d", time.localtime(last))
        out.append(Finding(
            check="stale_goals", severity=sev,
            relpath=ent.relpath, entity_id=ent.id,
            field="state", target=None,
            message=f"active for {days_stale} days, no activity since {last_iso}",
        ))
    return out


def _latest_value(field_val: Any) -> Any:
    if isinstance(field_val, list) and field_val and isinstance(field_val[0], dict):
        last = field_val[-1]
        return last.get("value")
    return field_val


def _last_activity_ts(ent: Entity, vault: Path, index: Index) -> float:
    candidates = [ent.mtime]
    git_ts = _git_last_commit_ts(vault, ent.relpath)
    if git_ts is not None:
        candidates.append(git_ts)
    for source, _channel, _field in index.referenced_by.get(ent.id, []):
        candidates.append(source.mtime)
        gts = _git_last_commit_ts(vault, source.relpath)
        if gts is not None:
            candidates.append(gts)
    return max(candidates)


def _git_last_commit_ts(vault: Path, relpath: str) -> Optional[float]:
    try:
        result = subprocess.run(
            ["git", "-C", str(vault), "log", "-1", "--format=%ct", "--", relpath],
            capture_output=True, text=True, timeout=5,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        return None
    s = result.stdout.strip()
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def check_permissions(index: Index, sev: str) -> List[Finding]:
    out: List[Finding] = []
    for ent in index.by_id.values():
        if ent.type != "permission":
            continue
        if ent.frontmatter.get("revoked"):
            continue  # revoked permissions are audit history
        for target, channel, field_name in _refs_from(ent):
            if channel == "body":
                continue  # body links on permissions are too freeform
            if target in index.by_id:
                continue
            out.append(Finding(
                check="permissions", severity=sev,
                relpath=ent.relpath, entity_id=ent.id,
                field=channel, target=target,
                message=f"{channel} → {target} not found (active permission)",
            ))
    return out


def check_bidirectional(index: Index, meta: EdgeMeta, sev: str) -> List[Finding]:
    out: List[Finding] = []
    for ent in index.by_id.values():
        edges = ent.frontmatter.get("edges")
        if not isinstance(edges, list):
            continue
        for entry in edges:
            if not isinstance(entry, dict):
                continue
            for etype, tgt in entry.items():
                if not isinstance(tgt, str) or not ENTITY_ID_RE.match(tgt):
                    continue
                target_ent = index.by_id.get(tgt)
                if target_ent is None:
                    continue  # dangling-link check covers this
                expected = (
                    meta.inverse.get(etype) if etype in meta.inverse
                    else (etype if etype in meta.symmetric else None)
                )
                if expected is None:
                    continue
                if not _has_edge(target_ent, expected, ent.id):
                    out.append(Finding(
                        check="bidirectional", severity=sev,
                        relpath=ent.relpath, entity_id=ent.id,
                        field=f"edges:{etype}", target=tgt,
                        message=(f"{etype}→{tgt} but {tgt} has no "
                                 f"{expected} {ent.id}"),
                    ))
    return out


def _has_edge(ent: Entity, etype: str, target: str) -> bool:
    edges = ent.frontmatter.get("edges")
    if not isinstance(edges, list):
        return False
    for entry in edges:
        if isinstance(entry, dict) and entry.get(etype) == target:
            return True
    return False


def check_provenance(index: Index, sev: str) -> List[Finding]:
    out: List[Finding] = []
    for ent in index.by_id.values():
        derived = ent.frontmatter.get("derived_from")
        if not isinstance(derived, list):
            continue
        for tgt in derived:
            if not isinstance(tgt, str) or not ENTITY_ID_RE.match(tgt):
                continue
            if tgt not in index.by_id:
                out.append(Finding(
                    check="provenance", severity=sev,
                    relpath=ent.relpath, entity_id=ent.id,
                    field="derived_from", target=tgt,
                    message=f"derived_from: {tgt} not found",
                ))
    return out


def check_parse_errors(entities: List[Entity]) -> List[Finding]:
    out = []
    for ent in entities:
        if ent.parse_error:
            out.append(Finding(
                check="parse", severity="error",
                relpath=ent.relpath, entity_id=ent.id,
                field="-", target=None,
                message=f"frontmatter parse error: {ent.parse_error}",
            ))
    return out


def provenance_in_use(entities: List[Entity]) -> bool:
    for ent in entities:
        if isinstance(ent.frontmatter.get("derived_from"), list):
            if ent.frontmatter["derived_from"]:
                return True
    return False


# ----------------------------------------------------------------------------
# Reporting
# ----------------------------------------------------------------------------

def format_report(findings: List[Finding], cfg: Config, vault: Path,
                  use_color: bool) -> str:
    if not findings:
        return ""
    lines = [f"coherence: {len(findings)} issue(s) found in {vault}", ""]
    # group by severity then check then path
    sev_order = {"error": 0, "warn": 1}
    findings_sorted = sorted(
        findings,
        key=lambda f: (sev_order.get(f.severity, 9), f.check, f.relpath, f.entity_id),
    )
    width = max((len(f.relpath) for f in findings_sorted), default=0)
    for f in findings_sorted:
        tag = f"[{f.severity}]"
        if use_color:
            color = "\033[31m" if f.severity == "error" else "\033[33m"
            tag = f"{color}{tag}\033[0m"
        lines.append(f"{tag:<8} {f.relpath:<{width}}  {f.message}")
    lines.append("")
    sev_summary = " ".join(f"{c}={cfg.severity[c]}" for c in CHECKS)
    lines.append(f"severity by check: {sev_summary}")
    n_errors = sum(1 for f in findings if f.severity == "error")
    if n_errors:
        lines.append(f"exit: 1 ({n_errors} error(s); warnings do not fail)")
    else:
        lines.append("exit: 0 (warnings only)")
    return "\n".join(lines)


def format_json(findings: List[Finding], cfg: Config, vault: Path) -> str:
    payload = {
        "vault": str(vault),
        "severity": cfg.severity,
        "stale_days": cfg.stale_days,
        "findings": [f.as_dict() for f in findings],
    }
    return json.dumps(payload, indent=2)


# ----------------------------------------------------------------------------
# Hook installation
# ----------------------------------------------------------------------------

HOOK_TEMPLATE = """#!/usr/bin/env bash
# Installed by personaos coherence linter (--install-hook).
# Re-run `python3 {script} --install-hook --force` after moving the product clone.
exec python3 {script_quoted} --staged --vault "$(git rev-parse --show-toplevel)"
"""


def install_hook(vault: Path, force: bool) -> int:
    hooks_dir = vault / ".git" / "hooks"
    if not hooks_dir.is_dir():
        print(f"coherence: {hooks_dir} does not exist (vault not git-init'd?)",
              file=sys.stderr)
        return 2
    hook_path = hooks_dir / "pre-commit"
    if hook_path.exists() and not force:
        print(
            f"coherence: {hook_path} already exists; pass --force to overwrite.",
            file=sys.stderr,
        )
        return 2
    script_abs = Path(__file__).resolve()
    content = HOOK_TEMPLATE.format(
        script=script_abs,
        script_quoted=f'"{script_abs}"',
    )
    hook_path.write_text(content, encoding="utf-8")
    mode = hook_path.stat().st_mode
    hook_path.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    print(f"coherence: installed pre-commit hook at {hook_path}")
    return 0


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------

def parse_args(argv: List[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="coherence",
        description="PersonaOS vault coherence linter (read-only).",
    )
    p.add_argument("--vault", help="vault path override (default: env / .env)")
    p.add_argument("--staged", action="store_true",
                   help="limit to git-staged files (used by pre-commit hook)")
    p.add_argument("--json", action="store_true", help="emit JSON output")
    p.add_argument("--no-color", action="store_true",
                   help="disable ANSI colour in human output")
    p.add_argument("--install-hook", action="store_true",
                   help="install <vault>/.git/hooks/pre-commit and exit")
    p.add_argument("--force", action="store_true",
                   help="overwrite existing pre-commit hook on --install-hook")
    return p.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv if argv is not None else sys.argv[1:])

    if args.install_hook:
        try:
            vault = resolve_vault(args.vault)
        except SystemExit as e:
            print(str(e), file=sys.stderr)
            return 2
        return install_hook(vault, args.force)

    try:
        vault = resolve_vault(args.vault)
    except SystemExit as e:
        print(str(e), file=sys.stderr)
        return 2

    if not vault.is_dir():
        print(f"coherence: vault {vault} does not exist", file=sys.stderr)
        return 2

    cfg = Config.from_env_and_dotenv()

    entities = walk_entities(vault)

    # --staged: filter entities to those whose paths are in the staged set
    if args.staged:
        staged = _staged_files(vault)
        if staged is None:
            # not a git repo or git unavailable — fall back to full walk
            pass
        else:
            staged_set = set(staged)
            full_index = build_index(entities)
            entities = [e for e in entities if e.relpath in staged_set]
            # but keep the full index for reference resolution
            # (so a staged file's link to an unstaged-but-existing file is OK)
            findings = _run_checks_with_index(entities, full_index, cfg, vault)
            return _emit_and_exit(findings, cfg, vault, args)

    index = build_index(entities)
    findings = _run_checks_with_index(entities, index, cfg, vault)
    return _emit_and_exit(findings, cfg, vault, args)


def _staged_files(vault: Path) -> Optional[List[str]]:
    try:
        result = subprocess.run(
            ["git", "-C", str(vault), "diff", "--cached", "--name-only",
             "--diff-filter=ACMR"],
            capture_output=True, text=True, timeout=5,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        return None
    return [line for line in result.stdout.splitlines() if line.endswith(".md")]


def _run_checks_with_index(
    entities: List[Entity], index: Index, cfg: Config, vault: Path,
) -> List[Finding]:
    findings: List[Finding] = []
    findings.extend(check_parse_errors(entities))
    now_ts = time.time()

    sev = cfg.severity
    if sev["dangling"] != "skip":
        findings.extend(check_dangling(index, sev["dangling"]))
    if sev["orphans"] != "skip":
        findings.extend(check_orphans(index, sev["orphans"], now_ts))
    if sev["stale_goals"] != "skip":
        findings.extend(check_stale_goals(
            index, sev["stale_goals"], cfg.stale_days, vault, now_ts,
        ))
    if sev["permissions"] != "skip":
        findings.extend(check_permissions(index, sev["permissions"]))
    if sev["bidirectional"] != "skip":
        meta = load_edge_metadata(product_dir())
        findings.extend(check_bidirectional(index, meta, sev["bidirectional"]))
    # provenance auto-promote
    prov_sev = sev["provenance"]
    if prov_sev == "skip" and provenance_in_use(entities):
        prov_sev = "warn"
        cfg.severity["provenance"] = "warn"  # reflect promotion in summary
    if prov_sev != "skip":
        findings.extend(check_provenance(index, prov_sev))

    return findings


def _emit_and_exit(findings: List[Finding], cfg: Config, vault: Path,
                   args: argparse.Namespace) -> int:
    use_color = sys.stdout.isatty() and not args.no_color
    if args.json:
        print(format_json(findings, cfg, vault))
    else:
        out = format_report(findings, cfg, vault, use_color)
        if out:
            print(out)
    has_error = any(f.severity == "error" for f in findings)
    return 1 if has_error else 0


if __name__ == "__main__":
    sys.exit(main())
