"""Optional independent schema checks after make all."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from jsonschema import Draft202012Validator

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def validator(name):
    shape = read(HERE/(name+".schema.json"))
    Draft202012Validator.check_schema(shape)
    return Draft202012Validator(shape)


def check():
    metric, atlas = validator("metric"), validator("atlas")
    sample = ROOT/"examples/Local-Group.json"
    fixture = HERE/"examples/bench.json"
    validator("workspace").validate(read(sample))
    validator("changes").validate(read(fixture))
    count = 0
    for row in read(sample)["revisions"] + read(fixture)["changes"][:2]:
        for c in row["components"]:
            if c["type"] == "lattice/metric/v1":
                metric.validate(c)
                count += 1
    assert count == 108
    for bad in (dict(unit="u"), dict(priority=True), dict(radius=0), dict(xyz=[1e-309,0,0]), dict(xyz=[1])):
        assert not metric.is_valid({**read(fixture)["changes"][0]["components"][0], **bad})
    with TemporaryDirectory() as directory:
        def cli(db, *args):
            return json.loads(subprocess.check_output([ROOT/"lattice","--db",db,*args],cwd=ROOT,timeout=30))

        db = Path(directory)/"bench.sqlite"
        cli(db,"init","Bench")
        cli(db,"apply",fixture)
        packets = [cli(sample,"atlas"),cli(db,"atlas","--lock","As drawn")]
        for data in packets:
            atlas.validate(data)
            bad = deepcopy(data)
            bad["points"][0]["info"]["unexpected"] = True
            assert not atlas.is_valid(bad)
            assert not atlas.is_valid(dict(data,space="coordinates"))
            assert not atlas.is_valid(dict(data,points=[]))
        print(count,"metric components, two atlas packets and 11 rejected shape controls")


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    check()
