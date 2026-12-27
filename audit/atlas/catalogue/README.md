# Independent guide replay

I checked the publication gallery in the seven-lock workspace at `a973c99`. The old nine images really did span five last-change commits and four release labels. Git alone cannot identify the renderer. For the new guide I inspected all 14 views and matched the 15 Markdown captions to the saved descriptions. The nine-scene script and the two Atlas capture cases reproduced all 14 files byte for byte on this Chromium run. The earlier one-column differences at x = 1124 also reproduced. These are observations on one host.

A second route through the offline HTML placed Andromeda’s label on the other side. The two 3D readings held at 780.22 and 6.4842 kpc. The latter pair projected to 0.87346 kpc in X–Y. The handoff’s teal diamond is also genuine. Its HTML still rebuilds byte for byte. Exact IDs break ties for the initial Atlas selection. They cannot predict which equally ranked captions fit. A 20-point control selected test00 and showed test19, test18 and test17 beside it.

I rebuilt the ledger from the two historical checkpoints. All 30 records, 83 revisions and seven locks matched after excluding creation times. I also checked 112 product receipts, the seven warning counts against the guide, 15 command blocks with server launches excluded, and 160 local link and asset references including 14 anchors. The pending review index was outside this pass. No GitHub archive download or publication was attempted.

## Repeat from a trusted Lattice checkout

Use the same Python Playwright and Chromium environment as the browser suite. The scripts use disposable copies. The command examples are guarded by the text digests reviewed in this pass.

```sh
bash audit/atlas/catalogue/replay.sh
# The next script uses the smaller commits in the distribution bundle
bash audit/atlas/catalogue/history.sh
```

Both scripts print a new temporary output directory. The release copy
uses git archive to avoid copying unrelated files. The link check now
requires the parent index. For history, use the bundle from the archive.
The first replay reads trusted command blocks from the reviewed guides.
It skips server launches and refuses changes to those blocks. It leaves
a scratch directory with the captures for manual inspection. Exact file
matches and different edge pixels were both observed across these runs.
