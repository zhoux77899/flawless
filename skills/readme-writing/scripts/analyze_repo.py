#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


MANIFEST_NAMES = (
    "package.json",
    "pyproject.toml",
    "Cargo.toml",
    "go.mod",
    "pom.xml",
    "build.gradle",
    "requirements.txt",
)

DOC_NAMES = (
    "README.md",
    "AGENTS.md",
    "CLAUDE.md",
    "CONTRIBUTING.md",
    "SECURITY.md",
    "LICENSE",
)

DOCS_LEARNING_KEYWORDS = (
    "awesome",
    "book",
    "curated learning",
    "curated list",
    "course",
    "curriculum",
    "documentation site",
    "handbook",
    "learning path",
    "roadmap",
    "tutorial",
    "workshop",
)

SECURITY_PROTOCOL_STRONG_KEYWORDS = (
    "security protocol",
    "security scanner",
    "vulnerability",
    "cryptography",
    "encryption",
    "zero knowledge",
    "zero-knowledge",
    "blockchain",
    "smart contract",
    "threat model",
    "secret scanning",
    "sast",
    "owasp",
)

SECURITY_PROTOCOL_SUPPORT_KEYWORDS = (
    "audit",
    "cryptographic",
    "privacy",
    "protocol",
    "scanner",
    "security",
    "tls",
)

RESERVED_SKILL_NAMES = {"assistant", "developer", "system", "tool", "user"}
RESERVED_SKILL_WORDS = {"anthropic", "claude"}
SKILL_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
XML_TAG_RE = re.compile(r"<[^>]+>")


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_text(encoding="utf-8", errors="replace")


def load_package_json(path: Path) -> dict[str, Any]:
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError:
        return {}


def detect_project_name(root: Path, manifests: list[str]) -> str:
    package_path = root / "package.json"
    if package_path.exists():
        name = load_package_json(package_path).get("name")
        if isinstance(name, str) and name:
            return name

    pyproject = root / "pyproject.toml"
    if pyproject.exists():
        match = re.search(r'(?m)^name\s*=\s*["\']([^"\']+)["\']', read_text(pyproject))
        if match:
            return match.group(1)

    cargo = root / "Cargo.toml"
    if cargo.exists():
        match = re.search(r'(?m)^name\s*=\s*["\']([^"\']+)["\']', read_text(cargo))
        if match:
            return match.group(1)

    go_mod = root / "go.mod"
    if go_mod.exists():
        match = re.search(r"(?m)^module\s+(\S+)", read_text(go_mod))
        if match:
            return match.group(1).split("/")[-1]

    return root.name


def detect_languages(root: Path) -> list[str]:
    suffix_map = {
        ".ts": "TypeScript",
        ".tsx": "TypeScript",
        ".js": "JavaScript",
        ".jsx": "JavaScript",
        ".py": "Python",
        ".rs": "Rust",
        ".go": "Go",
        ".java": "Java",
        ".kt": "Kotlin",
        ".swift": "Swift",
        ".dart": "Dart",
        ".rb": "Ruby",
        ".php": "PHP",
        ".cs": "C#",
    }
    counts: dict[str, int] = {}
    for path in root.rglob("*"):
        if any(part in {".git", "node_modules", "__pycache__", ".venv", "venv"} for part in path.parts):
            continue
        if path.is_file() and path.suffix in suffix_map:
            lang = suffix_map[path.suffix]
            counts[lang] = counts.get(lang, 0) + 1
    return [lang for lang, _ in sorted(counts.items(), key=lambda item: (-item[1], item[0]))]


def collect_manifests(root: Path) -> list[str]:
    found = [name for name in MANIFEST_NAMES if (root / name).exists()]
    if (root / ".claude-plugin" / "plugin.json").exists():
        found.append(".claude-plugin/plugin.json")
    if (root / ".codex-plugin" / "plugin.json").exists():
        found.append(".codex-plugin/plugin.json")
    return found


def collect_docs(root: Path) -> list[str]:
    docs = [name for name in DOC_NAMES if (root / name).exists()]
    docs.extend(str(path.relative_to(root)).replace("\\", "/") for path in sorted((root / "docs").glob("*.md")) if path.is_file())
    return docs


def package_scripts(root: Path) -> dict[str, str]:
    package_path = root / "package.json"
    if not package_path.exists():
        return {}
    scripts = load_package_json(package_path).get("scripts")
    return scripts if isinstance(scripts, dict) else {}


def pyproject_has_script(root: Path) -> bool:
    pyproject = root / "pyproject.toml"
    if not pyproject.exists():
        return False
    text = read_text(pyproject)
    return "[project.scripts]" in text or "[tool.poetry.scripts]" in text


