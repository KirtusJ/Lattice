# Portable views

Download each HTML file with **Download raw file** and open it locally.

* [Virgo Supercluster region](Virgo.html) starts at the Milky Way with 1,458 centres. [Visit M87 and check the projection](../virgo.md).
* [Local Group](Local-Group.html) shows the metric viewer. See [Atlas](../atlas.md) for units, uncertainty and how to reproduce the view.
* [Lattice Tour](Lattice-Tour.html) demonstrates the graph and time controls with three sample workspaces. [Rebuild the tour](../../demo/README.md).
* [Third Bell](third-bell.html) is the earlier exact-pin handoff below. Its historical data and HTML are unchanged and checked against the current reader generator.

## What can the next researcher defend?

Open [third-bell.html](third-bell.html) from the downloaded project in any modern browser. The HTML is self-contained. Follow the upper and lower branches. At the original zero check the gauge offset was 6 cm, so 148 − 6 = 142 cm. The staff photo places the water midway between 140 cm and 144 cm. The agreement applies to the third bell under that correction.

The amber ring on Zero check marks a specific problem. The source has selected v2 without designating a canon. The decision still cites v1. The packet alone cannot tell us the v2 offset or whether still newer revisions exist. In the full [fictional workspace](../../samples/observatory.json), v2 suggests 8 cm and leaves the datum unconfirmed. Using that correction would give 140 cm. The same 142 cm conclusion would need reconsideration.

[Taylor's note](../../taylor/glassfin-handoff.txt) came back through a real Tailorbird review. Read [what changed after criticism](../../taylor/README.md#a-packet-returns-to-tailorbird). The [packet](third-bell.packet.json) here is exactly what crossed the guest boundary.

## Reproduce and compare

From the repository root after building, the following commands use a temporary directory and leave the workspace untouched.

```sh
out="$(mktemp -d)"
export LATTICE_DB="$PWD/samples/observatory.json"
./lattice packet paper > "$out/paper.json"
cmp "$out/paper.json" docs/example/third-bell.packet.json
./lattice check-packet "$out/paper.json" --against --sha256 2435c5d91bf27df4c3b6a4eebb082ac852fb77a0daf848087ec4393e92593cc4
./lattice report "$out/paper.json" "$out/paper.html"
cmp "$out/paper.html" docs/example/third-bell.html
unset LATTICE_DB
```

Expected result is one output, seven exact inputs, eight relationships, maximum depth four, no applicable protocols, one warning and 3,657 canonical bytes. The CLI adds a newline when writing the JSON packet. The optional receipt comparison refers to the embedded content checksum. The receiptMatched field is true only when an expected checksum was supplied and matched. Look at the checked field for the scope of the comparison.
