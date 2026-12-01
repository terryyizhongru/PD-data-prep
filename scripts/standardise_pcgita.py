#!/usr/bin/env python3
"""Produces symlinks of PC-GITA to standardise directory structure

    standardised/PCGITA/metadata/
    standardised/PCGITA/wavs/
"""
import csv
from pathlib import Path

SRC = Path("data/raw/PCGITA/PC-GITA")
DEST = Path("data/standardised/PCGITA")
METADATA = ["Copia de PCGITA_metadata.xlsx"]
EXPECTED_WAVS = 6414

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
    name = wav.name
    if name in seen:
        n = 2
        while f"{wav.stem}_{n}{wav.suffix}" in seen:
            n += 1
        name = f"{wav.stem}_{n}{wav.suffix}"
        print(f"duplicate name, linked as {name}: {rel}")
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
