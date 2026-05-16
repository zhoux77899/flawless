# Flawless

Flawless is a cross-agent plugin skills repository. It packages reusable Agent Skills for tools such as Claude Code and Codex while keeping the core skill instructions in the open `SKILL.md` format.

## Available Skills

### `/flawless:readme-writing`

Create or improve repository README files using repository analysis, type-specific guidance, and optional agent-facing notes.

The skill does not force a universal README structure. It decides whether agent-facing content should be omitted, linked to `AGENTS.md`/`CLAUDE.md`, or inlined based on repository type and existing project files.

The skill is implemented at `skills/readme-writing/SKILL.md`. Type-specific guidance, audience policy, and research examples live in `skills/readme-writing/references/`.

## Claude Code

Claude Code discovers plugin skills from the plugin root and namespaces them with the plugin name. This repository includes `.claude-plugin/plugin.json` with `name: "flawless"` and `skills: "./skills/"`.

After installing or loading this repository as a Claude Code plugin, invoke:

```text
/flawless:readme-writing
```

Claude Code reads the shared `SKILL.md` and references. It does not depend on `skills/readme-writing/agents/openai.yaml`.

## Codex

Codex discovers this repository through `.codex-plugin/plugin.json`, also named `flawless`, with the same `./skills/` directory.

`skills/readme-writing/agents/openai.yaml` is intentionally included for OpenAI/Codex product metadata such as display name, short description, default prompt, and implicit invocation policy. It is not the source of the skill logic.

The cross-agent rule is simple: core behavior belongs in `SKILL.md` and `references/`; platform-specific metadata belongs in each platform's manifest or metadata files.

## Repository Layout

```text
.claude-plugin/plugin.json
.codex-plugin/plugin.json
skills/
  readme-writing/
    SKILL.md
    agents/openai.yaml
    scripts/
      analyze_repo.py
      validate_readme.py
    references/
      index.md
      audience-policy.md
      repo-types/
      research/
```

## Design Principle

Flawless skills should work across compatible agents. Avoid placing essential instructions exclusively in platform-specific files. If a human or another agent needs the behavior, put it in the shared skill body or a directly linked reference.
