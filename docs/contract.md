# B1 · a portable graph contract

**A file contains a workspace.** The exchange unit is UTF-8 JSON. Use it on stdin, disk or as a tool result. The server does not follow URLs, resolve file paths in records or execute imported text. Machine interfaces use the same revision identifiers. A short ID identifies a concept, and the ordered pair of ID and version identifies a snapshot. IDs are case-sensitive ASCII slugs. Versions are consecutive positive integers within a concept. Exact snapshots survive changing heads.

## Representation

A lattice/v1 document holds format, name, generation, revisions, heads and locks. Generation is a nonnegative optimistic concurrency token scoped to one store. Revisions appear in creation order. Heads map each concept ID to one selected version. A lock records its name, timestamp and head map, allowing later comparison and selection without destroying newer revisions. All links must resolve within the document.

A snapshot records id, version, parent (a smaller version or null for v1), title, kind, role, body, author, created, facts, components, payload, links and rules. Timestamps are UTC. Facts are named values. Components are an ordered list of JSON objects. Payload can be any supported JSON value including null. Rules contain use and avoid lists. Only Protocol records supply guidance.

Each link has to, version, type and propagate. Its source is the snapshot that contains it. The arrow points from the user of a dependency to the dependency. Its type describes the relationship. Links can connect records across cycles. A protocol rule applies through one direct link to a Protocol. Propagation beyond direct use requires opt-in at each intervening forwarding link. Visiting an exact snapshot twice adds no extra instruction. Display both sides of conflicts.

## Meaning

A Seed is an idea, Active is work in progress and Catalyst is a human-selected reference. Roles are never inferred from connectivity or changed by warnings. Editing creates a snapshot. A new head can descend from an old snapshot, explicitly forking it. Repointing a head is distinct from an edit. A dependency pin differs from the selected head when the versions differ in either direction, including a branch reversal. Repair deliberately creates a successor whose chosen links cite selected versions. Repairing one record can surface drift in others. There is no automatic cascade.

The working mesh projects current source heads onto concept IDs. Reverse traversal answers which current concepts could be affected. This is a conservative dependency view. The exact graph follows the stored versions, including historical links. A cycle in the first graph need not be a cycle in the second. A lock selects a historical mesh and does not prevent later work. A pinned dependency can differ from its head even inside a lock.

## Acceptance example from the Taylor brief

Tide gauge and Photo rule feed Camera. Shot list and Crew note depend on Camera. Field pack needs both. Updating the gauge leaves Camera at Catalyst v1, directly stale. The two notes and Field pack are indirectly exposed. Updating Camera leaves the original gauge pin intact on v1 and surfaces two direct warnings. Repairing just one branch cannot settle both. Moving a head backwards exposes pins that differ from the new selection and can clear mismatches on pins that now agree. This example tests the transition rule and direction rather than prescribing the whole product.

### B1a · explicit absence of canon

More of the original design surfaced during construction. A concept may lack a current canon. A document and each lock therefore include an unsettled array of concept IDs. The selected head remains available to explore. Pins to an unsettled concept carry a distinct warning even when the selected version matches. Repair must never infer canon in this case. A separate decision restores canon. Revision timestamps are bookkeeping. No domain object requires a date or a chronological workflow.

### B2 · circular references

The first implementation copied the current head on self-repair. A Catalyst pointing to itself went from version/pin 1/1 to 2/1 after an edit, then to 3/2 and 4/3 after two repairs. Both repairs left it stale. A selected self-link now targets the successor being built and a repair requires an existing mismatch. A single repair on a multi-record cycle can shift drift to another vertex. The explicit reconcile operation allocates all chosen successors together, then binds internal edges to that group. Records outside it may acquire warnings. Reconciliation requires at least one pin mismatch in the group and chosen canon for every target. It creates a revision of each member and rebinds all its pins. Aligned pins to external records keep their versions. No other record follows automatically.
