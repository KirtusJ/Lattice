# Read the project through its own notes

Try the [four questions](exercise.md) before opening the answer key or reading the replay code. This is an investigation with real project documents and an automated check. No human usability test was conducted here.

From a built checkout, open the supplied `examples/notebook.json` in a fresh local store. Substitute the path to the file and a fresh store name as needed. The example is portable without Git or network access.

```sh
make all
./lattice --db reading.sqlite import examples/notebook.json
./lattice --db reading.sqlite serve --open
```

## Where the evidence came from

[build.py](build.py) reads committed Git objects from KirtusJ/Lattice. The control is `abe0b7947e25aa411afb83e2fb9f76bb871bfefe`. The second snapshot is `5868bb9a68fc7ce681fab6676e2225c81688956d`. These are fixed historical observations. Later edits and the working tree are outside the example.

The current selection has 56 article openings, 160 sections and 76 source excerpts. Fourteen sections share the title **Replay**. Two records stand alone. Ten lie on cycles. Every excerpt retains its exact UTF-8 text, path, inclusive 1-based line range, commit and Git blob ID in the body and facts. The row author names the indexer. Timestamps are commit times. The original authorship of particular sentences is outside this model.

* The extractor partitions the selected Markdown files at headings outside fenced examples. It skips the six administration, guest and workflow paths in `OMIT`. It reads the first five lines of explicitly cited program and schema files. Other attachments, transcripts, images, data dumps and external destinations stay outside the graph. Links in the original text are preserved as text.
* A **contains** edge goes from a heading to a direct subheading. A **cites** edge follows a relative inline Markdown link to an included file or named section. Repeated links of one type collapse. The two relations can coexist. There are 160 containment links and 247 citations in the live selection.
* Each snapshot is one import batch. Changed files receive new versions for all indexed parts. Each new row pins the target selected in its own batch. Unchanged files keep the original pins. This is a deliberate archival convention for relative links. A live Markdown viewer may resolve the same link against newer files. These are constructed citations, without any claim about which revision an author actually saw.
* The two named baselines capture complete imports. Order within a batch follows extraction order. Intermediate steps can omit forward references and cannot recover an author's decisions. All rows are Active, untimed and free of protocol rules. The index models neither fictional time nor the full edit history.
* IDs flatten paths and heading fragments, with a 64-character limit and collision checks. Parsing is specific to these two trees. Repeated names, incomplete references, circular paths and obsolete measurements are useful here. A link establishes a documentation reference only. A warning does not prove the cited text is wrong.

## Check the exercise

[check.py](check.py) uses temporary JSON and SQLite stores and checks both against the supplied workspace. It exercises search, two paths, exact trace, packet size rejection and verification, a revision prefix, saved selections and differences. It also changes one citation in a disposable copy while holding generation fixed and expects the original handoff to fail source comparison.

```sh
python3 -B audit/volume/notebook/check.py examples/notebook.json
```

To regenerate from source, use a checkout containing both historical commits and a new destination. The public history groups the construction commits. The [bundled history](../../../evidence/README.md) preserves the intermediate objects even when starting with a source ZIP. From the repository root, with a fresh sibling directory, run the following first.

```sh
git clone --branch review/volume-time evidence/Lattice-baselines.bundle ../Lattice-history
cd ../Lattice-history
make all
```
 The optional Git pass compares every excerpt to its original line range and every pin to the selection in effect when the row was indexed.

```sh
python3 -B audit/volume/notebook/build.py rebuilt.json
python3 -B audit/volume/notebook/check.py rebuilt.json --git
```

The replay passed on both stores. It checked 312 revisions across 140 file snapshots and 438 historical edges. The live graph has 20 differing pins on 17 records, with another 18 records indirectly exposed. The original handoff was rejected after the citation change. At `831f39f` the error incorrectly named generation. After the repair at `c753622` it correctly named the output record. This tests evidence retrieval on one curated repository. It gives no estimate of navigation time, comprehension, satisfaction or success rates for first-time users.
