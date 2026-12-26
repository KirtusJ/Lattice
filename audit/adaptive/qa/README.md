# Verification catalogue

Read the [decision](../README.md) first. Results come from a single shared Linux host. Test counts from the same jobs overlap across checks, languages, engines and snapshots. A job's exit code records what the harness checked. Read the assertion and the known limits before generalizing. Paths, ports and volatile machine directories are abbreviated in the transcripts. Job durations are coarse wall seconds.

## Reconstruct the tested tree

The [incremental bundle](../construction.bundle) starts from the full history of `8a88aeabd1a881e776042b8a68a56c0a9ade8e53` and contains 120 commits, including failing controls. Fetch the base first if working from a shallow clone. The publication branch groups changes into fewer commits. Short hashes in the findings refer to the incremental history. Replaying in a fresh repository with only that prerequisite, fetching the bundle and checking with `git fsck --full` produced the expected construction tree `90593fe2a49e4ef008a707ed2c73efd9b34eaf55`.

```sh
git bundle verify audit/adaptive/construction.bundle
git fetch audit/adaptive/construction.bundle refs/heads/review/adaptive:refs/heads/recovered-adaptive
git rev-list --count 8a88aea..recovered-adaptive
git rev-parse recovered-adaptive^{tree}
git diff --exit-code recovered-adaptive HEAD -- core frontend runtime backend proofs schemas demo test docs/example/Lattice-Tour.html
sha256sum -c --quiet audit/adaptive/SHA256SUMS
```

The manifest covers tracked files except itself. Earlier manifests, including audit/promotion/SHA256SUMS, describe their original locks. Use the matching revision to verify them. A downloaded distribution may include extra administrative receipts and a full Git bundle. Neither the manifest nor the Git history authenticates an author. Verify against an independently obtained trusted revision when provenance matters.

## Evidence map

| Record | Source basis and interpretation |
| --- | --- |
| [Core tasks](core18.json) · [output](core18.txt) | A18 `01cb47c`, 14 jobs. The native, host, command, schema, proof and Humboldt sources did not change through A23. The final front end is checked separately. The final two jobs here verify an earlier tour. |
| [Earlier failures](earlier-failures.txt) | Selected negative controls, including corrected sparse-marker counts, a held cold layout, wrong coordinate capture, residual pixels and the obsolete export expectation. Some tests were introduced in the following commit and run against the previous code. See Git for the precise diffs. |
| [Additional trials](trials.txt) | A23 engines, station edits and v1→v2→v1, plus an earlier 64-history differential run with seed 260126145. The latter is evidence for the graph/storage paths only. |
| [Independent camera and detail replay](geometry.txt) | A23. The geometry oracle exercises pure projection and visibility. The Field relay control simulates transport. Neither measures presentation. |
| [Browser receipts](browsers.md) | A23 `1821fec60de014b1891b7d5ffa33baa474ca73a7`. Separate fresh application build, measured with Playwright 1.62.0, Chromium 158.0.8127.0 and Firefox 153.0. Later commit `17aebeb` installs the duplicate-checked reader in docs. |
| [Rotation observations](rotation.md) | The three workloads, two settings and the older product do not have interchangeable camera or workload costs. Interpret alongside [time samples](../stream.md) and [HTTP results](../host.md). |

## Reproduce

Use a disposable directory and the [contributor tool setup](../../../CONTRIBUTING.md). Build with `make all`. The paired scripts start temporary loopback servers and make disposable workspaces. Never point stress tools at primary data. The browser probes need installed Playwright engines. LATTICE_CHROMIUM can name the Chromium executable. The browser job lists include the tour file path from the staging run. Substitute your own output path.

```sh
make -C backend reproduce
make test
make sdk
python3 -B schemas/check.py
make check-layout
make proofs
make -C backend stress
python3 -B audit/adaptive/host_controls.py --reader
node audit/volume/camera.mjs
for probe in check_orbit_fresh detail fresh_control field-control
do
  node "audit/adaptive/$probe.mjs" .
done
python3 -B audit/volume/histories.py --seed 260126145 --cases 64
python3 -B demo/build.py /tmp/first-tour.html
python3 -B demo/build.py /tmp/second-tour.html
cmp /tmp/first-tour.html /tmp/second-tour.html
cmp /tmp/first-tour.html docs/example/Lattice-Tour.html
for engine in chromium firefox
do
  export LATTICE_ENGINE=$engine TOUR_ENGINE=$engine
  for probe in restored_browser read_snapshot screen time_judgments_browser adaptive_browser flat_labels stream browser volume_time volume_picking revision_editor revision_integrity_browser coincident
  do
    python3 -B "test/$probe.py" -v || exit 1
  done
  for probe in sampling transitions time_controls
  do
    python3 -B "audit/volume/field-review/$probe.py" -v || exit 1
  done
  python3 -B audit/adaptive/station.py -v
  python3 -B audit/adaptive/theme.py -v
  python3 -B demo/check.py /tmp/first-tour.html
done
```

Check compiler inputs and Python and runtime versions before treating a different byte stream as a graph discrepancy. The bundled compiled geometry remains the ordinary installation boundary. The optional proof and compiler reproduction paths have separate dependencies.
