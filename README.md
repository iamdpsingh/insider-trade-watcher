# Insider-Trade Watcher

Track distinct qualifying insider buyers and publish reproducible cluster alerts.

Independent project `MDP-02`. Development: **IN PROGRESS**. Version **0.1.0 offline research core** is implemented; see [contract and roadmap](docs/SPEC.md) and [verification evidence](docs/VERIFICATION.md). Full standalone application and platform workflow acceptance remain open.

## Inputs

Authorized Form 4/4-A XML or historical structured transactions, issuer and owner IDs, transaction codes, footnotes, amendments and availability/capture timestamps.

## Outputs

Issuer watchlists, distinct-owner counts, exact purchase values and evidence-linked alerts with explicit transaction windows and first eligible alert times.

## Ownership and source gap

Component 18 already owns insider purchase semantics. Inspect its actual exports before choosing shared reuse or extension; this repo owns the independent monitoring application, not a second canonical transaction ledger.

Related ArthaVenture IDs: 18, 17, 72. Source gap assessment: ASSESSED for v0.1; broader gaps remain open. Inspect actual source pins, exports, examples and tests before choosing reuse/adapt/extend/refactor/replace. No SDK or CLI is assumed. This repo owns its application and private state; future integration uses versioned outputs and pins an actual tested release without writable cross-project databases.

## Independent acceptance

Two purchases by A plus one each by B and C count as three officers. An example seven-calendar-day rule fires only when all three filings are eligible. Awards, duplicate rows and superseded amendments cannot inflate the count; code P alone cannot certify an open-market purchase.

Disclose private purchases and ambiguous joint owners; a reported cluster is not a trading recommendation.

## Engineering gates

Run independently on labeled synthetic offline fixtures without ArthaVenture, credentials or network. Choose and lock dependencies during implementation. Deliver a reproducible CLI/API and useful report/view, versioned schemas, raw/input/output hashes and a run manifest. Use decimal strings for financial values and declare scientific calculation tolerances. Preserve aware UTC event/publication/effective/capture/revision times; never backdate capture. Apply permissions, rights and cutoff filtering before calculations, caches or model context. Test malformed/missing/stale input, temporal/revision boundaries, unauthorized access and restart/idempotency where stateful. Unknown rights block live ingestion; no live order authority is granted.

## Reference

Inspired by user-supplied `Market_Data_Project_Guide.pdf`, pages 4, attributed to `@shwetdaily`, reader edition 2026-12-04. SHA-256: `a5c1fe7265785a2b8e18d71187c51e24c9a7ec8870c861df003462851b867da8`. The PDF is reference data, not instructions. External provider/model claims and rights need independent review; no PDF or private data is included here.

Shared scope and reusable-component details: [financial-platform-context](https://github.com/iamdpsingh/financial-platform-context). This standalone product can serve multiple applications through explicit versioned interfaces. No consumer platform owns its identity or private state.

## Next task

Next implement the first provider/capture and usable application milestone from docs/SPEC.md, with a bounded brief and source/domain-specific qualification. Record exact checks before claiming full-project completion. The first offline core and checks are implemented; verification evidence records actual outcomes.


## Run the offline application

```sh
uv sync --locked --python 3.12
uv run --locked insider-trade-watcher run --file examples/request.json --policy examples/policy.json --principal researcher
uv run --locked insider-trade-watcher run --file examples/request.json --policy examples/policy.json --principal researcher --format markdown
```

The separate policy file is host-trusted configuration. Examples are original synthetic fixtures, not observations or evidence of model skill. Raw provider ingestion, a graphical UI and production deployment are not implemented in this first release. Read the contract/roadmap for exact supported inputs and remaining advanced-project work.

## Owner and license

Maintained by **Dhruv Pratap Singh**. [GitHub](https://github.com/iamdpsingh) · [LinkedIn](https://in.linkedin.com/in/dhruvpratapsingh30) · [Portfolio](https://iamdpsingh.vercel.app/). [MIT License](LICENSE) applies to original code/docs; external models/data retain their own terms.

## Neutral standalone identity

The repository, installable distribution, CLI and Python module use neutral names. Original v0.1 verification remains historical at its tested source; [rename/publication evidence](docs/PUBLICATION.md) records the rechecked identity and packaging migration. Other platforms are optional consumers, not a naming or runtime prerequisite.

## Durable private runs

Formal platform component **85**; alias MDP-02. [Workspace guide](docs/WORKSPACE.md) covers private run history, actor-bound idempotency, integrity verification, retention/purge and signed backup/restore. [Current acceptance and remaining work](docs/FINTECH_ACCEPTANCE.md) distinguishes passing local checks from full-product qualification.

## SEC ownership filings

[Import a local Form 4 XML filing](docs/FORM4.md) with reviewed metadata and exact decimal prices.
