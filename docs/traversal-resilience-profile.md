# Traversal Resilience Profile v1

This profile tests how an SDK traverses a catalog when a linked child fails.
It defines SDK behavior. It does not add rules to the Portolan specification.

The existing `collections` and `items_recursive` operations remain strict. A
failed linked document makes those operations fail as before. The
`collections_tolerant` and `items_recursive_tolerant` operations keep results
from independent branches and return structured diagnostics.

## Response

A successful tolerant response contains these fields:

- `profile_version`: `1`;
- `entries`: collections in deterministic discovery order;
- `diagnostics`: failures in deterministic discovery order;
- `complete`: `false` when any branch was omitted.

Each diagnostic contains a stable code, the affected reference, its parent,
the `read_child` operation, and a readable message. References must omit user
information, query strings, and fragments.

A root read or parse failure remains an error. It never becomes a successful
partial response.

## Cases

The ten cases cover strict regression, a missing child, malformed JSON, a
nested failure, total child failure, an empty catalog, root failure, and a
cycle. They also cover strict and tolerant recursive item traversal. Fixtures
use local files and require no public network service.

Traversal budgets and reference allowlists remain SDK configuration. SDK tests
must cover those controls. This profile does not require identical public API
names or option types.

## Run the profile

```sh
portolan-conformance run \
  --profile traversal-resilience \
  --adapter '/path/to/sdk-adapter' \
  --report traversal-resilience-report.json
```

Use `rashid` for complete catalog validation. This profile does not validate
catalog conformance.
