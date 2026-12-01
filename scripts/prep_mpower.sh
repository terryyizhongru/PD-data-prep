#!/bin/bash

#SBATCH --job-name=prep_mpower
#SBATCH --partition=genoa
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=24
#SBATCH --time=03:00:00
#SBATCH --output=/projects/prjs1869/logs/%x-%j.out
#SBATCH --error=/projects/prjs1869/logs/%x-%j.err

set -euo pipefail

module purge
module load 2024
module load SoX/14.4.2-GCCcore-13.3.0

# both appear in the .out log, so a failure is diagnosable from the log alone
which sox
sox --version

cd /projects/prjs1869

N=24
OUT=data/processed/MPOWER

pids=()
for i in $(seq -w 0 $((N - 1))); do
    python3 data-prep/scripts/prepare_audio.py \
        --wav-dir    "data/standardised/MPOWER/chunks/$i" \
        --output-dir "$OUT/chunk_$i" &
    pids+=($!)
done
echo "launched ${#pids[@]} processes"

fail=0
for p in "${pids[@]}"; do
    wait "$p" || fail=1
done
if [ "$fail" -ne 0 ]; then
    echo "at least one chunk failed — not merging, see the .err log" >&2
    exit 1
fi

mkdir -p "$OUT/wavs"
for i in $(seq -w 0 $((N - 1))); do
    mv "$OUT/chunk_$i"/* "$OUT/wavs/"
    rmdir "$OUT/chunk_$i"
done

echo "done: $(ls "$OUT/wavs" | wc -l) files in $OUT/wavs"
