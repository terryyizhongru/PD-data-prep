#!/usr/bin/env python3
"""Produces symlinks of mPower to standardise directory structure

    standardised/MPOWER/metadata/
    standardised/MPOWER/wavs/

"""
from pathlib import Path

SRC = Path("data/raw/MPOWER/mPower")
DEST = Path("data/standardised/MPOWER")

if not (SRC / "audio/vowel").is_dir():
    raise SystemExit(f"not found: {(SRC / 'audio/vowel').resolve()}")

METADATA = [
    "audio_with_demo_updrs_final.csv",
    "audio_with_demo_updrs_complete.csv",
    "README_mPower.md",
]


def link(target: Path, name: Path) -> None:
    if not name.is_symlink():
        name.symlink_to(target.resolve())


(DEST / "metadata").mkdir(parents=True, exist_ok=True)
for item in METADATA:
    link(SRC / item, DEST / "metadata" / item)

(DEST / "wavs").mkdir(parents=True, exist_ok=True)
for wav in sorted((SRC / "audio/vowel").glob("*.wav")):
    link(wav, DEST / "wavs" / wav.name)

print(f"metadata: {len(list((DEST / 'metadata').iterdir()))} links")
print(f"wavs:     {len(list((DEST / 'wavs').iterdir()))} links")
