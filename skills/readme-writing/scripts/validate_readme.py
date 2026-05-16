#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


PLACEHOLDER_RE = re.compile(r"\b(TODO|TBD|FIXME|lorem ipsum|coming soon)\b", re.IGNORECASE)
FENCED_COMMAND_RE = re.compile(r"```(?:bash|sh|shell|console|powershell|ps1)?\s*\n(.*?)```", re.DOTALL | re.IGNORECASE)
INLINE_CODE_RE = re.compile(r"`([^`\n]+)`")
COMMAND_PREFIX_RE = re.compile(
    r"^(?:npm|pnpm|yarn|bun|python|python3|pytest|ruff|cargo|go|uv|pip|poetry|docker|git|make)\b"
)
SHELL_CONTROL_RE = re.compile(r"&&|\|\||[|;]")
AGENT_HEADING_RE = re.compile(
    r"(?mi)^##\s+(?:For Agents|Agent compatibility|Agent notes|Coding agents|AI agents?|Automation agents?)\b"
)
AGENT_CLAIM_RE = re.compile(
    r"(?i)\b(?:coding agents?|AI agents?|automation agents?|Claude Code|Codex|agent-compatible|agent compatibility)\b"
)
AGENT_DOC_LINK_RE = re.compile(r"\[[^\]]+\]\((?:\.\/)?((?:AGENTS|CLAUDE)\.md)(?:#[^)]+)?\)", re.IGNORECASE)
NEGATED_INFERRED_RE = re.compile(r"(?:#|//|\()\s*(?:not|no)\s+inferred\b", re.IGNORECASE)
INFERRED_MARKER_RES = (
    re.compile(r"(?:^|\s)#\s*(?:inferred from|推断自)\s+([^)#]+)", re.IGNORECASE),
    re.compile(r"(?:^|\s)//\s*(?:inferred from|推断自)\s+([^)#]+)", re.IGNORECASE),
    re.compile(r"\(\s*(?:inferred from|推断自)\s+([^)]+)\)", re.IGNORECASE),
    re.compile(r"(?:^|\s)推断自\s+([^)#]+)", re.IGNORECASE),
)


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_text(encoding="utf-8", errors="replace")


def load_analysis(path: Path | None) -> dict[str, Any]:
    if path is None:
        return {}
    return json.loads(read_text(path))


def normalize_command(line: str) -> str:
    command = line.strip()
    command = re.sub(r"^\$\s*", "", command)
    command = re.sub(r"\s+#.*$", "", command).strip()
    command = re.sub(r"\s+\(\s*inferred from\s+[^)]*\)\s*$", "", command, flags=re.IGNORECASE).strip()
    command = re.sub(r"\s+//\s*inferred from\s+.*$", "", command, flags=re.IGNORECASE).strip()
    command = re.sub(r"\s+推断自\s+.*$", "", command).strip()
    return command


def looks_like_command(text: str) -> bool:
    return bool(COMMAND_PREFIX_RE.search(normalize_command(text)))


def extract_command_uses(markdown: str) -> list[dict[str, Any]]:
    uses: list[dict[str, Any]] = []

    for block in FENCED_COMMAND_RE.findall(markdown):
        for raw_line in block.splitlines():
            raw = raw_line.strip()
            if not raw or raw.startswith("#"):
                continue
            command = normalize_command(raw)
            if command:
                uses.append({"command": command, "raw": raw, "source": "fenced"})

    markdown_without_fences = FENCED_COMMAND_RE.sub("", markdown)
    for match in INLINE_CODE_RE.finditer(markdown_without_fences):
        raw = match.group(1).strip()
        if looks_like_command(raw):
            uses.append({"command": normalize_command(raw), "raw": raw, "source": "inline"})

    return uses


def extract_commands(markdown: str) -> list[str]:
    return [use["command"] for use in extract_command_uses(markdown)]


def first_paragraph_after_title(markdown: str) -> str:
    lines = [line.strip() for line in markdown.splitlines()]
    title_seen = False
    para: list[str] = []
    for line in lines:
        if line.startswith("# "):
            title_seen = True
            continue
        if not title_seen:
            continue
        if not line:
            if para:
                break
            continue
        if line.startswith(("#", "!", "[!", "<")):
            continue
        para.append(line)
    return " ".join(para)


def command_segments(command: str) -> list[str]:
    return [segment.strip() for segment in SHELL_CONTROL_RE.split(command) if segment.strip()]


def has_inferred_marker(text: str, detail: dict[str, Any] | None = None) -> bool:
    normalized = " ".join(text.lower().split())
    if NEGATED_INFERRED_RE.search(normalized):
        return False

    markers: list[str] = []
    for marker_re in INFERRED_MARKER_RES:
        markers.extend(marker_re.findall(normalized))
    if not markers:
        return False
    if detail is None:
        return True

    source = str(detail.get("source") or "").lower()
    evidence = str(detail.get("evidence") or "").lower()
    for marker in markers:
        marker = marker.strip().rstrip(".)")
        if source and source in marker:
            return True
        if evidence and evidence in marker:
            return True
    return False


