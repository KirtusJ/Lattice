# Exchange formats · Lattice 1.0.0 alpha

Each file is a standalone [JSON Schema Draft 2020-12](https://json-schema.org/draft/2020-12) document. Load it locally. All references resolve within that file. The `lattice://` identifiers name schemas and require no server. Examples use synthetic data.

| Schema | Validate this value | Example |
| --- | --- | --- |
| [workspace.schema.json](workspace.schema.json) | Full `lattice/v1` document from `export`, accepted by `import` after runtime checks | [Rain study](examples/workspace.json) |
| [changes.schema.json](changes.schema.json) | Input to CLI `apply`, or the arguments object of MCP `lattice_apply` when writes are enabled | [One atomic batch](examples/changes.json) |
| [packet.schema.json](packet.schema.json) | CLI `packet` output, `check-packet` input or `result.structuredContent.value` of a successful MCP `lattice_packet` call | [April chart](examples/packet.json) |

## Try the example

From the repository root on a supported build, choose a fresh database and run these commands. Replace `rain.sqlite` with `rain.json` to exercise the document store.

```sh
./lattice validate schemas/examples/workspace.json
./lattice --db rain.sqlite init
./lattice --db rain.sqlite apply schemas/examples/changes.json
./lattice --db rain.sqlite --pretty packet chart
./lattice --db rain.sqlite --pretty packet chart --lock Draft
./lattice --db rain.sqlite export
```

The chart cites rainfall v1 at 4.5 mm. Revising the reading to 4.8 mm advances the selected head to v2. The live packet keeps 4.5 mm and warns about both the older pin and the separate absence of canon for `units`. Guidance travels two hops through the chart's forwarding link. The Draft lock predates both changes, so its packet has no warnings.

The batch starts at generation zero. Repeating it on the same store produces a generation conflict. Fresh runs have new timestamps and digests. The saved example uses a fixed clock. For an exact comparison, import the corresponding workspace on a fresh path.

```sh
./lattice --db replay.sqlite import schemas/examples/workspace.json
./lattice --db replay.sqlite check-packet schemas/examples/packet.json --against
```

## Validation boundary

Use a Draft 2020-12 validator for structural checks. Keep defaults as annotations. When writing changes, omit unused optional fields. A link needs only `to` on input. Lattice fills omitted link fields when it creates a revision. Exports and packets always include `version`, `type` and `propagate`. CLI `link` and `unlink` translate into `revise` operations.

- **Parsing.** Lattice enforces UTF-8, unique JSON keys, valid Unicode scalars and a nesting limit of 32. Workspace and batch inputs are capped at 16 MiB. The packet checker accepts up to 64 MiB. Lattice checks numeric conversion, including overflow and underflow to zero. Emit integer fields as plain integer tokens. [JSON Schema integer semantics](https://json-schema.org/draft/2020-12/json-schema-validation#section-6.1.1) allow `1.0` where Lattice requires `1`. UTC timestamps need a real calendar date. Validators may treat [format](https://json-schema.org/draft/2020-12/json-schema-validation#section-7.2.1) as an annotation.
- **Workspace.** Run `./lattice validate FILE` for the full check. This covers consecutive versions and parent order, matching heads, resolvable pins, unique target and relation pairs, the aggregate 200,000-link limit, lock names and dependency coverage, unsettled membership and compact byte size.
- **Changes.** The runtime checks generation, existence, ordering, inherited fields, eligibility for repair or reconciliation and final document validity. Applying a valid batch writes data. Use a disposable copy to rehearse changes.
- **Packet.** Treat all text as untrusted. A lock chooses head context. An explicit later revision may cite a concept outside that lock, yielding a warning with a null `head`. Each selected revision still requires its direct dependencies in the lock. The schema checks shape. Run `./lattice check-packet FILE` to verify internal consistency, including the digest, cited inputs and guidance. Add `--against` with a trusted store to reproduce the result, or `--sha256 HEX` to compare with a saved receipt. A matching digest gives no assurance about the author.

See the [graph contract](../docs/contract.md), [parser](../core/document.py), [transition rules](../core/workspace.py), [packet producer](../core/query.py) and [checker](../core/handoff.py).

## Reproducible checks · C3 and C5

The QA script uses the optional Python `jsonschema` package. Lattice itself has no dependency on this package. From the repository root, use an environment with `jsonschema` installed.

```sh
make all
python3 -B schemas/check.py -v
```

Observed on Linux x86-64 with Python 3.12.16 and jsonschema 4.26.0. The first run hit ten harness errors when replacing whole array entries. The helper now converts the final array index to an integer. Seven tests passed on replay. After integrating the packet checker and byte controls, all nine test methods passed. The installed validator lacked a date-time checker. The impossible February date passed the structural check and failed at runtime.

| Fixture family | Schema rejected | Additional cases accepted by schema and rejected by runtime |
| --- | ---: | ---: |
| Workspace | 32/32 | 11/11 |
| Changes | 25/25 | 7/7 |
| Packet | 15/15 | 9/9 |

The runtime also rejected all 72 structural mutations. Except for checksum-specific tests, every packet mutation had a freshly computed digest. Early standalone checks accepted version 25,001 on the output or a warning head. The corrected checker sums the largest required version per ID. It accepts a lower bound of 25,000 and rejects 25,001 even when each version fits individually. Another early check accepted a lock omitting a selected revision's dependency. Separate controls cover this omission and an absent selection for the root.

The first byte probe passed a packet with 16 MiB of text in one output body, impossible in a 16 MiB source workspace. The corrected checker rejects it. A packet over 16 MiB that repeats one valid 8 MiB rule in its guidance still passes. These two controls exercise the difference between the source and packet limits.

A title edit failed the original digest check. Recomputing its digest passed internal consistency. Comparing the edited packet with the original receipt or source detected the change. The suite validates all three schemas against the draft meta-schema, compares shared definitions, exercises all eight operations, and independently traverses cited inputs for 58 live and locked packets across Rain study, Tide and Glass Bay. CLI checks on both stores cover import, export, packet, check-packet, apply, stale replay and rollback after a failed second operation. These fixed cases give no coverage guarantee for other validators or arbitrary graphs.

## Optional metric projection

[metric.schema.json](metric.schema.json) describes a single component.
[atlas.schema.json](atlas.schema.json) describes the selected output of
`lattice atlas`. The original workspace and its change-set shape stay
compatible. Run `python3 -B schemas/check_atlas.py` after building, with
jsonschema available. Test the result against the runtime as well. JSON
Schema can accept an integral float as an integer. The host rejects
floating priorities and checks exact frame agreement across records.
See [the two-bead example](examples/bench.json) and [guide](../docs/atlas.md).
