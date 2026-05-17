# Libraries, Frameworks, SDKs

Use for packages consumed by other code: libraries, frameworks, SDKs, language packages, ORMs, and API clients.

## Recommended Shape

1. Project name and one-sentence value.
2. Install.
3. Quick start with the smallest useful code example.
4. Core concepts or API surface.
5. Examples and recipes.
6. Compatibility, versioning, and migration notes.
7. Development, contributing, security, license.

## Details That Matter

- Show one example that imports the real package name.
- Separate user install commands from contributor setup commands.
- Link to API reference, docs site, examples, changelog, and migration guide when they exist.
- Mention supported runtimes and versions only when discoverable from manifests or docs.
- Include auth setup for SDKs, but do not invent environment variable names.

## Agent Notes Policy

Default to `omit`. If `AGENTS.md` exists, link to it under development/contributing. Inline agent content only for SDKs whose primary product is an agent integration.

## Verify From Repo

- Package name and install method.
- Exported entrypoints and example files.
- Test/build/typecheck commands.
- Supported versions and license.

## Avoid

- API examples that do not compile.
- Benchmark or stability claims not present in the repo.
- Exhaustive API docs inside README when docs already exist.