def command_details_by_command(analysis: dict[str, Any]) -> dict[str, dict[str, Any]]:
    details = analysis.get("command_details")
    if not isinstance(details, list):
        return {}
    result: dict[str, dict[str, Any]] = {}
    for detail in details:
        if isinstance(detail, dict) and isinstance(detail.get("command"), str):
            result[detail["command"]] = detail
    return result


def command_known(command: str, known_commands: list[str]) -> bool:
    return command in known_commands


def validate_command_use(
    command: str,
    raw: str,
    *,
    known_commands: list[str],
    command_details: dict[str, dict[str, Any]],
    analysis_provided: bool,
) -> list[dict[str, str]]:
    issues: list[dict[str, str]] = []
    if known_commands and not command_known(command, known_commands):
        issues.append({"code": "unknown-command", "message": f"Command is not in analysis output and is not marked inferred: {command}"})
        return issues

    detail = command_details.get(command)
    if detail and detail.get("inferred") is True and not has_inferred_marker(raw, detail):
        issues.append({"code": "inferred-command-not-marked", "message": f"Inferred command must be labeled with its inferred source: {command}"})
    elif analysis_provided and not known_commands and not has_inferred_marker(raw):
        issues.append({"code": "unverified-command", "message": f"Analysis found no commands; mark inferred commands explicitly or remove: {command}"})
    return issues


def has_agent_doc_link(markdown: str, analysis: dict[str, Any]) -> bool:
    documents = analysis.get("documents")
    if not isinstance(documents, list):
        return False
    known_documents = {str(document).replace("\\", "/").lower() for document in documents}
    for match in AGENT_DOC_LINK_RE.finditer(markdown):
        target = match.group(1).replace("\\", "/").lower()
        if target in known_documents:
            return True
    return False


def validate(readme: Path, analysis: dict[str, Any], analysis_provided: bool = False) -> list[dict[str, str]]:
    markdown = read_text(readme)
    issues: list[dict[str, str]] = []

    if PLACEHOLDER_RE.search(markdown):
        issues.append({"code": "placeholder", "message": "README contains TODO/TBD/FIXME-style placeholder text."})

    intro = first_paragraph_after_title(markdown)
    if len(intro) < 24:
        issues.append({"code": "missing-value-summary", "message": "README needs a concrete value summary after the title."})

    strategy = analysis.get("agent_content_strategy")
    has_for_humans = re.search(r"(?mi)^##\s+For Humans?\b", markdown)
    has_agent_heading = AGENT_HEADING_RE.search(markdown)
    has_agent_claim = AGENT_CLAIM_RE.search(markdown)
    if has_for_humans and re.search(r"(?mi)^##\s+For Agents\b", markdown):
        issues.append({"code": "fixed-audience-template", "message": "README uses fixed `For Humans`/`For Agents` headings; use natural sections unless the user explicitly requested this structure."})
    if (has_agent_heading or has_agent_claim) and strategy not in {"inline", "link-to-agent-doc"}:
        issues.append({"code": "agent-section-not-recommended", "message": "README contains agent-specific content but analysis did not recommend agent-facing README content."})
    if strategy == "link-to-agent-doc" and not has_agent_doc_link(markdown, analysis):
        issues.append({"code": "missing-agent-doc-link", "message": "Analysis recommends linking to an agent doc, but README does not link to AGENTS.md or CLAUDE.md."})

    known_commands = analysis.get("commands") if isinstance(analysis.get("commands"), list) else []
    command_details = command_details_by_command(analysis)
    for command_use in extract_command_uses(markdown):
        command = command_use["command"]
        if SHELL_CONTROL_RE.search(command):
            issues.append({"code": "compound-command", "message": f"Command line contains shell control operators; document commands separately: {command}"})
            for segment in command_segments(command):
                issues.extend(
                    validate_command_use(
                        segment,
                        command_use["raw"],
                        known_commands=known_commands,
                        command_details=command_details,
                        analysis_provided=analysis_provided,
                    )
                )
            continue
        issues.extend(
            validate_command_use(
                command,
                command_use["raw"],
                known_commands=known_commands,
                command_details=command_details,
                analysis_provided=analysis_provided,
            )
        )

    return issues


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate README draft against repository analysis.")
    parser.add_argument("repo", type=Path, help="Repository root.")
    parser.add_argument("--readme", type=Path, default=None, help="README path. Defaults to <repo>/README.md.")
    parser.add_argument("--analysis", type=Path, default=None, help="JSON output from analyze_repo.py.")
    args = parser.parse_args(argv)

    readme = args.readme or args.repo / "README.md"
    if not readme.exists():
        parser.error(f"README not found: {readme}")

    issues = validate(readme, load_analysis(args.analysis), analysis_provided=args.analysis is not None)
    print(json.dumps({"readme": str(readme), "issues": issues}, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
