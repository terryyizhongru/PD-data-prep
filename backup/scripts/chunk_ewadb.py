#!/usr/bin/env python3
"""Split EWA-DB's flat folder of wav symlinks into N chunks.

    standardised/EWADB/wavs/
    standardised/EWADB/chunks/00/
    ...
    standardised/EWADB/chunks/15/
"""
from pathlib import Path

SRC = Path("data/standardised/EWADB/wavs")
DEST = Path("data/standardised/EWADB/chunks")
N = 16

if not SRC.is_dir():
    raise SystemExit(f"not found: {SRC.resolve()}")

wavs = sorted(SRC.glob("*.wav"))
for i in range(N):
    (DEST / f"{i:02d}").mkdir(parents=True, exist_ok=True)

for i, wav in enumerate(wavs):
    link = DEST / f"{i % N:02d}" / wav.name
    if not link.is_symlink():
        link.symlink_to(wav.resolve())

counts = [len(list((DEST / f"{i:02d}").iterdir())) for i in range(N)]
print(f"{len(wavs)} wavs -> {N} chunks of {min(counts)}-{max(counts)}")
print(f"total linked: {sum(counts)}")
if sum(counts) != len(wavs):
    print(f"!! {len(wavs)} wavs but {sum(counts)} links")
