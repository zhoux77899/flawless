# Plugins, Extensions, and Agent Skills

Use for Agent Skills, Claude Code plugins, Codex plugins, MCP servers, editor extensions, and host integrations.

## Recommended Shape

1. What host or agent the plugin supports.
2. Installation or loading flow.
3. Invocation examples.
4. Capability summary.
5. Repository layout.
6. Compatibility and permissions.
7. Validation and development.

## Details That Matter

- Keep shared behavior in open instruction files such as `SKILL.md`.
- Put platform-specific metadata in host-specific manifests.
- Document namespaced invocation exactly.
- Link to skill files and references for maintainers.
- Explain required tools or connectors.

## Agent Notes Policy

Default to `inline`; the README is part of the product onboarding for humans and agents. Keep inline content concise and link to deeper files.

## Verify From Repo

- Manifest names and paths.
- Skill names and descriptions.
- Slash commands, namespaced commands, or activation syntax.
- Validation commands.

## Avoid

- Making Codex-only or Claude-only claims for shared skills.
- Duplicating full `SKILL.md` content in README.
- Hiding permissions or connector requirements.
