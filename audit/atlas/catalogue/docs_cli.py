'''Run from a disposable, built copy of the source tree, using trusted sh examples read during review.'''
import hashlib, os, pathlib, re, subprocess, tempfile
p=pathlib.Path
checks=[('README.md', 2, '6b871a55085940891a4f823f49d3ab9003b880d9102b8b7673b94ebf292022d0'), ('README.md', 3, '9016db918f968bf0f678c951d9a58d7122438485909b7a4f1e359eec17f56a46'), ('README.md', 4, 'c0ae0f4fd227fcec6e1cf67457b4d8ac4ff2529427fa51d04ccc18ee463509bf'), ('docs/atlas.md', 0, 'be98b62d44890ed3d5a91923de057b29297f4dc683a1694aa7e7361b9f61f348'), ('docs/atlas.md', 1, 'fc630e0f667814307af8970bedb104e143b508d250f1e74691c172bd6d1467f1'), ('docs/integration.md', 0, '630fe25cd34d8059ff860c208cdc99bdcba0a1ca19c2f511d3d5505a15faa743'), ('docs/integration.md', 1, 'b9e1437565514436ba2bb337ff56db7173e0caa913bf13c9fdf7525ceb401c1d'), ('docs/operator.md', 1, 'e73715a94428ecb540d8fa2862937b16781143d580785358379e116e6e91bd06'), ('docs/operator.md', 2, '71df3154d92e037a9a5e09b23ecce36d74ea47b57288d98ff72fae61bfe2166a'), ('docs/sections.md', 0, 'aab28fadb5ab859e6840667960b3812ef7ff90dc701d3396701447cf7697d76a'), ('docs/sections.md', 1, 'bc28ceda5d140c4220a3ff22db8528c5e52d9528c1ef23c6ecc54643b19bfcd5'), ('docs/sections.md', 2, '56f01c6d442ad54f55a6d7c342cc6f026b124ed867c599fea2596f803a7a4871'), ('docs/sections.md', 3, '9c30e446f569e14cd66f7a4237ab24af4ca1783c76fb1bf66ed5f017b9a735d0'), ('docs/example/README.md', 0, '1038426c8432340084d710345dd213201db6e731e50c75b18a9a60f944fe8826'), ('audit/atlas/ledger/README.md', 0, 'e98595d3dec4b349d966c4099e381f9c2ca1acd71d24b3f164144de50f934782')]
assert not p(".git").exists(), "Use a disposable copy without .git"
with tempfile.TemporaryDirectory(dir=p.cwd()) as tmp:
    for path,index,digest in checks:
        block=re.findall(r'```sh\n(.*?)\n```',p(path).read_text(),re.S)[index]
        assert hashlib.sha256(block.encode()).hexdigest()==digest, "The reviewed example has since changed. Re-review before running."
        lines=[line for line in block.splitlines() if ' serve --open' not in line]
        proc=subprocess.run(["bash","-euo","pipefail","-c","\n".join(lines)],capture_output=True,text=True,env={**os.environ,"TMPDIR":tmp,"PYTHONDONTWRITEBYTECODE":"1"},timeout=120)
        print(path,index, "commands",sum("./lattice" in line for line in lines),"exit",proc.returncode)
        if proc.returncode:print(proc.stderr)
        proc.check_returncode()
    import math,json
    a=json.loads(subprocess.check_output(["./lattice","--db","bench.sqlite","atlas","--lock","As drawn"]))
    x,y=(r["xyz"] for r in a["points"])
    assert a["unit"]=="mm" and math.dist(x,y)==13 and math.dist(x[:2],y[:2])==5
    print("Calibration yielded 13 mm in 3D, 5 mm in projection.")