def frontmatter_text(markdown: str) -> str | None:
    lines = markdown.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            return "\n".join(lines[1:index])
    return None


def clean_yaml_scalar(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        return value[1:-1].strip()
    return re.sub(r"\s+#.*$", "", value).strip()


def parse_yaml_block(lines: list[str], style: str) -> str:
    content_lines = list(lines)
    while content_lines and not content_lines[0].strip():
        content_lines.pop(0)
    while content_lines and not content_lines[-1].strip():
        content_lines.pop()

    indents = [len(line) - len(line.lstrip(" \t")) for line in content_lines if line.strip()]
    indent = min(indents) if indents else 0
    normalized_lines = [line[indent:].rstrip() if len(line) >= indent else "" for line in content_lines]

    if style == ">":
        return " ".join(line.strip() for line in normalized_lines if line.strip()).strip()
    return "\n".join(normalized_lines).strip()


def parse_simple_frontmatter(frontmatter: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    lines = frontmatter.splitlines()
    index = 0
    while index < len(lines):
        line = lines[index]
        if not line.strip() or line.lstrip().startswith("#"):
            index += 1
            continue
        match = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if not match:
            index += 1
            continue

        key, value = match.group(1), match.group(2)
        block_match = re.fullmatch(r"([>|])[-+]?", value.strip())
        if block_match:
            block_lines: list[str] = []
            index += 1
            while index < len(lines):
                next_line = lines[index]
                if next_line and not next_line.startswith((" ", "\t")) and re.match(r"^[A-Za-z_][\w-]*:\s*", next_line):
                    break
                block_lines.append(next_line)
                index += 1
            fields[key] = parse_yaml_block(block_lines, block_match.group(1))
            continue

        fields[key] = clean_yaml_scalar(value)
        index += 1
    return fields


def has_valid_skill_file(path: Path) -> bool:
    if not path.exists() or not path.is_file():
        return False
    text = read_text(path)
    frontmatter = frontmatter_text(text)
    if frontmatter is None:
        return False
    fields = parse_simple_frontmatter(frontmatter)
    name = fields.get("name", "").strip()
    description = fields.get("description", "").strip()
    if not name or not description:
        return False

    if not name or len(name) > 64 or name in RESERVED_SKILL_NAMES:
        return False
    if any(reserved_word in name for reserved_word in RESERVED_SKILL_WORDS):
        return False
    if not SKILL_NAME_RE.fullmatch(name):
        return False
    if not description or len(description) > 1024:
        return False
    return not (XML_TAG_RE.search(name) or XML_TAG_RE.search(description))


def has_agent_skill_layout(root: Path) -> bool:
    if has_valid_skill_file(root / "SKILL.md"):
        return True
    skills_dir = root / "skills"
    if not skills_dir.exists() or not skills_dir.is_dir():
        return False
    return any(has_valid_skill_file(path) for path in skills_dir.glob("*/SKILL.md"))


def keyword_in_text(text: str, keywords: tuple[str, ...]) -> bool:
    normalized = text.lower()
    for keyword in keywords:
        keyword = keyword.lower()
        if " " in keyword or "-" in keyword:
            if keyword in normalized:
                return True
        elif re.search(rf"\b{re.escape(keyword)}\b", normalized):
            return True
    return False


def repository_signal_text(root: Path, package: dict[str, Any]) -> str:
    chunks = [root.name]

    for key in ("name", "description", "keywords"):
        value = package.get(key)
        if isinstance(value, str):
            chunks.append(value)
        elif isinstance(value, list):
            chunks.extend(str(item) for item in value)

    pyproject = root / "pyproject.toml"
    if pyproject.exists():
        text = read_text(pyproject)
        for field in ("name", "description"):
            match = re.search(rf'(?m)^{field}\s*=\s*["\']([^"\']+)["\']', text)
            if match:
                chunks.append(match.group(1))

    for doc_name in ("README.md", "SECURITY.md", "CONTRIBUTING.md"):
        path = root / doc_name
        if path.exists():
            chunks.append(read_text(path)[:12000])

    return "\n".join(chunks).lower()


def looks_like_docs_learning(root: Path, manifests: list[str], signal_text: str) -> bool:
    if keyword_in_text(signal_text, DOCS_LEARNING_KEYWORDS):
        return True

    markdown_files = [
        path
        for path in root.rglob("*.md")
        if path.is_file() and not any(part in {".git", "node_modules", "__pycache__"} for part in path.parts)
    ]
    return not manifests and (root / "docs").exists() and len(markdown_files) >= 3


def looks_like_security_protocol(root: Path, signal_text: str) -> bool:
    if keyword_in_text(signal_text, SECURITY_PROTOCOL_STRONG_KEYWORDS):
        return True

    security_artifacts = any(
        (root / name).exists()
        for name in ("SECURITY.md", "audit", "audits", "contracts", "fuzz", "fuzzing")
    )
    return security_artifacts and keyword_in_text(signal_text, SECURITY_PROTOCOL_SUPPORT_KEYWORDS)


def detect_repo_type(root: Path, manifests: list[str]) -> str:
    package = load_package_json(root / "package.json") if (root / "package.json").exists() else {}
    scripts = package.get("scripts") if isinstance(package.get("scripts"), dict) else {}
    signal_text = repository_signal_text(root, package)

    if ".claude-plugin/plugin.json" in manifests or ".codex-plugin/plugin.json" in manifests or has_agent_skill_layout(root):
        return "plugin-agent-skill"
    if looks_like_security_protocol(root, signal_text):
        return "security-protocols"
    if looks_like_docs_learning(root, manifests, signal_text):
        return "docs-learning"
    if pyproject_has_script(root) or "bin" in package:
        return "cli-devtool"
    if (root / "Dockerfile").exists() or (root / "docker-compose.yml").exists() or (root / "charts").exists():
        return "infra-devops"
    if (root / "notebooks").exists() or (root / "models").exists() or (root / "data").exists():
        return "ai-ml-data"
    if any((root / name).exists() for name in ("next.config.js", "vite.config.ts", "vite.config.js")):
        return "app-ui"
    if any(key in package for key in ("main", "module", "types", "exports")):
        return "library-sdk"
    if "build" in scripts or "test" in scripts:
        return "library-sdk"
    if any(name in manifests for name in ("Cargo.toml", "go.mod", "pyproject.toml")):
        return "library-sdk"
    return "general"


def detect_commands(root: Path) -> list[str]:
    return [detail["command"] for detail in detect_command_details(root)]


def detect_package_manager(root: Path, package: dict[str, Any]) -> str:
    package_manager = package.get("packageManager")
    if isinstance(package_manager, str) and package_manager:
        name = package_manager.split("@", 1)[0]
        if name in {"npm", "pnpm", "yarn", "bun"}:
            return name
    if (root / "pnpm-lock.yaml").exists():
        return "pnpm"
    if (root / "yarn.lock").exists():
        return "yarn"
    if (root / "bun.lockb").exists() or (root / "bun.lock").exists():
        return "bun"
    return "npm"


def package_script_command(package_manager: str, script_name: str) -> str:
    if package_manager == "npm":
        return "npm test" if script_name == "test" else f"npm run {script_name}"
    if package_manager == "pnpm":
        return "pnpm test" if script_name == "test" else f"pnpm run {script_name}"
    if package_manager == "yarn":
        return "yarn test" if script_name == "test" else f"yarn run {script_name}"
    return f"bun run {script_name}"


def add_command_detail(
    details: list[dict[str, Any]],
    *,
    command: str,
    source: str,
    inferred: bool,
    evidence: str,
    package_manager: str | None = None,
) -> None:
    if any(detail["command"] == command for detail in details):
        return
    details.append(
        {
            "command": command,
            "source": source,
            "inferred": inferred,
            "evidence": evidence,
            "package_manager": package_manager,
        }
    )


def detect_command_details(root: Path) -> list[dict[str, Any]]:
    details: list[dict[str, Any]] = []
    package = load_package_json(root / "package.json") if (root / "package.json").exists() else {}
    scripts = package_scripts(root)
    package_manager = detect_package_manager(root, package) if scripts else None
    for script_name in ("test", "build", "lint", "typecheck", "format", "dev", "start"):
        if script_name in scripts:
            add_command_detail(
                details,
                command=package_script_command(package_manager or "npm", script_name),
                source=f"package.json:scripts.{script_name}",
                inferred=False,
                evidence=str(scripts[script_name]),
                package_manager=package_manager,
            )

    if (root / "pyproject.toml").exists():
        text = read_text(root / "pyproject.toml")
        if "pytest" in text or "[tool.pytest" in text:
            add_command_detail(
                details,
                command="pytest",
                source="pyproject.toml",
                inferred=True,
                evidence="[tool.pytest.ini_options]" if "[tool.pytest.ini_options]" in text else "pytest",
            )
        if "ruff" in text:
            add_command_detail(
                details,
                command="ruff check .",
                source="pyproject.toml",
                inferred=True,
                evidence="[tool.ruff]" if "[tool.ruff" in text else "ruff",
            )

    if (root / "Cargo.toml").exists():
        add_command_detail(details, command="cargo test", source="Cargo.toml", inferred=False, evidence="Cargo.toml", package_manager="cargo")
        add_command_detail(details, command="cargo build", source="Cargo.toml", inferred=False, evidence="Cargo.toml", package_manager="cargo")
    if (root / "go.mod").exists():
        add_command_detail(details, command="go test ./...", source="go.mod", inferred=False, evidence="go.mod", package_manager="go")
        add_command_detail(details, command="go build ./...", source="go.mod", inferred=False, evidence="go.mod", package_manager="go")
    return details


def agent_strategy(repo_type: str, docs: list[str]) -> str:
    if repo_type == "plugin-agent-skill":
        return "inline"
    if any(name in docs for name in ("AGENTS.md", "CLAUDE.md")):
        return "link-to-agent-doc"
    return "omit"


SECTION_MAP = {
    "library-sdk": ["Overview", "Install", "Quick start", "API", "Examples", "Development", "Contributing", "License"],
    "cli-devtool": ["Overview", "Install", "Usage", "Configuration", "Examples", "Development", "Troubleshooting", "License"],
    "plugin-agent-skill": ["Overview", "Supported agents", "Install", "Usage", "Agent compatibility", "Skill layout", "Validation", "License"],
    "app-ui": ["Overview", "Demo", "Install", "Local development", "Configuration", "Deployment", "Contributing", "License"],
    "ai-ml-data": ["Overview", "Install", "Quick start", "Data or models", "Evaluation", "Limitations", "Citation", "License"],
    "infra-devops": ["Overview", "Install", "Quick start", "Configuration", "Operations", "Security", "Development", "License"],
    "docs-learning": ["Overview", "How to use this resource", "Navigation", "Contribution criteria", "Maintenance", "License"],
    "security-protocols": ["Overview", "Threat model", "Safe usage", "Install", "Quick start", "Security disclosure", "Development", "License"],
    "general": ["Overview", "Usage", "Development", "Contributing", "License"],
}


def analyze(root: Path) -> dict[str, Any]:
    root = root.resolve()
    manifests = collect_manifests(root)
    docs = collect_docs(root)
    repo_type = detect_repo_type(root, manifests)
    strategy = agent_strategy(repo_type, docs)
    sections = list(SECTION_MAP.get(repo_type, SECTION_MAP["general"]))
    command_details = detect_command_details(root)

    if strategy == "link-to-agent-doc":
        sections.append("Agent notes")
    elif strategy == "inline" and "Agent compatibility" not in sections:
        sections.append("Agent compatibility")

    return {
        "project_name": detect_project_name(root, manifests),
        "repo_root": str(root),
        "repo_type": repo_type,
        "languages": detect_languages(root),
        "manifests": manifests,
        "documents": docs,
        "commands": [detail["command"] for detail in command_details],
        "command_details": command_details,
        "test_and_build_signals": {
            "has_tests_dir": (root / "tests").exists() or (root / "test").exists(),
            "has_ci": (root / ".github" / "workflows").exists(),
            "has_docs_dir": (root / "docs").exists(),
        },
        "suggested_sections": sections,
        "agent_content_strategy": strategy,
    }


def render_outline(data: dict[str, Any]) -> str:
    lines = [
        f"# README outline for {data['project_name']}",
        "",
        f"- Repo type: {data['repo_type']}",
        f"- Agent content strategy: {data['agent_content_strategy']}",
        f"- Manifests: {', '.join(data['manifests']) if data['manifests'] else 'none detected'}",
        f"- Commands: {', '.join(data['commands']) if data['commands'] else 'none detected'}",
        "",
        "## Suggested sections",
    ]
    lines.extend(f"- {section}" for section in data["suggested_sections"])
    if data["agent_content_strategy"] == "link-to-agent-doc":
        lines.extend(["", "## Agent notes", "Link to `AGENTS.md` or `CLAUDE.md` instead of duplicating long agent instructions."])
    elif data["agent_content_strategy"] == "inline":
        lines.extend(["", "## Agent notes", "Inline concise agent usage, validation, and compatibility details."])
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Analyze a repository and suggest README structure.")
    parser.add_argument("repo", type=Path, help="Repository root to inspect.")
    parser.add_argument("--format", choices=("json", "markdown-outline"), default="json")
    parser.add_argument("--output", type=Path, default=None, help="Write analysis output to this path instead of stdout.")
    args = parser.parse_args(argv)

    if not args.repo.exists() or not args.repo.is_dir():
        parser.error(f"repo does not exist or is not a directory: {args.repo}")

    data = analyze(args.repo)
    if args.format == "json":
        output = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    else:
        output = render_outline(data)

    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output, encoding="utf-8")
    else:
        print(output, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
