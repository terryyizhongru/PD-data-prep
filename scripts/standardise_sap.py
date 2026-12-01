#!/usr/bin/env python3
"""Produces symlinks of SAP to standardise directory structure

    standardised/SAP/metadata/
    standardised/SAP/wavs -> scratch  
"""
import csv
from pathlib import Path

SRC = Path("data/raw/SAP/Downsampled")
DEST = Path("data/standardised/SAP")
SCRATCH = Path("/scratch-shared/yzhong/SAP/wavs")
SPLITS = ("Dev", "Train")
EXPECTED_WAVS = 346034

if not SRC.is_dir():
    raise SystemExit(f"not found: {SRC.resolve()}")


def link(target: Path, name: Path) -> None:
    if not target.exists():
        raise SystemExit(f"missing: {target}")
    if not name.is_symlink():
        name.symlink_to(target.resolve())

SCRATCH.mkdir(parents=True, exist_ok=True)
DEST.mkdir(parents=True, exist_ok=True)
if not (DEST / "wavs").is_symlink():
    (DEST / "wavs").symlink_to(SCRATCH)

(DEST / "metadata").mkdir(parents=True, exist_ok=True)
jsons = 0
for split in SPLITS:
    for js in sorted((SRC / split / "extracted").glob("*.json")):
        link(js, DEST / "metadata" / js.name)
        jsons += 1

seen, rows = set(), []
for split in SPLITS:
    for wav in sorted((SRC / split / "extracted").glob("*/*.wav")):
        if wav.name in seen:
            raise SystemExit(f"name collision: {wav.name} from {wav}")
        seen.add(wav.name)
        link(wav, SCRATCH / wav.name)
        rows.append([wav.name, str(wav)])

if len(rows) != EXPECTED_WAVS:
    raise SystemExit(f"expected {EXPECTED_WAVS} wavs, found {len(rows)}")

paths = DEST / "metadata" / "paths.csv"
with open(paths, "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["filename", "source_path"])
    writer.writerows(rows)

print(f"metadata: {jsons} contributor jsons + paths.csv")
print(f"wavs:     {len(rows)} links in {SCRATCH}")
print(f"paths:    {paths} ({len(rows)} rows)")
