#!/usr/bin/env python3
"""Split a flat folder of wav symlinks into N chunks.

    standardised/MPOWER/wavs/
    standardised/MPOWER/chunks/00/
    ...
    standardised/MPOWER/chunks/23/
"""
from pathlib import Path

SRC = Path("data/standardised/MPOWER/wavs")
DEST = Path("data/standardised/MPOWER/chunks")
N = 24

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
