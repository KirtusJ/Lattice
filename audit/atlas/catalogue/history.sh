#!/usr/bin/env bash
# From a trusted checkout, run both actual ledger checkpoints in isolation.
set -euo pipefail
out=$(mktemp -d)
echo "$out"
source_repo="$PWD"
export PYTHONDONTWRITEBYTECODE=1
for spec in f1967ca a973c99; do
  mkdir -p "$out/$spec"
  git archive "$spec" | tar -x -C "$out/$spec"
  make -C "$out/$spec" all > "$out/$spec.build.log" 2>&1
done
(
cd "$out/f1967ca"
mv audit/atlas/ledger/gallery.json "$out/old.json"
export GIT_DIR="$source_repo/.git" GIT_OPTIONAL_LOCKS=0
python3 -B audit/atlas/ledger/catalogue.py begin "$out/fresh.sqlite"
python3 -B audit/atlas/ledger/catalogue.py finish "$out/fresh.sqlite"
)
cd "$out/a973c99"
python3 -B audit/atlas/ledger/catalogue.py advance "$out/fresh.sqlite"
./lattice --db "$out/fresh.sqlite" export "$out/fresh.json"
python3 -B - "$out/fresh.json" <<'PY'
import json,sys
def read(name):
    x=json.load(open(name))
    for row in x['revisions']+x['locks']:
        del row['created']
    return x
reference=read("audit/atlas/ledger/gallery.json")
fresh=read(sys.argv[1])
assert reference==fresh,(len(reference["revisions"]),len(fresh["revisions"]))
print(len(fresh["heads"]),"records",len(fresh["revisions"]),"revisions",len(fresh["locks"]),"locks. Equal after excluding created timestamps.")
PY
