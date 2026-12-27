#!/usr/bin/env bash
# Run with bash from the trusted project root. Requires Python Playwright and Chromium.
set -euo pipefail
checks="$(cd "$(dirname "$0")" && pwd)"
scratch="$(mktemp -d)"
echo "Evidence in $scratch"
export PYTHONDONTWRITEBYTECODE=1
python3 -B "$checks/links.py" | tee "$scratch/links.log"
mkdir -p "$scratch/review" "$scratch/canonical"
git archive HEAD | tar -x -C "$scratch/review"
cd "$scratch/review"
make clean > ../build.log
make all >> ../build.log
python3 -Bu "$checks/docs_cli.py" | tee ../docs_cli.log
python3 -Bu "$checks/tie.py" | tee ../tie.log
python3 -Bu "$checks/atlas.py" ../reader | tee ../reader.log
ATLAS_CAPTURE="$scratch/canonical" LATTICE_ENGINE=chromium python3 -B test/atlas_browser.py -v Reader.test_printed_sky Reader.test_dense_pair 2>&1 | tee ../canonical.log
python3 -B audit/atlas/gallery/screens.py --capture ../canonical > ../nine.sha256
for shot in docs/screens/*; do
    leaf="$(basename "$shot")"
    actual="../canonical/$leaf"
    if cmp -s "$shot" "$actual"; then
        echo "$leaf exact"
    elif command -v compare > /dev/null && command -v convert > /dev/null; then
        pixels=$(compare -metric AE "$shot" "$actual" null: 2>&1 || true)
        bounds=$(convert "$shot" "$actual" -compose difference -composite -trim -format '%wx%h%X%Y' info:)
        echo "$leaf diff $pixels pixels in $bounds"
    else
        echo "$leaf differs"
    fi
done | tee ../match.log
