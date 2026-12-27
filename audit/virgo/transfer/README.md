# Transferring the Virgo workspace

Run in a built checkout from the repository root. The tests create temporary
files and compare the recorded inputs with reopened data. They use the local
CLI and standard I/O. The census also walks the public Python region frames.

```sh
python3 -B -m audit.virgo.transfer.exchange
python3 -B -m audit.virgo.transfer.branches
python3 -B -m audit.virgo.transfer.writers
```

## Observations

* In V8 (`eec3ef4`), the [control](control.txt) rejected both new sample
  names at the argument parser. Importing the workspace was already possible.
  After the V10 addition, `init --sample virgo` and `init --sample local-group`
  on **both stores** reconstructed the corresponding canonical workspace and
  shipped HTML byte for byte. [Replay](exchange.txt) repeated on V13 readers
  (`559cf60`). To reproduce the control, run those two init commands on V8
  with fresh `--db` paths. Both exited 2 without creating a database.
* The 1,562,138-byte Virgo export survived SQLite and JSON. Every selected
  coordinate, radius, size definition, priority, source and distance reference
  survived Atlas JSON and its embedded HTML data. Each of the live and locked
  region walks found all 1,458 IDs once in 459 frames, along their authored
  section paths. The CLI revisited three leaf frames per walk. The prefix
  yielded the 106 local entries. The search for Virgo Cluster returned the
  161 IDs with nest 41220, including the last single-result page.
* [History](branches.txt) uses four records and seven revisions. A rolled-back
  probe, two pins to an unplaced Protocol, a later record missing from an
  earlier lock and a reversed interval separate direct warnings, indirect
  warnings and omitted pins. Hand-set expectations cover five ticks, four
  revision prefixes, two baselines and live. Rejected operations include a
  duplicate lock after a rename in one batch, mismatched Atlas units, an
  outdated region snapshot and replay against a changed workspace.
* In total, 18 Virgo and 17 synthetic calls compared MCP text and structured
  results with the CLI. The samples cover all 15 read tools on SQLite with
  2025-11-25 and six on JSON with 2025-06-18. Atlas and Regions use the CLI
  separately. The interfaces share application code. Independent checks use
  the fixture rows and expected results above.
* In [one two-writer trial](writers.txt) per store, exactly one of two
  competing three-operation batches succeeded. The other reported an
  expected-generation conflict. Reopening showed only the winner's changes.
  This small trial does not establish scheduling coverage or crash safety.

These checks concern local content and selection fidelity. Source accuracy,
rendered interaction and other platforms need separate evidence.
