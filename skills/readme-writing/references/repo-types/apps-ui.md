# Applications and UI Projects

Use for web, mobile, desktop, self-hosted, and visual interface projects.

## Recommended Shape

1. Product purpose and target users.
2. Screenshot, demo, or hosted docs link when available.
3. User install or deployment path.
4. Local development setup.
5. Configuration and environment variables.
6. Architecture or package layout.
7. Testing, deployment, contributing, security, license.

## Details That Matter

- Separate end-user usage from contributor setup.
- Use screenshots only when assets exist.
- Keep environment variable names exact.
- Distinguish production deployment from local dev server.
- For mobile/desktop, document OS prerequisites, simulators, signing, and packaging only when discoverable.

## Agent Notes Policy

Usually `omit` or `link-to-agent-doc`. Inline only if agent integration is a primary product feature.

## Verify From Repo

- Dev server, build, test, and migration commands.
- App entrypoints and package boundaries.
- Screenshot/demo assets.
- Deployment manifests and environment examples.

## Avoid

- Marketing-only first screens.
- One-size-fits-all setup that mixes Docker, local dev, and production.
- Agent sections that duplicate ordinary development commands.
