# Research: Infrastructure, Security, and Protocols

Representative repositories:

- kubernetes/kubernetes
- helm/helm
- hashicorp/terraform
- ansible/ansible
- prometheus/prometheus
- envoyproxy/envoy
- istio/istio
- cilium/cilium
- docker/compose
- caddyserver/caddy
- traefik/traefik
- redis/redis
- ClickHouse/ClickHouse
- duckdb/duckdb
- aquasecurity/trivy
- gitleaks/gitleaks
- trufflesecurity/trufflehog
- hashicorp/vault
- ethereum/go-ethereum
- hyperledger/fabric

Reusable README moves:

- Define operational scope before commands.
- Separate local demo from production.
- Link to production docs, upgrade docs, and security policy.
- Add warnings around credentials, clusters, migrations, and data.
- For protocols, identify network/testnet/localnet assumptions.

Anti-patterns:

- Presenting local quick starts as production guidance.
- Unqualified security or performance claims.
- Omitting destructive-operation warnings.

Verify from this repo:

- Deployment manifests and config examples.
- Security/disclosure docs.
- Integration, fuzz, or localnet commands.
- Version compatibility.
