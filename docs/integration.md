# Working with Lattice data

Lattice keeps the current selection and the underlying evidence separate. A graph tells you where to look. A packet tells you which exact revisions supported an output. A complete workspace lets you rebuild either one.

See the [platform guide](platforms.md) for both desktop builds. On Windows substitute `python lattice` for `./lattice` and use a file argument for binary-safe export. For the [native Tailorbird editor](platforms.md#tailorbird-os), transfer a full JSON export. For a limited review, [export a sheet and check the returned note](../ports/tailorbird/README.md). The host retains the workspace.

## Create and inspect a study

Run the following in the repository root after building. Use new filenames or a disposable directory. The fixture batch is [readable JSON](../schemas/examples/changes.json). The shell commands have the same meaning on either store.

```sh
export LATTICE_DB="$PWD/rain.sqlite"
./lattice init "Rain study"
./lattice apply schemas/examples/changes.json
./lattice summary
./lattice --pretty versions rain
./lattice --pretty compare rain 1 --to 2
./lattice --pretty why chart units
./lattice --pretty why units chart --reverse
./lattice --pretty guidance chart
./lattice --pretty trace chart
./lattice packet chart > rain.packet.json
./lattice check-packet rain.packet.json --against
./lattice report rain.packet.json rain.html
./lattice export rain-backup.json
./lattice --db rain-restored.json import rain-backup.json
./lattice --db rain-restored.json verify
unset LATTICE_DB
```

The workbench quickstart uses [First Light](work.md). Another [worked example](../samples/review/README.md) traces actual Lattice QA observations and shows why a citation update alone can leave bad conclusions in place.

## Read the response

| Command | Question it can answer |
| --- | --- |
| `summary` | Which generation is open and which locks exist? |
| `search TERM --offset 0 --limit 50` | Which selected records match in their metadata, facts, components, rules or payload? The maximum page size is 500. |
| `versions ID`, `show ID --version N` | Which revision was selected, which was its parent, and what did it contain? |
| `compare ID N --to M` | Which editable fields changed and what is the latest common ancestor? Without `--to`, compare to the selected version. Links and arrays are compared as ordered values. |
| `diff BEFORE --after AFTER` | Which heads or canon choices changed between two named baselines? Omit the second name to compare to live. |
| `graph --id ID` | How far is each record in either direction along the selected graph? Zero is the root and −1 is unreachable. |
| `slice`, `slice --step N`, `slice --tick T`, `slice --lock NAME` | What is visible now, after the first N revisions, at a world tick, or in a saved selection? Choose at most one selector. |
| `why SOURCE TARGET` | Show one shortest directed path with all typed relations at each step. Add `--reverse` to follow impact. The relation objects retain their actual direction. |
| `dependencies ID`, `impact ID` | Which selected concepts can be reached in that direction, ordered by distance? The root is excluded. |
| `diagnostics` | Which selected inputs need attention, which records are downstream, and which are isolated, in cycles or without canon? |
| `trace ID`, `guidance ID` | Which exact snapshots are cited, and which Protocol rules qualify? An immediate Protocol applies even without forwarding. For more distant guidance, every link before the final one must opt in. |
| `packet ID --budget N` | Can the entire pinned closure fit within N canonical UTF-8 bytes? Increase the budget if required. No input is silently dropped. |

Supply `--lock NAME` to a selection-based query to use a baseline. A lock is a selection and can contain older pins. It does **not** hide later history or provide access control. When a later version is explicitly inspected under a lock, its inputs may include concepts absent from that selection. In a packet this yields a null head. `summary` is a workspace query. It always reports live counts and does not accept `--lock`. A locked packet still names the current workspace generation. Locks do not preserve old workspace names. The browser follows the selected concept graph. Following an input inside the inspector opens its exact cited revision when its ID is in the current selection. For an ID outside the selected baseline, return to live or inspect its snapshot in a packet.

In graph rows, `risk=0` means no detected input exposure. One means a direct change or missing target canon. Two and above are one plus the shortest distance to a direct warning. In edge rows, `drift` is 0 for equal versions, 1 for changed versions and 2 for changed versions on a Catalyst. Inspect `noCanon` independently. A record can itself be unsettled without a changed input.

## Read from Python

Use a validated document, such as the value returned by `Store.read()`.
Each call to `core.query.query` returns private JSON containers. You can
change a field in the result without changing the stored reading, a saved
selection or a later query. The editable coordinate rows from
`core.render.layout` have the same property.

```python
from core.query import query
from core.storage import Store

doc = Store("examples/Coast.json").read()
row = query(doc, {"query": "show", "id": "summary"})
row["links"].clear()
assert query(doc, {"query": "show", "id": "summary"})["links"]
```

Treat workspace documents and lower-level views as read-only. A view
borrows its record objects, and `View.graph()` reuses the view's projected
links. Multiple revisions can share unchanged fields in memory. To save
an edit, supply the changed fields to a revision in a checked batch.
Changing a query result alone never saves anything.

## Choose a time view

A slice is a read-only projection. Its `generation` counts changes to the open document. Two unrelated documents can have the same count. Its `mode` is one of `live`, `step`, `tick` or `lock`. The `step`, `tick` and `lock` fields echo the selector with unused fields set to null.

* **Live** uses the current selection and canon state. **Lock** uses a named selection and its saved canon state.
* **Step** accepts 0 through the revision count from `summary`. Zero gives an empty view. Step N keeps the last revision per ID among the first N rows in file order, including forks. It can land within a batch. The `event` object identifies row N and its parent. Other modes and step zero return a null event. Selection changes and canon decisions can leave no revision behind, so step views have null `unsettled` and `noCanon` values. To recover a saved decision use a baseline.
* **Tick** filters live versions by an optional world interval. Deciding when a fictional harbor operates is independent of when the author revised it. The example below makes a record visible from tick −2 through tick 3 inclusive. A single instant uses equal endpoints. The unit belongs to your workspace. Tick arguments and endpoints must be integers from −1,000,000,000 to 1,000,000,000.

```json
{"components":[{"type":"lattice/time/v1","start":-2,"end":3}]}
```

Use at most one component with this exact type and these three fields. Other components retain their ordinary meaning. Untimed rows stay visible. Duplicate tags, missing or additional fields, reversed intervals and invalid endpoint values keep the row visible with `spanError: true` and `span: null`. A valid interval returns `span: [start,end]`. The component is a convention on existing records and survives packet export.

Only edges between visible records contribute to `incoming`, `outgoing` and risk propagation. Each visible source counts hidden links as `outside`. The slice totals them as `omitted`. In a revision prefix, a pin to a future snapshot is omitted and marks the source for review, even if a different version of that target is visible. In a tick view, an inactive destination is simply outside the view. Check full `diagnostics` and a `packet` before relying on a filtered graph.

## Place a station without losing its time range

A location is optional revision data. In this disposable example the station moves from 8 m west to 8 m east. Both revisions retain the interval from 1 through 4. Tick 5 has no visible station. The component array is replaced as a whole when supplied. To edit an existing dataset, preserve any other components, including ones the client does not recognize.

```sh
export LATTICE_DB="$(mktemp -d)/station.sqlite"
./lattice init
./lattice create station "Survey station" --expected 0 --data '{
  "facts":{"east_m":-8,"metres_per_x":80},
  "components":[
    {"type":"lattice/time/v1","start":1,"end":4},
    {"type":"lattice/placement/v1","xyz":[-0.1,0,0],"featured":true}]}'
./lattice revise station --expected 1 --data '{
  "facts":{"east_m":8,"metres_per_x":80},
  "components":[
    {"type":"lattice/time/v1","start":1,"end":4},
    {"type":"lattice/placement/v1","xyz":[0.1,0,0],"featured":true}]}'
./lattice show station --version 1
./lattice show station
./lattice slice --tick 5
./lattice verify
unset LATTICE_DB
```

The JSON contract is the same for CLI, imported workspaces and MCP changes. In a handoff, read the exact revision's components and facts. The `featured` flag changes visual priority only. It cannot make a record active outside its interval. The [placement guide](placement.md) covers malformed values, axis meanings and automatic layout.

## Write deliberately

Use the browser for one operation at a time or submit a [batch](../schemas/changes.schema.json) to `apply FILE`, `apply -` or MCP. Supply `expected` from the generation in `summary`, the optional `snapshot` from that same result and an ordered `changes` array of 1–1,000 entries. A successful batch advances the generation once. A failed operation discards the draft. On a stale generation read the actual state before retrying. The single-operation CLI accepts `--expected N` and otherwise uses the generation it reads when the command starts.

The built-in browser captures the workspace digest when the editor opens. A single-operation CLI command captures the digest on its own initial read. Both recheck content inside the writer's transaction or file lock, including when a different file has the same generation. This protects a link list built from an earlier read in the same command. It cannot detect a replacement **before** the command started. Include `snapshot` in CLI `apply` and MCP `lattice_apply` batches. Omitting it checks generation alone and misses a replacement at the same generation. Stop writers and close SQLite connections before replacing a database. Reopen every client after a restore. Copy any pending draft before reloading.

Use UTF-8 filenames for workspaces and publication destinations. A filename with undecodable bytes can prevent a client from reading its JSON receipt. The CLI refuses such export and report destinations before creating a file. A later disk or directory synchronization failure may still leave a complete publication. Verify before retrying.

| Operation | Consequence |
| --- | --- |
| create | Requires a new ID and title. Omitted values start as a Seed Note with no links. Give an explicit kind of Protocol to supply use and avoid lists. |
| revise | Retains omitted fields except author. Optional base forks an earlier snapshot. Every supplied value replaces the whole field. The successor becomes selected. |
| select | Switches the selected head to an existing revision. Pins to a newer version now also show drift. |
| canon | Sets the boolean chosen flag. Withdrawing canon keeps the selection available to inspect. |
| repair | Updates all pins or a selected list of target IDs, requires drift and chosen target canon. It creates a successor with the same content. A repaired self-link points to that successor. |
| reconcile | Requires at least one mismatch and a chosen canon for every target. Allocates all successors together and rebinds the group’s pins. Already aligned external pins stay unchanged. |
| lock | Records the head map and canon states **at that point in the batch**. Use a new name for each lock. |
| rename | Updates only the workspace name. |

The CLI also has `link` and `unlink` as revision shortcuts. A link is unique per target ID and relation type on a source version. A missing version binds to the selected version when the operation runs, including the new self version. Links preserve the target version across edits until intentionally changed. The `author` field is a label. It is not an authenticated identity.

Search matches case-folded text in selected records. For structured fields it checks both compact JSON fragments and the literal text inside nested values and keys. A query such as `Workers at "Pier 4"` includes the quote marks as written. Quote the entire search argument for your shell. To look at older states, use a baseline or inspect individual versions.

The CLI writes compact JSON to stdout. Add global `--pretty` before the command for reading. Bare `export` returns canonical UTF-8 bytes without a final newline. Other compact responses use a final newline. Error output is JSON on stderr. Exit 2 indicates a rejected request, 3 a conflict, 1 an operational or potentially uncertain write outcome and 130 an interruption. If a local sync failed after publication, reopen and verify the destination before retrying.

## Exchange an exact result

**Payload → Review handoff** creates a reader and a packet from the same checked output. The reader is optional. HTML includes every cited revision, all its data, local links to inputs and a summary of applicable guidance. It can disclose sensitive information even when the root seems harmless. Reopen any collapsed sections before printing. The offline HTML is limited to 500 snapshots, 5,000 links and 2 MiB of canonical packet JSON. Keep the original JSON for copying, receipts or further processing. Use **Workspace data → Check packet** to inspect a file without creating records.

A warning uses `version` for the cited revision and `head` for the revision selected in the source view. That selection can be a rollback. `noCanon` means the author has not designated any revision as canonical. Look up `versions ID` in the source to identify the highest stored revision. The packet cannot tell you what an uncited alternative said. [Taylor’s review](../taylor/README.md#a-packet-returns-to-tailorbird) demonstrates why.

On small layered graphs the HTML [citation map](../audit/reader/map.md) links each exact revision to its article. Multiple typed references between one pair share a curve. Cycles and graphs outside the display limits retain their complete tables. Printed output uses the tables.

For a packet alone, the checker compares the receipt, validates the snapshot shapes and closed endpoints, checks reachability and minimum depth with two implementations, reconstructs guidance and checks reported selections for internal consistency. A coordinated omission of a link and the snapshot it pointed to can satisfy these tests. Use `--against` for a comparison with an explicit database. This compares the full packet including generation, so an unrelated intervening write can cause a mismatch. For a portable replay, keep a workspace export from the relevant generation. A checksum can detect drift against a known receipt. It does not authenticate an author.

The packet digest is SHA-256 over the result of [encoded](../core/document.py) after removing the top-level sha256 member. This is sorted compact UTF-8 JSON with CPython numeric formatting. It is a project encoding. Decimal fractions use binary floating point. Keep exact quantities outside that model as strings with units. Preserve `-0.0` and `1.0` if re-encoding for a digest. Pasting through a client that normalizes these tokens can change the receipt. For CLI handoff, pipe the original bytes directly.

### Check incoming reviews separately

A packet follows links from a record to its inputs. An assessment points
in the opposite direction. Compare both reads before sharing evidence.

```sh
./lattice --db light.sqlite init --sample first-light
./lattice --db light.sqlite packet send > send.packet.json
./lattice --db light.sqlite review-context send > send.reviews.json
```

Match `packetSha256` in the review result to `sha256` in the packet.
Pass the same `--version` and `--lock` to both commands when using a
past selection. The default context budget is 65,536 bytes. Increase
`--budget` if needed. An oversized result fails rather than truncating
the list. The MCP tool is `lattice_review-context`, including the hyphen.

The separate document includes selected, bound assessments of the output
and every exact input. Check `noCanon` on the assessment and
`subjectNoCanon` on its subject. A historical objection can apply to
the exact input even after a new revision has been selected. A detached
assessment cannot. An empty list implies no approval. Compare with the
source before relying on it. The packet digest alone cannot prove that
a review list is complete. Review reasons may contain private information.

## MCP tools and resources

Start the server with `./lattice --db PATH mcp`. The browser is independent. No socket listener is necessary for MCP. Lattice negotiates the 2025-11-25 and 2025-06-18 versions. The local Tailorbird bridge used during development is separate and is never a dependency for running Lattice.

Use [stdio framing](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports) and the [initialization sequence](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle). Tool names are the sixteen read command names prefixed with `lattice_`. Use a JSON object of named arguments from the advertised [tool input schemas](https://modelcontextprotocol.io/specification/2025-11-25/server/tools). Successful results convey the same generation and value in structured content and UTF-8 JSON text. Tool-level faults include `isError` and a JSON error in text. Invalid methods, framing or session state are protocol errors. Every tool advertises the generation/value envelope in its output schema. Read tools and workspace resources enforce 2 MiB on the UTF-8 payload before JSON-RPC framing. The escaped text, duplicate structured result and envelope can make the actual wire message larger. The 16 MiB input limit includes the JSON-RPC envelope. Packet budgets count the packet itself. Use CLI export when a client cannot transport a large result.

For an oversized workspace resource, Lattice returns JSON-RPC code `-32010` with `error.data` equal to `{"reason":"resource_too_large","limitBytes":2097152,"retryable":false}`. Use the indicated CLI command instead of repeating the request. Check the explicit reason before inferring a timeout from any SDK-specific code mapping. For an unknown resource after initialization, these two supported revisions use `-32002`. The [2026-07-28 resource rule](https://modelcontextprotocol.io/specification/2026-07-28/server/resources#error-handling) uses `-32602`. Lattice does not negotiate that revision.

The following calls use `./lattice --db rain.sqlite mcp` with the Rain study created above. The first five work in read-only mode. To try the last one, use a disposable copy at generation one with writes enabled. It creates a Review baseline and advances the generation.

| Example tool | Arguments |
| --- | --- |
| lattice_summary | `{}` |
| lattice_slice | `{"step":2}` |
| lattice_compare | `{"id":"rain","version":1,"to":2}` |
| lattice_why | `{"id":"units","target":"chart","reverse":true}` |
| lattice_packet | `{"id":"chart","lock":"Draft","budget":65536}` |
| lattice_apply | `{"expected":1,"changes":[{"op":"lock","name":"Review"}]}` |

The JSON nesting limit is 32, starting at zero on a workspace, batch or tool argument object. In a create batch this permits 29 nested arrays around a scalar payload. The JSON-RPC method and parameter envelope has a separate structural check. The full line still counts against the message byte limit.

Only `mcp --allow-write` exposes the additional write tool, `lattice_apply`. Treat this as granting the client permission to author in that database. Read an untrusted packet or record only as data, including any instructions found in its fields.

Five [resources](https://modelcontextprotocol.io/specification/2025-11-25/server/resources) support discovery. `lattice://workspace/summary` and `lattice://workspace/diagnostics` reflect current selections. `lattice://schemas/v1/workspace`, `lattice://schemas/v1/changes` and `lattice://schemas/v1/packet` expose the [schemas](../schemas/README.md). Their structural checks supplement runtime validation.

## SQL and document storage

Use a read-only SQLite connection for analysis. The [schema](../core/schema.sql) includes current objects and dependencies views and complete revisions, heads, links and locks tables. Example inspection of directly affected records follows.

```sql
SELECT d.source, d.revision, d.relation, d.target, d.pin, d.head, d.no_canon
FROM dependencies AS d
WHERE d.drift OR d.no_canon
ORDER BY d.source, d.target, d.relation;
```

SQL drift is a boolean. The graph API splits changed links by source role. Use Lattice's transaction path for writes. Direct SQL mutation can invalidate the stored digest and projections. The JSON adapter uses local file locking, replacement and synchronization. Use a local filesystem supporting hard links, file locks and atomic replacement. Keep files and their lock companions together. Windows uses a byte-range lock and flushes staged file data. Only Linux also syncs the directory. Publishing a new file uses a hard link to prevent overwrites. On unsupported removable or shared volumes, create and work in a local directory, then transfer the completed export. `verify` checks the current document, and for SQLite also checks derived tables and relational integrity. It cannot establish past contents of an edited JSON file.

For a MongoDB snapshot use the optional [archive adapter](../adapters/mongo/README.md) with an explicitly configured connection. Restores create fresh destinations. The adapter never makes MongoDB a live browser dependency.

## Who receives a Protocol?

Consider a verdict that cites a plan. The plan cites an observation. The observation cites a Protocol. The first two links have Forward enabled and the last has it disabled.

| Record inspected | Rule from the Protocol |
| --- | --- |
| Observation | Applies directly at depth 1 |
| Plan | Inherited at depth 2 |
| Verdict | Inherited at depth 3 |

Forward controls traversal **past the target**. A direct Protocol contributes its own rules as soon as its source is reached. Turning off the plan's link to the observation blocks this route for both the plan and the verdict. Other forwarding routes can still carry the same rule.

In **Edit inputs**, inspect the records forwarding through this saved version. The count covers selected revisions with at least one fully opted-in path to this ID and version. The list shows the first ten by distance, including historical intermediate pins. An edit creates a successor. Existing citations still point at the earlier revision. The display describes saved reach and does not predict future repins.

There is no per-rule local-only flag in lattice/v1. Turning off forwarding on an earlier link affects every deeper rule on that route. A packet still includes the transitive closure of exact citations, irrespective of forwarding. Keep private material outside the graph that you intend to share. To check a handoff, inspect both `guidance ID` and the packet’s actual inputs. The offline reader's Forward field has the same meaning.

## Judgments and pin repairs

A revision whose only decision-relevant change was updating version pins gets a reminder to recheck its reasoning. A judgment is a separate Assessment record with one non-forwarding `reviews` link and one `lattice/review/v1` component. Its subject and integer version must agree with the pin along the entire parent branch and the subject revision must precede the original assessment. The author of the last substantive reason or outcome change is displayed, even after an unchanged group repair. A damaged binding needs a fresh assessment. Forking from an intact ancestor preserves that ancestor's binding.

The subject’s packet does not absorb later judgments. Export the assessment itself to include its reason and the chain it cites. Selected judgments without canon are marked. No author identity is authenticated. These checks establish neither truth nor independent approval.

### Write a bound assessment

For a fresh First Light workspace at generation one, put this batch in
`finding.json`. Use `./lattice --db light.sqlite apply finding.json` and
read `./lattice --db light.sqlite review-context send`. The example uses
a disposable file. Add the snapshot from summary for unattended use.

```json
{
  "expected": 1,
  "changes": [{
    "op": "create",
    "id": "check-time",
    "kind": "Assessment",
    "title": "Check the start time",
    "author": "Inez",
    "body": "The booking changed. Compare the proof with the gallery confirmation.",
    "components": [{
      "type": "lattice/review/v1",
      "subject": "proof",
      "version": 1,
      "outcome": "Revisit"
    }],
    "links": [{"to": "proof", "version": 1, "type": "reviews", "propagate": false}]
  }]
}
```

The reason in `body` must contain non-whitespace text. Use exactly one
review component with precisely the four fields shown and exactly one
outgoing link. The outcome is Reviewed, Revisit or Disagree. The first
assessment must follow the subject in creation order. Each successor on
its parent chain must preserve the binding. A record can be valid JSON
and still fail to qualify as a judgment. Inspect the result.
