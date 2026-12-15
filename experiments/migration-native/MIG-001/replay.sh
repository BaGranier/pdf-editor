#!/usr/bin/env bash
# From the repository root, with the locked inputs already available.
set -euo pipefail
ticket=experiments/migration-native/MIG-001
cache="$PWD/.cache/MIG-001"
out="$PWD/data/output/MIG-001"
mkdir -p "$out"
run=$(mktemp -d "$cache/replay.XXXXXXXX")
results=$(mktemp -d "$out/replay.XXXXXXXX")
mkdir "$run"/{home,tmp,inputs}
while IFS=$'\t' read -r name hash url; do
    [[ "$name" != */* && -f "$cache/$name" && ! -L "$cache/$name" ]]
    cp "$cache/$name" "$run/inputs/$name"
done < "$ticket/inputs.tsv"

audit() {
    env -i PATH="$PATH" HOME="$run/home" TMPDIR="$run/tmp" LC_ALL=C.UTF-8 \
        python -ISB "$ticket/audit.py" --cache "$run/inputs" --output "$results/$1" "${@:2}"
}

audit initial
for item in OFL.txt mupdf-0.8.0.crate; do
    mv "$run/inputs/$item" "$run/$item"
    status=0
    audit "$item" >"$results/$item.log" 2>&1 || status=$?
    mv "$run/$item" "$run/inputs/$item"
    [[ $status == 1 ]]
    grep -Fx "REFUS documentaire — entrée absente $item" "$results/$item.log"
done
status=0
audit repeat --gate >"$results/gate.log" 2>&1 || status=$?
[[ $status == 2 ]]
grep -F 'BLOCKED' "$results/gate.log"
for file in "$results/initial/"*.tsv; do
    cmp "$file" "$results/repeat/${file##*/}"
done
echo "Deux reconstructions identiques, deux retraits physiques refusés, droits suspendus."
