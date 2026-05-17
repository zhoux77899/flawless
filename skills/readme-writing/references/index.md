# README Writing References

Use this index for progressive disclosure. Load only the files relevant to the repository being documented.

## Start Here

- `audience-policy.md`: Decide whether agent-facing content belongs in README, should be linked, or should be omitted.
- From the repository root, run `python skills/readme-writing/scripts/analyze_repo.py <repo> --format json --output <analysis.json>` before choosing a repo-type guide.

## Repo-Type Guides

- `repo-types/libraries-sdks.md`: Libraries, frameworks, packages, SDKs, language packages.
- `repo-types/cli-devtools.md`: CLIs, developer tools, package managers, formatters, test runners.
- `repo-types/apps-ui.md`: Web, mobile, desktop, self-hosted applications, UI frameworks.
- `repo-types/ai-ml-data.md`: AI/ML projects, models, RAG apps, datasets, benchmarks.
- `repo-types/infra-devops.md`: Infrastructure, DevOps, observability, deployment, networking.
- `repo-types/docs-learning.md`: Awesome lists, curricula, tutorials, learning paths, docs sites.
- `repo-types/plugins-agent-skills.md`: Agent skills, plugins, extensions, integrations.
- `repo-types/security-protocols.md`: Security tools, privacy tools, blockchain, protocols.
- `repo-types/general.md`: Fallback for small, mixed, early-stage, or hard-to-classify repositories.

## Repo Type Mapping

| `repo_type` | Read this repo-type guide | Read this research file when examples help |
| --- | --- | --- |
| `library-sdk` | `repo-types/libraries-sdks.md` | `research/libraries-and-tools.md` |
| `cli-devtool` | `repo-types/cli-devtools.md` | `research/libraries-and-tools.md` |
| `app-ui` | `repo-types/apps-ui.md` | `research/apps-and-ui.md` |
| `ai-ml-data` | `repo-types/ai-ml-data.md` | `research/ai-data-and-agents.md` |
| `infra-devops` | `repo-types/infra-devops.md` | `research/infra-security-protocols.md` |
| `docs-learning` | `repo-types/docs-learning.md` | `research/docs-learning-and-templates.md` |
| `plugin-agent-skill` | `repo-types/plugins-agent-skills.md` | `research/ai-data-and-agents.md` |
| `security-protocols` | `repo-types/security-protocols.md` | `research/infra-security-protocols.md` |
| `general` | `repo-types/general.md` | Use the nearest matching research file only if the README needs examples. |

## Research Files

Read these only for examples, reusable moves, and anti-patterns:

- `research/libraries-and-tools.md`
- `research/apps-and-ui.md`
- `research/ai-data-and-agents.md`
- `research/infra-security-protocols.md`
- `research/docs-learning-and-templates.md`

## Selection Rule

Use the primary `repo_type` from `analyze_repo.py`. Add a second guide only when the README must serve two different onboarding paths, such as a library with a CLI or an AI app that ships both a model and a hosted UI.
