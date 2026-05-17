import json
import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ANALYZE = ROOT / "skills" / "readme-writing" / "scripts" / "analyze_repo.py"
VALIDATE = ROOT / "skills" / "readme-writing" / "scripts" / "validate_readme.py"


def load_script_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def run_script(*args):
    return subprocess.run(
        [sys.executable, *map(str, args)],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
    )


class ReadmeWritingScriptsTest(unittest.TestCase):
    def test_analyze_library_outputs_stable_json_without_agent_section(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "package.json").write_text(
                json.dumps(
                    {
                        "name": "tiny-lib",
                        "scripts": {
                            "test": "vitest run",
                            "build": "tsup src/index.ts",
                            "lint": "eslint .",
                        },
                        "main": "dist/index.js",
                        "types": "dist/index.d.ts",
                    }
                ),
                encoding="utf-8",
            )
            (repo / "src").mkdir()
            (repo / "src" / "index.ts").write_text("export const ok = true;\n", encoding="utf-8")

            result = run_script(ANALYZE, repo, "--format", "json")
            data = json.loads(result.stdout)

            self.assertEqual(data["project_name"], "tiny-lib")
            self.assertEqual(data["repo_type"], "library-sdk")
            self.assertEqual(data["agent_content_strategy"], "omit")
            self.assertIn("npm test", data["commands"])
            self.assertIn("npm run build", data["commands"])
            self.assertIn(
                {
                    "command": "npm test",
                    "source": "package.json:scripts.test",
                    "inferred": False,
                    "evidence": "vitest run",
                    "package_manager": "npm",
                },
                data["command_details"],
            )
            self.assertIn("Install", data["suggested_sections"])
            self.assertIn("Quick start", data["suggested_sections"])

    def test_analyze_command_details_track_package_manager_and_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "package.json").write_text(
                json.dumps(
                    {
                        "name": "tiny-toolkit",
                        "packageManager": "pnpm@9.0.0",
                        "scripts": {
                            "test": "vitest run",
                            "build": "tsup src/index.ts",
                        },
                        "main": "dist/index.js",
                    }
                ),
                encoding="utf-8",
            )
            (repo / "pnpm-lock.yaml").write_text("lockfileVersion: '9.0'\n", encoding="utf-8")
            (repo / "src").mkdir()
            (repo / "src" / "index.ts").write_text("export const ok = true;\n", encoding="utf-8")

            result = run_script(ANALYZE, repo, "--format", "json")
            data = json.loads(result.stdout)

            self.assertIn("pnpm test", data["commands"])
            self.assertIn("pnpm run build", data["commands"])
            self.assertIn(
                {
                    "command": "pnpm test",
                    "source": "package.json:scripts.test",
                    "inferred": False,
                    "evidence": "vitest run",
                    "package_manager": "pnpm",
                },
                data["command_details"],
            )

    def test_analyze_pyproject_commands_are_marked_inferred(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "pyproject.toml").write_text(
                """
[project]
name = "tiny-python-lib"

[tool.pytest.ini_options]
testpaths = ["tests"]

[tool.ruff]
line-length = 100
""".strip(),
                encoding="utf-8",
            )
            (repo / "tiny_python_lib.py").write_text("VALUE = 1\n", encoding="utf-8")

            result = run_script(ANALYZE, repo, "--format", "json")
            data = json.loads(result.stdout)

            self.assertIn("pytest", data["commands"])
            self.assertIn("ruff check .", data["commands"])
            self.assertIn(
                {
                    "command": "pytest",
                    "source": "pyproject.toml",
                    "inferred": True,
                    "evidence": "[tool.pytest.ini_options]",
                    "package_manager": None,
                },
                data["command_details"],
            )

    def test_analyze_cli_outputs_markdown_outline_with_agent_doc_link(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "pyproject.toml").write_text(
                """
[project]
name = "shipit"

[project.scripts]
shipit = "shipit.cli:main"

[tool.pytest.ini_options]
testpaths = ["tests"]
""".strip(),
                encoding="utf-8",
            )
            (repo / "AGENTS.md").write_text("# Agent notes\n", encoding="utf-8")
            (repo / "shipit").mkdir()
            (repo / "shipit" / "cli.py").write_text("def main(): pass\n", encoding="utf-8")

            result = run_script(ANALYZE, repo, "--format", "markdown-outline")

            self.assertIn("Repo type: cli-devtool", result.stdout)
            self.assertIn("Agent content strategy: link-to-agent-doc", result.stdout)
            self.assertIn("## Agent notes", result.stdout)
            self.assertIn("Link to `AGENTS.md`", result.stdout)

    def test_analyze_agent_plugin_recommends_inline_agent_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / ".claude-plugin").mkdir()
            (repo / ".claude-plugin" / "plugin.json").write_text('{"name":"sample","skills":"./skills/"}', encoding="utf-8")
            skill = repo / "skills" / "demo"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text("---\nname: demo\ndescription: Demo\n---\n", encoding="utf-8")

            result = run_script(ANALYZE, repo, "--format", "json")
            data = json.loads(result.stdout)

            self.assertEqual(data["repo_type"], "plugin-agent-skill")
            self.assertEqual(data["agent_content_strategy"], "inline")
            self.assertIn("Usage", data["suggested_sections"])
            self.assertIn("Agent compatibility", data["suggested_sections"])

    def test_analyze_plain_skills_directory_does_not_imply_agent_plugin(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "README.md").write_text(
                """
# Learning Notes

Learning Notes stores short notes and practice resources.
""".strip(),
                encoding="utf-8",
            )
            (repo / "skills" / "drawing").mkdir(parents=True)
            (repo / "skills" / "drawing" / "exercise.txt").write_text("lines\n", encoding="utf-8")

            result = run_script(ANALYZE, repo, "--format", "json")
            data = json.loads(result.stdout)

            self.assertEqual(data["repo_type"], "general")
            self.assertEqual(data["agent_content_strategy"], "omit")

    def test_analyze_invalid_skill_frontmatter_does_not_imply_agent_plugin(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "README.md").write_text(
                """
# Prompt Practice

Prompt Practice keeps reusable practice notes and examples.
""".strip(),
                encoding="utf-8",
            )
            skill = repo / "skills" / "bad"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text(
                "---\nname: Bad Skill!\ndescription: Demo\n---\n",
                encoding="utf-8",
            )

            result = run_script(ANALYZE, repo, "--format", "json")
            data = json.loads(result.stdout)

            self.assertEqual(data["repo_type"], "general")
            self.assertEqual(data["agent_content_strategy"], "omit")

    def test_analyze_reserved_skill_name_fragments_do_not_imply_agent_plugin(self):
        for skill_name in ("claude-helper", "helper-claude", "anthropic-helper", "helper-anthropic"):
            with self.subTest(skill_name=skill_name), tempfile.TemporaryDirectory() as tmp:
                repo = Path(tmp)
                (repo / "README.md").write_text(
                    """
# Prompt Practice

Prompt Practice keeps reusable practice notes and examples.
""".strip(),
                    encoding="utf-8",
                )
                skill = repo / "skills" / "reserved"
                skill.mkdir(parents=True)
                (skill / "SKILL.md").write_text(
                    f"---\nname: {skill_name}\ndescription: Demo\n---\n",
                    encoding="utf-8",
                )

                result = run_script(ANALYZE, repo, "--format", "json")
                data = json.loads(result.stdout)

                self.assertEqual(data["repo_type"], "general")
                self.assertEqual(data["agent_content_strategy"], "omit")

    def test_analyze_root_skill_file_counts_as_agent_skill(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "SKILL.md").write_text(
                "---\nname: root-skill\ndescription: Use when testing a root skill file.\n---\n",
                encoding="utf-8",
            )

            result = run_script(ANALYZE, repo, "--format", "json")
            data = json.loads(result.stdout)

            self.assertEqual(data["repo_type"], "plugin-agent-skill")
            self.assertEqual(data["agent_content_strategy"], "inline")

    def test_analyze_skill_frontmatter_allows_hash_in_description(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            skill = repo / "skills" / "csharp-docs"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text(
                "---\nname: csharp-docs\ndescription: Helps C# projects write docs.\n---\n",
                encoding="utf-8",
            )

            result = run_script(ANALYZE, repo, "--format", "json")
            data = json.loads(result.stdout)

            self.assertEqual(data["repo_type"], "plugin-agent-skill")

    def test_analyze_frontmatter_parser_supports_chomped_blocks(self):
        module = load_script_module(ANALYZE, "analyze_repo_for_frontmatter_test")

        folded = module.parse_simple_frontmatter(
            """
name: folded-skill
description: >-
  Creates README drafts.
  Uses repository facts.
""".strip()
        )
        literal = module.parse_simple_frontmatter(
            """
name: literal-skill
description: |-
  Creates README drafts.
  Uses repository facts.
""".strip()
        )

        self.assertEqual(folded["description"], "Creates README drafts. Uses repository facts.")
        self.assertEqual(literal["description"], "Creates README drafts.\nUses repository facts.")

    def test_analyze_empty_chomped_description_does_not_count_as_valid_skill(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "README.md").write_text(
                """
# Prompt Practice

Prompt Practice keeps reusable practice notes and examples.
""".strip(),
                encoding="utf-8",
            )
            skill = repo / "skills" / "empty-description"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text(
                "---\nname: empty-description\ndescription: >-\n  \n---\n",
                encoding="utf-8",
            )

            result = run_script(ANALYZE, repo, "--format", "json")
            data = json.loads(result.stdout)

            self.assertEqual(data["repo_type"], "general")
            self.assertEqual(data["agent_content_strategy"], "omit")

    def test_analyze_docs_learning_repo_type(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "README.md").write_text(
                """
# Awesome Interface Design

A curated learning path for interface design, examples, and tutorials.
""".strip(),
                encoding="utf-8",
            )
            (repo / "docs").mkdir()
            (repo / "docs" / "getting-started.md").write_text("# Getting started\n", encoding="utf-8")

            result = run_script(ANALYZE, repo, "--format", "json")
            data = json.loads(result.stdout)

            self.assertEqual(data["repo_type"], "docs-learning")
            self.assertIn("Navigation", data["suggested_sections"])
            self.assertIn("Contribution criteria", data["suggested_sections"])

    def test_analyze_security_protocol_repo_type(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "README.md").write_text(
                """
# Secret Bridge

Secret Bridge is a security protocol scanner for encrypted service handshakes.
""".strip(),
                encoding="utf-8",
            )
            (repo / "SECURITY.md").write_text("# Security policy\n", encoding="utf-8")
            (repo / "src").mkdir()
            (repo / "src" / "scanner.py").write_text("def scan(): return True\n", encoding="utf-8")

            result = run_script(ANALYZE, repo, "--format", "json")
            data = json.loads(result.stdout)

            self.assertEqual(data["repo_type"], "security-protocols")
            self.assertIn("Threat model", data["suggested_sections"])
            self.assertIn("Security disclosure", data["suggested_sections"])

    def test_analyze_unknown_repo_type_falls_back_to_general(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "README.md").write_text(
                """
# Small Notes

Small Notes keeps a few project notes together.
""".strip(),
                encoding="utf-8",
            )
            (repo / "notes.txt").write_text("remember the thing\n", encoding="utf-8")

            result = run_script(ANALYZE, repo, "--format", "json")
            data = json.loads(result.stdout)

            self.assertEqual(data["repo_type"], "general")
            self.assertIn("Overview", data["suggested_sections"])
            self.assertIn("Usage", data["suggested_sections"])
            self.assertNotIn("Install", data["suggested_sections"])

    def test_analyze_output_file_can_feed_validate_readme(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "package.json").write_text(
                json.dumps(
                    {
                        "name": "tiny-lib",
                        "scripts": {"test": "vitest run"},
                        "main": "dist/index.js",
                    }
                ),
                encoding="utf-8",
            )
            (repo / "README.md").write_text(
                """
# tiny-lib

Tiny-lib is a TypeScript helper package for testing deterministic README validation flows.

## Quick start

```bash
npm test
```
""".strip(),
                encoding="utf-8",
            )
            analysis_path = repo / "analysis.json"

            run_script(ANALYZE, repo, "--format", "json", "--output", analysis_path)
            data = json.loads(analysis_path.read_text(encoding="utf-8"))

            self.assertEqual(data["project_name"], "tiny-lib")
            self.assertIn("npm test", data["commands"])

            result = run_script(VALIDATE, repo, "--analysis", analysis_path)
            issues = json.loads(result.stdout)

            self.assertEqual(issues["issues"], [])

    def test_validate_readme_flags_placeholders_unjustified_agent_section_and_unknown_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            analysis = {
                "project_name": "tiny-lib",
                "repo_type": "library-sdk",
                "agent_content_strategy": "omit",
                "commands": ["npm test"],
                "suggested_sections": ["Overview", "Install", "Quick start"],
            }
            analysis_path = repo / "analysis.json"
            readme = repo / "README.md"
            analysis_path.write_text(json.dumps(analysis), encoding="utf-8")
            readme.write_text(
                """
# tiny-lib

TODO

## For Agents

```bash
npm run ship
```
""".strip(),
                encoding="utf-8",
            )

            result = run_script(VALIDATE, repo, "--readme", readme, "--analysis", analysis_path)
            issues = json.loads(result.stdout)
            codes = {issue["code"] for issue in issues["issues"]}

            self.assertIn("placeholder", codes)
            self.assertIn("agent-section-not-recommended", codes)
            self.assertIn("unknown-command", codes)

    def test_validate_readme_requires_inferred_command_marker_from_command_details(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            analysis = {
                "project_name": "tiny-python-lib",
                "repo_type": "library-sdk",
                "agent_content_strategy": "omit",
                "commands": ["pytest"],
                "command_details": [
                    {
                        "command": "pytest",
                        "source": "pyproject.toml",
                        "inferred": True,
                        "evidence": "[tool.pytest.ini_options]",
                        "package_manager": None,
                    }
                ],
                "suggested_sections": ["Overview", "Development"],
            }
            analysis_path = repo / "analysis.json"
            readme = repo / "README.md"
            analysis_path.write_text(json.dumps(analysis), encoding="utf-8")
            readme.write_text(
                """
# tiny-python-lib

Tiny Python Lib provides helpers for validating inferred README command handling.

## Development

```bash
pytest
```
""".strip(),
                encoding="utf-8",
            )

            result = run_script(VALIDATE, repo, "--readme", readme, "--analysis", analysis_path)
            issues = json.loads(result.stdout)
            codes = {issue["code"] for issue in issues["issues"]}

            self.assertIn("inferred-command-not-marked", codes)

    def test_validate_readme_rejects_negated_inferred_marker(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            analysis = {
                "project_name": "tiny-python-lib",
                "repo_type": "library-sdk",
                "agent_content_strategy": "omit",
                "commands": ["pytest"],
                "command_details": [
                    {
                        "command": "pytest",
                        "source": "pyproject.toml",
                        "inferred": True,
                        "evidence": "[tool.pytest.ini_options]",
                        "package_manager": None,
                    }
                ],
                "suggested_sections": ["Overview", "Development"],
            }
            analysis_path = repo / "analysis.json"
            readme = repo / "README.md"
            analysis_path.write_text(json.dumps(analysis), encoding="utf-8")
            readme.write_text(
                """
# tiny-python-lib

Tiny Python Lib validates inferred marker wording.

## Development

```bash
pytest  # not inferred
```
""".strip(),
                encoding="utf-8",
            )

            result = run_script(VALIDATE, repo, "--readme", readme, "--analysis", analysis_path)
            issues = json.loads(result.stdout)
            codes = {issue["code"] for issue in issues["issues"]}

            self.assertIn("inferred-command-not-marked", codes)

    def test_validate_readme_rejects_negated_inferred_marker_with_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            analysis = {
                "project_name": "tiny-python-lib",
                "repo_type": "library-sdk",
                "agent_content_strategy": "omit",
                "commands": ["pytest"],
                "command_details": [
                    {
                        "command": "pytest",
                        "source": "pyproject.toml",
                        "inferred": True,
                        "evidence": "[tool.pytest.ini_options]",
                        "package_manager": None,
                    }
                ],
                "suggested_sections": ["Overview", "Development"],
            }
            analysis_path = repo / "analysis.json"
            readme = repo / "README.md"
            analysis_path.write_text(json.dumps(analysis), encoding="utf-8")
            readme.write_text(
                """
# tiny-python-lib

Tiny Python Lib validates inferred marker wording with explicit sources.

## Development

```bash
pytest  # not inferred from pyproject.toml
```
""".strip(),
                encoding="utf-8",
            )

            result = run_script(VALIDATE, repo, "--readme", readme, "--analysis", analysis_path)
            issues = json.loads(result.stdout)
            codes = {issue["code"] for issue in issues["issues"]}

            self.assertIn("inferred-command-not-marked", codes)

    def test_validate_inferred_marker_requires_explicit_non_negated_source(self):
        module = load_script_module(VALIDATE, "validate_readme_for_marker_test")
        detail = {
            "command": "pytest",
            "source": "pyproject.toml",
            "inferred": True,
            "evidence": "[tool.pytest.ini_options]",
            "package_manager": None,
        }

        self.assertTrue(module.has_inferred_marker("pytest  # inferred from pyproject.toml", detail))
        self.assertTrue(module.has_inferred_marker("pytest  (inferred from [tool.pytest.ini_options])", detail))
        self.assertTrue(module.has_inferred_marker("pytest  // inferred from pyproject.toml", detail))
        self.assertTrue(module.has_inferred_marker("pytest  # 推断自 pyproject.toml", detail))
        self.assertFalse(module.has_inferred_marker("pytest inferred from pyproject.toml", detail))
        self.assertFalse(module.has_inferred_marker("pytest  # not inferred from pyproject.toml", detail))
        self.assertFalse(module.has_inferred_marker("pytest  # no inferred from pyproject.toml", detail))

    def test_validate_readme_rejects_inferred_marker_without_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            analysis = {
                "project_name": "tiny-python-lib",
                "repo_type": "library-sdk",
                "agent_content_strategy": "omit",
                "commands": ["pytest"],
                "command_details": [
                    {
                        "command": "pytest",
                        "source": "pyproject.toml",
                        "inferred": True,
                        "evidence": "[tool.pytest.ini_options]",
                        "package_manager": None,
                    }
                ],
                "suggested_sections": ["Overview", "Development"],
            }
            analysis_path = repo / "analysis.json"
            readme = repo / "README.md"
            analysis_path.write_text(json.dumps(analysis), encoding="utf-8")
            readme.write_text(
                """
# tiny-python-lib

Tiny Python Lib validates inferred marker source checks.

## Development

```bash
pytest  # inferred
```
""".strip(),
                encoding="utf-8",
            )

            result = run_script(VALIDATE, repo, "--readme", readme, "--analysis", analysis_path)
            issues = json.loads(result.stdout)
            codes = {issue["code"] for issue in issues["issues"]}

            self.assertIn("inferred-command-not-marked", codes)

    def test_validate_readme_accepts_marked_inferred_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            analysis = {
                "project_name": "tiny-python-lib",
                "repo_type": "library-sdk",
                "agent_content_strategy": "omit",
                "commands": ["pytest"],
                "command_details": [
                    {
                        "command": "pytest",
                        "source": "pyproject.toml",
                        "inferred": True,
                        "evidence": "[tool.pytest.ini_options]",
                        "package_manager": None,
                    }
                ],
                "suggested_sections": ["Overview", "Development"],
            }
            analysis_path = repo / "analysis.json"
            readme = repo / "README.md"
            analysis_path.write_text(json.dumps(analysis), encoding="utf-8")
            readme.write_text(
                """
# tiny-python-lib

Tiny Python Lib provides helpers for validating inferred README command handling.

## Development

```bash
pytest  # inferred from pyproject.toml
```
""".strip(),
                encoding="utf-8",
            )

            result = run_script(VALIDATE, repo, "--readme", readme, "--analysis", analysis_path)
            issues = json.loads(result.stdout)

            self.assertEqual(issues["issues"], [])

    def test_validate_readme_accepts_parenthetical_inferred_command_marker(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            analysis = {
                "project_name": "tiny-python-lib",
                "repo_type": "library-sdk",
                "agent_content_strategy": "omit",
                "commands": ["pytest"],
                "command_details": [
                    {
                        "command": "pytest",
                        "source": "pyproject.toml",
                        "inferred": True,
                        "evidence": "[tool.pytest.ini_options]",
                        "package_manager": None,
                    }
                ],
                "suggested_sections": ["Overview", "Development"],
            }
            analysis_path = repo / "analysis.json"
            readme = repo / "README.md"
            analysis_path.write_text(json.dumps(analysis), encoding="utf-8")
            readme.write_text(
                """
# tiny-python-lib

Tiny Python Lib validates parenthetical inferred markers.

## Development

```bash
pytest (inferred from pyproject.toml)
```
""".strip(),
                encoding="utf-8",
            )

            result = run_script(VALIDATE, repo, "--readme", readme, "--analysis", analysis_path)
            issues = json.loads(result.stdout)

            self.assertEqual(issues["issues"], [])

    def test_validate_readme_accepts_double_slash_inferred_command_marker(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            analysis = {
                "project_name": "tiny-python-lib",
                "repo_type": "library-sdk",
                "agent_content_strategy": "omit",
                "commands": ["pytest"],
                "command_details": [
                    {
                        "command": "pytest",
                        "source": "pyproject.toml",
                        "inferred": True,
                        "evidence": "[tool.pytest.ini_options]",
                        "package_manager": None,
                    }
                ],
                "suggested_sections": ["Overview", "Development"],
            }
            analysis_path = repo / "analysis.json"
            readme = repo / "README.md"
            analysis_path.write_text(json.dumps(analysis), encoding="utf-8")
            readme.write_text(
                """
# tiny-python-lib

Tiny Python Lib validates double-slash inferred markers.

## Development

```bash
pytest // inferred from pyproject.toml
```
""".strip(),
                encoding="utf-8",
            )

            result = run_script(VALIDATE, repo, "--readme", readme, "--analysis", analysis_path)
            issues = json.loads(result.stdout)

            self.assertEqual(issues["issues"], [])

    def test_validate_readme_accepts_chinese_inferred_command_marker(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            analysis = {
                "project_name": "tiny-python-lib",
                "repo_type": "library-sdk",
                "agent_content_strategy": "omit",
                "commands": ["pytest"],
                "command_details": [
                    {
                        "command": "pytest",
                        "source": "pyproject.toml",
                        "inferred": True,
                        "evidence": "[tool.pytest.ini_options]",
                        "package_manager": None,
                    }
                ],
                "suggested_sections": ["Overview", "Development"],
            }
            analysis_path = repo / "analysis.json"
            readme = repo / "README.md"
            analysis_path.write_text(json.dumps(analysis), encoding="utf-8")
            readme.write_text(
                """
# tiny-python-lib

Tiny Python Lib validates Chinese inferred markers.

## Development

```bash
pytest 推断自 pyproject.toml
```
""".strip(),
                encoding="utf-8",
            )

            result = run_script(VALIDATE, repo, "--readme", readme, "--analysis", analysis_path)
            issues = json.loads(result.stdout)

            self.assertEqual(issues["issues"], [])

    def test_validate_readme_flags_compound_and_inline_unknown_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            analysis = {
                "project_name": "tiny-lib",
                "repo_type": "library-sdk",
                "agent_content_strategy": "omit",
                "commands": ["npm test"],
                "command_details": [
                    {
                        "command": "npm test",
                        "source": "package.json:scripts.test",
                        "inferred": False,
                        "evidence": "vitest run",
                        "package_manager": "npm",
                    }
                ],
                "suggested_sections": ["Overview", "Development"],
            }
            analysis_path = repo / "analysis.json"
            readme = repo / "README.md"
            analysis_path.write_text(json.dumps(analysis), encoding="utf-8")
            readme.write_text(
                """
# tiny-lib

Tiny Lib validates README command extraction across prose and shell examples.

## Development

```bash
npm test && npm run publish
```

- Release with `npm run publish`.
""".strip(),
                encoding="utf-8",
            )

            result = run_script(VALIDATE, repo, "--readme", readme, "--analysis", analysis_path)
            issues = json.loads(result.stdout)
            codes = {issue["code"] for issue in issues["issues"]}

            self.assertIn("compound-command", codes)
            self.assertIn("unknown-command", codes)

    def test_validate_readme_flags_unknown_subcommand_inside_compound_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            analysis = {
                "project_name": "tiny-lib",
                "repo_type": "library-sdk",
                "agent_content_strategy": "omit",
                "commands": ["npm test"],
                "command_details": [
                    {
                        "command": "npm test",
                        "source": "package.json:scripts.test",
                        "inferred": False,
                        "evidence": "vitest run",
                        "package_manager": "npm",
                    }
                ],
                "suggested_sections": ["Overview", "Development"],
            }
            analysis_path = repo / "analysis.json"
            readme = repo / "README.md"
            analysis_path.write_text(json.dumps(analysis), encoding="utf-8")
            readme.write_text(
                """
# tiny-lib

Tiny Lib validates compound command subcommand checking.

## Development

```bash
npm test && npm run publish
```
""".strip(),
                encoding="utf-8",
            )

            result = run_script(VALIDATE, repo, "--readme", readme, "--analysis", analysis_path)
            issues = json.loads(result.stdout)
            codes = {issue["code"] for issue in issues["issues"]}

            self.assertIn("compound-command", codes)
            self.assertIn("unknown-command", codes)

    def test_validate_readme_flags_compound_without_spaces_and_unknown_subcommand(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            analysis = {
                "project_name": "tiny-lib",
                "repo_type": "library-sdk",
                "agent_content_strategy": "omit",
                "commands": ["npm test"],
                "command_details": [
                    {
                        "command": "npm test",
                        "source": "package.json:scripts.test",
                        "inferred": False,
                        "evidence": "vitest run",
                        "package_manager": "npm",
                    }
                ],
                "suggested_sections": ["Overview", "Development"],
            }
            analysis_path = repo / "analysis.json"
            readme = repo / "README.md"
            analysis_path.write_text(json.dumps(analysis), encoding="utf-8")
            readme.write_text(
                """
# tiny-lib

Tiny Lib validates compact compound command checking.

## Development

```bash
npm test&&npm run publish
```
""".strip(),
                encoding="utf-8",
            )

            result = run_script(VALIDATE, repo, "--readme", readme, "--analysis", analysis_path)
            issues = json.loads(result.stdout)
            codes = {issue["code"] for issue in issues["issues"]}

            self.assertIn("compound-command", codes)
            self.assertIn("unknown-command", codes)

    def test_validate_readme_flags_agentish_heading_when_agent_content_omitted(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            analysis = {
                "project_name": "tiny-lib",
                "repo_type": "library-sdk",
                "agent_content_strategy": "omit",
                "commands": [],
                "suggested_sections": ["Overview", "Usage"],
            }
            analysis_path = repo / "analysis.json"
            readme = repo / "README.md"
            analysis_path.write_text(json.dumps(analysis), encoding="utf-8")
            readme.write_text(
                """
# tiny-lib

Tiny Lib validates that agent-specific README sections are not added without evidence.

## Agent compatibility

Works with coding agents.
""".strip(),
                encoding="utf-8",
            )

            result = run_script(VALIDATE, repo, "--readme", readme, "--analysis", analysis_path)
            issues = json.loads(result.stdout)
            codes = {issue["code"] for issue in issues["issues"]}

            self.assertIn("agent-section-not-recommended", codes)

    def test_validate_readme_flags_agentish_claim_when_agent_content_omitted(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            analysis = {
                "project_name": "tiny-lib",
                "repo_type": "library-sdk",
                "agent_content_strategy": "omit",
                "commands": [],
                "suggested_sections": ["Overview", "Usage"],
            }
            analysis_path = repo / "analysis.json"
            readme = repo / "README.md"
            analysis_path.write_text(json.dumps(analysis), encoding="utf-8")
            readme.write_text(
                """
# tiny-lib

Tiny Lib validates that unsupported README claims are caught.

This project is optimized for coding agents.
""".strip(),
                encoding="utf-8",
            )

            result = run_script(VALIDATE, repo, "--readme", readme, "--analysis", analysis_path)
            issues = json.loads(result.stdout)
            codes = {issue["code"] for issue in issues["issues"]}

            self.assertIn("agent-section-not-recommended", codes)

    def test_validate_readme_requires_agent_doc_link_when_strategy_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            analysis = {
                "project_name": "shipit",
                "repo_type": "cli-devtool",
                "agent_content_strategy": "link-to-agent-doc",
                "documents": ["AGENTS.md"],
                "commands": [],
                "suggested_sections": ["Overview", "Usage", "Agent notes"],
            }
            analysis_path = repo / "analysis.json"
            readme = repo / "README.md"
            analysis_path.write_text(json.dumps(analysis), encoding="utf-8")
            readme.write_text(
                """
# shipit

Shipit validates that README files link to existing agent documentation when requested.

## Agent notes

Follow the repository agent instructions.
""".strip(),
                encoding="utf-8",
            )

            result = run_script(VALIDATE, repo, "--readme", readme, "--analysis", analysis_path)
            issues = json.loads(result.stdout)
            codes = {issue["code"] for issue in issues["issues"]}

            self.assertIn("missing-agent-doc-link", codes)

    def test_validate_readme_accepts_natural_agent_doc_link_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            analysis = {
                "project_name": "shipit",
                "repo_type": "cli-devtool",
                "agent_content_strategy": "link-to-agent-doc",
                "documents": ["AGENTS.md"],
                "commands": [],
                "suggested_sections": ["Overview", "Usage", "Agent notes"],
            }
            analysis_path = repo / "analysis.json"
            readme = repo / "README.md"
            analysis_path.write_text(json.dumps(analysis), encoding="utf-8")
            readme.write_text(
                """
# shipit

Shipit validates natural README links to agent-facing instructions.

## Agent notes

See [agent instructions](AGENTS.md).
""".strip(),
                encoding="utf-8",
            )

            result = run_script(VALIDATE, repo, "--readme", readme, "--analysis", analysis_path)
            issues = json.loads(result.stdout)

            self.assertEqual(issues["issues"], [])

    def test_validate_readme_rejects_agent_doc_link_missing_from_analysis_documents(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            analysis = {
                "project_name": "shipit",
                "repo_type": "cli-devtool",
                "agent_content_strategy": "link-to-agent-doc",
                "documents": ["CLAUDE.md"],
                "commands": [],
                "suggested_sections": ["Overview", "Usage", "Agent notes"],
            }
            analysis_path = repo / "analysis.json"
            readme = repo / "README.md"
            analysis_path.write_text(json.dumps(analysis), encoding="utf-8")
            readme.write_text(
                """
# shipit

Shipit validates that README links target existing analyzed agent docs.

## Agent notes

See [agent instructions](AGENTS.md).
""".strip(),
                encoding="utf-8",
            )

            result = run_script(VALIDATE, repo, "--readme", readme, "--analysis", analysis_path)
            issues = json.loads(result.stdout)
            codes = {issue["code"] for issue in issues["issues"]}

            self.assertIn("missing-agent-doc-link", codes)

    def test_validate_readme_flags_unverified_command_when_analysis_has_no_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            analysis = {
                "project_name": "tiny-notes",
                "repo_type": "general",
                "agent_content_strategy": "omit",
                "commands": [],
                "suggested_sections": ["Overview", "Usage"],
            }
            analysis_path = repo / "analysis.json"
            readme = repo / "README.md"
            analysis_path.write_text(json.dumps(analysis), encoding="utf-8")
            readme.write_text(
                """
# tiny-notes

Tiny Notes stores project notes with no declared automation commands.

## Usage

```bash
npm run build
```
""".strip(),
                encoding="utf-8",
            )

            result = run_script(VALIDATE, repo, "--readme", readme, "--analysis", analysis_path)
            issues = json.loads(result.stdout)
            codes = {issue["code"] for issue in issues["issues"]}

            self.assertIn("unverified-command", codes)

    def test_validate_readme_flags_fixed_audience_template_headings(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            analysis = {
                "project_name": "agent-pack",
                "repo_type": "plugin-agent-skill",
                "agent_content_strategy": "inline",
                "commands": [],
                "suggested_sections": ["Overview", "Usage", "Agent compatibility"],
            }
            analysis_path = repo / "analysis.json"
            readme = repo / "README.md"
            analysis_path.write_text(json.dumps(analysis), encoding="utf-8")
            readme.write_text(
                """
# agent-pack

Agent Pack bundles reusable skills for compatible coding agents.

## For Humans

Install and run the plugin.

## For Agents

Use the bundled skills.
""".strip(),
                encoding="utf-8",
            )

            result = run_script(VALIDATE, repo, "--readme", readme, "--analysis", analysis_path)
            issues = json.loads(result.stdout)
            codes = {issue["code"] for issue in issues["issues"]}

            self.assertIn("fixed-audience-template", codes)


if __name__ == "__main__":
    unittest.main()
