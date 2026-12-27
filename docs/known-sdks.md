# Known SDKs

Each SDK owns its public API and conformance adapter.
The adapter delegates requests to the SDK implementation.
It must not contain fixture-specific results.

`portolan-conformance` defines the behavioral profiles and test cases.
It does not build or test every SDK from this repository.
Each SDK pins a conformance revision in its own CI workflow.

## SDK status

All five SDK release candidates use the current `v0.8.0` contract.

| SDK | Revision | Contract | Read | Resource resolution | Compatibility | Write | Traversal | Metadata validation | Local command |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| [`portolan-python`](https://github.com/geoverse-dev/portolan-python) | `v1.0.0rc6` | `v0.8.0` | 31/31 | 12/12 | 6/6 | 56/56 | 10/10 | Use Rashid | `make check-conformance` |
| [`portolan-java`](https://github.com/geoverse-dev/portolan-java) | `v1.0.0-RC6` | `v0.8.0` | 31/31 | 12/12 | 6/6 | 56/56 | 10/10 | 8/8 | `make check-conformance` |
| [`portolan-typescript`](https://github.com/geoverse-dev/portolan-typescript) | `v1.0.0-rc.4` | `v0.8.0` | 31/31 | 12/12 | 6/6 | 56/56 | 10/10 | 8/8 | `make conformance` |
| [`portolan-rust`](https://github.com/geoverse-dev/portolan-rust) | `v1.0.0-rc.3` | `v0.8.0` | 31/31 | 12/12 | 6/6 | 56/56 | 10/10 | 8/8 | `make conformance` |
| [`portolan-c`](https://github.com/geoverse-dev/portolan-c) | `v1.0.0-rc.3` | `v0.8.0` | 31/31 | 12/12 | 6/6 | 56/56 | 10/10 | 8/8 | `make conformance` |

A profile pass applies only to the cases in the pinned conformance revision.
It does not prove full Portolan catalog conformance.
Use [`rashid`](https://github.com/portolan-sdi/rashid) to validate a catalog.

## Cross-SDK acceptance checkpoint

[`portolan-sdk-acceptance v0.1.0`](https://github.com/geoverse-dev/portolan-sdk-acceptance/releases/tag/v0.1.0)
records the first versioned cross-SDK checkpoint for this matrix. It pins all
five SDK revisions in the table to Conformance `v0.8.0`. Its central workflow
passed 607 applicable cases with no failures on December 26, 2026.

Acceptance is an internal orchestration tool. It is not published as a package,
does not define normative behavior, and does not replace Conformance or Rashid.

## Validate portolan-python

Install the SDK development dependencies.
The Make target downloads `portolan-conformance` version `v0.8.0` with `uvx`.
Then it runs:

```bash
make check-conformance
```

The target runs Read, Resource Resolution, Compatibility, Write, and Traversal
Resilience profiles through
`tests/conformance_adapter.py`.
It writes one JSON report for each profile.

The read profile has 31 cases.
It covers nested items, redirects, strict JSON types, cycles, and duplicate IDs.
Resource Resolution has 12 deterministic HTTP cases.
Compatibility has six Portolan 0.2.0 and 0.3.0 read cases.
Write Profile v1.3 has 56 cases.
It covers deterministic plans, round trips, complete structural links, and
required caller-managed `README.md` and `AGENTS.md` files for every catalog and
collection. Python `v1.0.0rc6`, Java `v1.0.0-RC6`, TypeScript
`v1.0.0-rc.4`, Rust `v1.0.0-rc.3`, and C `v1.0.0-rc.3` implement this profile.
Neither profile validates a catalog against the Portolan specification.
Python applications use Rashid for normative validation.
`portolan-python` does not duplicate Rashid's rules.

Use the individual targets to run one profile:

```bash
make check-conformance-read
make check-conformance-resource-resolution
make check-conformance-compatibility
make check-conformance-write
make check-conformance-traversal-resilience
```

Override the runner or report path when required:

```bash
make check-conformance \
  CONFORMANCE='uv run --project ../portolan-conformance portolan-conformance' \
  CONFORMANCE_REPORT=/tmp/portolan-python-read.json \
  CONFORMANCE_WRITE_REPORT=/tmp/portolan-python-write.json
```

`make check-conformance-all` is an explicit alias for the same five-profile check.

## Validate portolan-java

Install Java 17 and Maven.
The Make target downloads `portolan-conformance` version `v0.8.0` with `uvx`.
Then it runs:

```bash
make check-conformance
```

The target builds the test adapter and runs all six supported profiles.
It writes these reports:

- `target/portolan-conformance-read.json`
- `target/portolan-conformance-resource-resolution.json`
- `target/portolan-conformance-compatibility.json`
- `target/portolan-conformance-metadata.json`
- `target/portolan-conformance-write.json`
- `target/portolan-conformance-traversal-resilience.json`

Use the individual targets to run one profile:

```bash
make check-conformance-read
make check-conformance-resource-resolution
make check-conformance-compatibility
make check-conformance-metadata
make check-conformance-write
make check-conformance-traversal-resilience
```

Override the runner when required:

```bash
make check-conformance \
  CONFORMANCE='uv run --project ../portolan-conformance portolan-conformance'
```

`make check-conformance-all` is an explicit alias for the same six-profile check.

## Validate the TypeScript release

TypeScript `v1.0.0-rc.4` pins the `v0.8.0` contract.

Run its complete contract:

```bash
make conformance
```

Install the published package with:

```bash
npm install @geoverse-dev/portolan@next
```

## Validate the Rust release

Rust `v1.0.0-rc.3` pins the `v0.8.0` contract.

Run its complete contract:

```bash
make conformance
```

Install the published crate with:

```bash
cargo add portolan-rust@1.0.0-rc.3
```

## Validate the C release

Portolan C `v1.0.0-rc.3` pins the `v0.8.0` contract.

Run the complete C contract:

```bash
make conformance
```

The command runs all six profiles. The C adapter invokes the exported C ABI.
The C implementation delegates domain behavior to `portolan-rust 1.0.0-rc.3`
from crates.io.

Portolan C publishes a Linux x86-64 archive from its
[`v1.0.0-rc.3` release](https://github.com/geoverse-dev/portolan-c/releases/tag/v1.0.0-rc.3).
Run Conformance from the corresponding tagged source checkout because adapters
and test fixtures are development tools, not SDK runtime dependencies.

## Add another SDK

Implement an executable adapter in the SDK repository.
Keep the adapter outside the SDK runtime dependencies.
Add a `check-conformance` target to the SDK build.
Pin a conformance revision in the SDK CI workflow.
Run each supported profile and upload its JSON report.
Add the SDK to the status table after its CI passes.
