> Historical v0.1 evidence at the original source commit. See [current neutral-name/publication checks](PUBLICATION.md) for the migrated package, CLI, paths and source pins.

# MDP-02 offline research core v0.1 verification

Date: 2026-12-05, Asia/Kolkata. Full project status: IN PROGRESS. This packet qualifies the first offline core only.

- Python 3.12.12: **42 tests passed**, 95.75% statement coverage; >=90% gate passed.
- Python 3.13.4: **42 tests passed**, 95.75% coverage; >=90% gate passed.
- Locked lint/format checks and sdist/wheel builds passed. A freshly installed wheel ran its actual CLI outside the source repo in an isolated environment with only hash-locked runtime dependencies; smoke passed.
- Resolved runtime/development dependencies audited through hash-pinned uv export: no known vulnerabilities reported by pip-audit. This separately network-dependent advisory check is not proof of absence of defects.
- Five committed JSON Schemas match runtime models. Shared tests cover malformed/duplicate/nonfinite/oversized input, unknown rights, invalid policy/principal, pre-filtering denied payloads, hash tampering, UTC and publication/capture boundaries, explicit public-history mode, reproducible data hashes and redacted real CLI failures. Domain tests use independent expected values, including declared failure cases; examples are original synthetic fixtures.

Exact commands/exit codes: [commands](evidence/v0.1/commands.json). Raw [3.12](evidence/v0.1/py312.log), [3.13](evidence/v0.1/py313.log), [audit](evidence/v0.1/audit.log), [build](evidence/v0.1/build.log) and [isolated wheel](evidence/v0.1/isolated-wheel.log) logs are retained. [Implementation file hashes](evidence/v0.1/implementation-files.json) identify the tested worktree independently of this later evidence-only packet. Canonical file-map SHA-256: `dee44f846bf9832bd7633b4ca126e009be344e4ca82505999cd70705baae6258`. Wheel SHA-256: `48a872f038d0df66c5061042b6e6c2c794b7798e5519e697a1cfc9eb2abcc23b`. Fixture input/policy hashes are in `examples/MANIFEST.json`.

Initial development checks found a reference-test Decimal precision mismatch, closure/zip lint findings and an invalid pip-audit flag combination. The expected-value comparison now declares its numerical tolerance, the closure is explicit, adjacent zip truncation is explicit, and audits use fully hashed pinned requirement exports. Final gates above passed; original development logs are retained under the local YANTRIKA `.verification/mdp-v01` directory rather than relabeled as successful runs.

No hosted CI, external data/model inference, empirical market/model quality, raw-provider integration, graphical UI, production deployment or full-platform acceptance was established. The local policy/clock/normalized provenance assertions trust the operator. Remaining project gates and reproduction commands are in [SPEC](SPEC.md).
