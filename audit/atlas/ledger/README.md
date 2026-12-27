# The gallery is a Lattice workspace

[Inspect the mixed guide](old.html) · [Inspect the replacement](guide.html) · [Open the workspace](gallery.json) · [Capture history](../gallery/README.md)

The reported difference was real. At the alpha.4 lock five commits
accounted for nine linked screenshots. Six had last changed under an
older version. The exact producing executable was unknown. We used
those commits as a **proxy** for old provenance and treated the resulting
warnings as prompts to inspect, not proof that pixels were wrong.

We used the actual CLI to develop this guide. A capture cites the version
of the application it shows. Each caption cites its capture. The guide
cites the captions. The resulting 30-record, 53-revision workspace keeps
four selections. The times record this reconstruction in UTC. They do
not backdate the records to the original builds.

| Selection | Direct links needing review | Upstream records | What happened |
| --- | ---: | ---: | --- |
| Mixed gallery | 6 | 7 | The compare dialog and Strata view really came from different generations of the guide. |
| New application | 9 | 10 | Moving only the application head left every old capture behind. |
| Captures pending review | 9 | 1 | Fresh images moved the warnings to their captions. The guide still depended on the older text. |
| Reviewed guide | 0 | 0 | We reviewed the new states, revised captions, added five Atlas scenes and changed the guide. |

An instructive difference surfaced. The first [handoff](old.packet.json)
reports **three** stale inputs, because each old revision of the release
record appears once. The graph flags **six** individual links. Both
answers are useful. Neither counts the number of visibly wrong pictures.

## Where Lattice helped and where it failed

In a disposable branch we called repair on the whole chain without
replacing any of the nine captures. Diagnostics cleared. Every stored
version field was still old. Lattice follows citations well, but cannot
look inside a screenshot, observe a file outside the workspace or judge
a caption. This is why the release check also binds the selected version,
application files, screenshot names, hashes and actual Markdown captions.
It still needs a reader to check meaning.

[Taylor's four controls](../../../taylor/stale.csv) informed negative
cases for a swapped reference, a mismatched file digest using truncated
bytes, a changed description and a consistent old pair with the current
target. Truncation checks content binding. No image analysis is implied.
The screenshot script checks app state before capture. The [product
manifest](product.sha256) covers the application, input fixtures,
portable files and diagrams. The release manifest covers the full tree.

## Replay

From the built repository run

```sh
python3 -B audit/atlas/ledger/catalogue.py
export LATTICE_DB="$PWD/audit/atlas/ledger/gallery.json"
./lattice diagnostics --lock "Mixed gallery"
./lattice why guide release
./lattice show shot-compare --lock "Mixed gallery"
./lattice show shot-compare
./lattice check-packet audit/atlas/ledger/guide.packet.json --against
unset LATTICE_DB
```

The default replay imports into fresh SQLite and JSON stores, inspects
all four locks, regenerates both handoffs and checks the four negative
controls. To reconstruct from history, use a disposable copy with the
alpha.4 Git object available. Move the existing gallery.json aside in
that copy and run the script with `begin /path/to/new.sqlite` followed by
`finish /path/to/new.sqlite`. Live timestamps will change the receipts.
