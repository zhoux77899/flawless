# Infrastructure, DevOps, and Observability

Use for deployment tools, cloud-native services, observability, networking, gateways, databases, and operational platforms.

## Recommended Shape

1. Operational role and production caveats.
2. Install or deploy quick start.
3. Configuration.
4. Common operations.
5. Compatibility matrix.
6. Security, upgrades, governance.
7. Development and testing.

## Details That Matter

- Distinguish local demo, staging, and production usage.
- Surface credentials, clusters, migrations, and destructive operations.
- Link to production docs instead of duplicating them.
- For databases and storage, mention persistence and data-safety warnings.
- For observability, show one minimal signal or dashboard path when available.

## Agent Notes Policy

Prefer `link-to-agent-doc` when operational instructions exist. Inline only for agent-operated infrastructure integrations.

## Verify From Repo

- Docker, Helm, Terraform, Kubernetes, or compose files.
- Local run commands and integration test commands.
- Version compatibility and upgrade docs.
- Security policy.

## Avoid

- Production-safe claims based on local examples.
- Commands that mutate clusters or data without warnings.
- Casual performance claims.
