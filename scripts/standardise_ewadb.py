#!/usr/bin/env python3
"""Produces symlinks of EWA-DB to standardise directory structure

    standardised/EWADB/metadata/
    standardised/EWADB/wavs/

    Parkinson/alwk77p701/phonation/vokal.wav -> alwk77p701_phonation_vokal.wav
"""
import csv
from pathlib import Path

SRC = Path("data/raw/EWADB/EWA-DB")
DEST = Path("data/standardised/EWADB")
METADATA = ["SPEAKERS.TSV", "FILES.TSV", "README.TXT"]
EXPECTED_WAVS = 68840

if not SRC.is_dir():
    raise SystemExit(f"not found: {SRC.resolve()}")


def link(target: Path, name: Path) -> None:
    if not target.exists():
        raise SystemExit(f"missing: {target}")
    if not name.is_symlink():
        name.symlink_to(target.resolve())


(DEST / "metadata").mkdir(parents=True, exist_ok=True)
for item in METADATA:
    link(SRC / item, DEST / "metadata" / item)

(DEST / "wavs").mkdir(parents=True, exist_ok=True)

seen, rows = set(), []
for wav in sorted(SRC.rglob("*.wav")):
    rel = wav.relative_to(SRC)
    if len(rel.parts) != 4:
        raise SystemExit(f"expected <group>/<speaker>/<task>/<item>.wav, got {rel}")
    _group, speaker, task, item = rel.parts
    name = f"{speaker}_{task}_{item}"
    if name in seen:
        raise SystemExit(f"name collision: {name} from {rel}")
    seen.add(name)
    link(wav, DEST / "wavs" / name)
    rows.append([name, str(SRC / rel)])

if len(rows) != EXPECTED_WAVS:
    raise SystemExit(f"expected {EXPECTED_WAVS} wavs, found {len(rows)}")

paths = DEST / "metadata" / "paths.csv"
with open(paths, "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["filename", "source_path"])
    writer.writerows(rows)

print(f"metadata: {len(list((DEST / 'metadata').iterdir()))} entries")
print(f"wavs:     {len(rows)} links")
print(f"paths:    {paths} ({len(rows)} rows)")
