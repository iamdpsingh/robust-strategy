# Robust Strategy

Build an independent strategy research and validation product that develops reproducible trading hypotheses and measures robustness instead of promising profitability.

**Independent standalone product** `QSP-03`. Repository: [robust-strategy](https://github.com/iamdpsingh/robust-strategy). Implementation status: **IN PROGRESS**. An independently runnable offline domain engine, strict library/CLI contracts, original financial reference tests and private research workspace are implemented. Full standalone acceptance remains open.

## Scope and independent use

Begin with a transparent deterministic baseline strategy and a separate independently implemented verifier. Add causal walk-forward validation, parameter stability and perturbation tests, explicit purging/embargo where label overlap requires them, and controlled model research only with frozen protocols. The backtesting engine is an optional versioned consumer/producer, not an absolute-path import or a required sibling database.

The product owns its source, data/model/run manifests, configuration, tests, releases and private state. It must be usable without ArthaVenture or another platform checkout. Other applications may consume explicitly versioned outputs or opt-in interfaces. Reuse targets do not own the product name or define its scope.

## Inputs and outputs

Inputs: Point-in-time universes/features, immutable train/validation/untouched evaluation snapshots; falsifiable hypothesis/specification; signal/decision/execution lags; position sizing and risk constraints; costs/fees/financing; explicit search space, seeds and complete trial registry.

Outputs: Versioned strategy artifacts and explanations, independent signal/order/accounting audits, walk-forward/regime/stress/cost-sensitivity evaluations, baseline comparisons with uncertainty, accepted/rejected candidate records and reproducible research reports.

## Engineering and implementation plan

Read [project plan](docs/PROJECT_PLAN.md), [proposed contracts](docs/CONTRACTS.md), [roadmap](docs/ROADMAP.md), [agent instructions](AGENTS.md), [contribution protocol](CONTRIBUTING.md) and [security boundaries](SECURITY.md). Shared details and component mappings live in [financial-platform-context](https://github.com/iamdpsingh/financial-platform-context).

The Python library, CLI, JSON schemas and locked environment are adopted for local offline research. Live provider, empirical production/model qualification and deployment remain open. The full advanced scope remains required; a thin demo or wrapper does not close standalone acceptance.

## Documentation checks

```sh
python3 tools/validate_docs.py
git diff --check
```

## Next implementation task

Walk-forward/regime panels, parameter/missingness/latency perturbations, independent promotion/rollback workflow and empirical out-of-sample qualification. Research acceptance never grants execution authority.

## Owner and license

Maintained by **Dhruv Pratap Singh**. [GitHub](https://github.com/iamdpsingh) · [LinkedIn](https://in.linkedin.com/in/dhruvpratapsingh30) · [Portfolio](https://iamdpsingh.vercel.app/). [MIT License](LICENSE) covers original code/documentation; third-party data/models/libraries retain their own terms.

## Run independently

```sh
uv sync --locked --python 3.12
uv run --locked robust-strategy run --file examples/request.json --policy examples/policy.json --principal researcher --format markdown
```

Causal long/flat moving-average trend/reversion candidates; frozen chronological train/validation/holdout with embargo, all-trial records, independent Fraction-based timing/cost verifier, cost/stress sensitivity, bootstrap uncertainty and persistent holdout admission. Scientific model estimates declare limitations; passing mechanics is not evidence of investment returns. Examples are original synthetic software fixtures. See [runtime contracts](docs/RUNTIME.md).

## Durable private runs

Formal platform component **94**; alias QSP-03. [Workspace guide](docs/WORKSPACE.md) covers private run history, actor-bound idempotency, integrity verification, retention/purge and signed backup/restore. [Current acceptance and remaining work](docs/FINTECH_ACCEPTANCE.md) distinguishes passing local checks from full-product qualification.

## Paper strategy lifecycle

[Review, promote and roll back a paper research candidate](docs/PAPER_LIFECYCLE.md) with a separately pinned signer.
