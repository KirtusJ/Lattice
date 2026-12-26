# Evidence index

For **alpha.3**, see the [adaptive review](../audit/adaptive/README.md), [QA catalogue](../audit/adaptive/qa/README.md) and [construction bundle](../audit/adaptive/construction.bundle). The rest of this index describes alpha.2 and earlier work.

The [main release review](../audit/promotion/README.md) concerns promotion of the published [alpha.2 candidate](https://github.com/KirtusJ/Lattice/commit/28eda7b77a9a38bea2eeab7cfbe6e3ce546eb82a). This directory preserves the evidence distributed **before** promotion. Statements about branch status in the [original distribution record](RELEASE.md) and [volume review](../audit/volume/README.md) describe that moment.

| Material | Purpose |
| --- | --- |
| [Git bundle](Lattice-baselines.bundle) | All 57 construction commits above the control, including failed checkpoints and the source objects for the notebook |
| [Build transcript](extracted-build.log) and [V16 logs](v16/) | Original clean build and application checks. Use rc-receipts.log for the older history comparison. The empty index.log comparison had no ranges. |
| [Canary](canary/) and [proof replay](v16/proofs.log) | Compiler reproduction, native identity, Lean and Splendida checks |
| [Generated histories](history/) and [V16 generation](v16/generated.log) | Three separate runs across two stores |
| [Forwarding checker](forwarding-check.py) and [observations](forwarding-check.log) | Compare recipient directions after make all with python3 -B evidence/forwarding-check.py |
| [Clock receipt](time.json) | Earlier 75-minute construction window |
| [Original manifest](original.SHA256SUMS) | 435 original files, including the pre-promotion documentation |

### Recover and verify the original distribution

From the repository root, use a new sibling directory. Git verifies its own objects during the clone. The final command checks the original checkout plus its evidence. Running that manifest directly on current main would compare the older catalogue and instructions to newer files.

```sh
git clone --branch review/volume-time evidence/Lattice-baselines.bundle ../Lattice-history
cp -R evidence ../Lattice-history/
cd ../Lattice-history
git fsck --full
sha256sum --check --quiet evidence/original.SHA256SUMS
```

Expected checkout tip is 6323ac63300d6252e9da370b9b0fda3ac3361fce. Its tree matches the published candidate. For the current checkout use the [promotion manifest](../audit/promotion/SHA256SUMS) from the project root. The manifests are unsigned. Private workspaces, access credentials and guest state are excluded.
