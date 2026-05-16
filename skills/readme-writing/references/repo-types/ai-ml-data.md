# AI, ML, Data, and Benchmarks

Use for model, training, inference, evaluation, RAG, agent app, dataset, and benchmark repositories.

## Recommended Shape

1. Task, model/data scope, and intended use.
2. Install with hardware or provider prerequisites.
3. Quick start for inference, training, evaluation, or data access.
4. Model/data artifacts and expected outputs.
5. Evaluation protocol, benchmarks, citations.
6. Limitations, safety, privacy, license.
7. Development and reproducibility.

## Details That Matter

- Separate model use, training, and evaluation paths.
- State GPU, accelerator, provider, or API-key requirements only when supported by files.
- Link to model cards, data cards, papers, and licenses.
- Mark expensive or long-running commands.
- For RAG/agent apps, document local versus hosted modes and provider configuration.

## Agent Notes Policy

Use `omit` for normal ML repos. Use `inline` for agent products or prompt/evaluation frameworks where agents are the main user. Link to existing agent docs if present.

## Verify From Repo

- Checkpoint, dataset, and cache paths.
- Script names and config files.
- Benchmark numbers and citations.
- Required secrets or API providers.

## Avoid

- Unsupported SOTA claims.
- Benchmark tables without reproduction path.
- Hiding privacy or cost implications.
