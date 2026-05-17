# Audience Policy

README files should help the expected reader take the next action. Do not force separate `For Human` and `For Agents` headings.

## Strategy Values

Use the `agent_content_strategy` from `analyze_repo.py` unless repository evidence strongly contradicts it.

- `omit`: Do not add an agent-specific README section. Use normal human-facing documentation.
- `link-to-agent-doc`: Add a short "Agent notes" or "Development notes" line that links to `AGENTS.md`, `CLAUDE.md`, or similar.
- `inline`: Include concise agent-facing details in README because the repository is itself an agent plugin, skill, automation, or integration.

## When To Inline Agent Content

Inline only when one or more is true:

- The repository is an Agent Skill, plugin, MCP server, automation, or coding-agent integration.
- The user explicitly asks for agent-facing README content.
- Existing README already has agent usage/install instructions that should be preserved.
- There is no separate agent instruction file and agent invocation is a primary product feature.

Inline content should be short and operational:

- Supported agents or hosts.
- Installation or invocation command.
- Skill/plugin layout.
- Validation commands.
- Boundaries between shared behavior and platform-specific metadata.

## When To Link Instead

Link to existing agent docs when:

- `AGENTS.md`, `CLAUDE.md`, or another agent instruction file exists.
- Agent guidance is long, operational, or likely to change independently.
- The README's main audience is end users or contributors.

Use one concise section:

```markdown
## Agent notes

Coding agents should read [AGENTS.md](AGENTS.md) before editing this repository.
```

## When To Omit

Omit agent-specific content when:

- The project is a normal library, app, CLI, dataset, or docs repo.
- Agent guidance would duplicate ordinary development commands.
- No agent-specific installation or safety constraints exist.

Do still make the README agent-friendly by using accurate commands, clear paths, and links to contribution docs.
