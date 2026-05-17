# General Repository README Guide

Use this guide when `analyze_repo.py` returns `general` or the repository is too early, small, mixed, or unusual to classify safely.

## Shape

Recommended section order:

1. `Overview`
2. `Usage`
3. `Project layout` when the repository has more than a few files
4. `Development` when commands or contribution workflow are present
5. `Contributing` when the repo accepts outside changes
6. `License`

Skip `Install` unless the repository has a real install step. Do not invent package-manager commands just because many READMEs have them.

## Human-Facing Content

Open with a concrete value statement:

- What this repository contains.
- Who it is for.
- The fastest safe action a new reader can take.

For small repositories, a short README is better than a padded one. Prefer a direct structure such as:

```markdown
# Project Name

One paragraph explaining what this repository is, why it exists, and who should use it.

## Usage

Specific steps, links, or commands that are present in the repository.

## Project layout

- `path/`: Why this path matters.

## License
```

## Agent-Facing Policy

Default to `omit` unless the analysis reports `inline` or `link-to-agent-doc`.

Use `link-to-agent-doc` when `AGENTS.md`, `CLAUDE.md`, or similar files already exist:

```markdown
## Development

Agent-specific editing and validation notes live in [AGENTS.md](AGENTS.md).
```

Use `inline` only when the repository itself is an agent-facing plugin, skill, prompt pack, automation, or benchmark and no better dedicated agent doc exists.

## Verification

Only document commands discovered from manifests, CI, or existing docs. If a command is inferred from a common convention, label it:

````markdown
```bash
python -m unittest  # inferred from tests/ directory
```
````

## Anti-Patterns

- Adding `For Human` and `For Agents` headings by default.
- Creating empty `Install`, `API`, or `FAQ` sections.
- Claiming package, CI, security, or support status not visible in repository facts.
- Turning a tiny notes repository into a full product README.
