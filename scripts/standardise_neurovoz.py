#!/usr/bin/env python3
"""Produces symlinks of NeuroVoz to standardise directory structure

    standardised/NEUROVOZ/metadata/
    standardised/NEUROVOZ/wavs/
"""
from pathlib import Path

SRC = Path("data/raw/NEUROVOZ/neurovoz_v3")
DEST = Path("data/standardised/NEUROVOZ")

if not (SRC / "audios").is_dir():
    raise SystemExit(f"not found: {(SRC / 'audios').resolve()}")

METADATA = [
    "metadata/metadata_pd.csv",
    "metadata/metadata_hc.csv",
    "audio_features/audio_features.csv",
    "grbas",
    "transcriptions",
]


def link(target: Path, name: Path) -> None:
    if not name.is_symlink():
        name.symlink_to(target.resolve())


(DEST / "metadata").mkdir(parents=True, exist_ok=True)
for item in METADATA:
    link(SRC / item, DEST / "metadata" / Path(item).name)

(DEST / "wavs").mkdir(parents=True, exist_ok=True)
for wav in sorted((SRC / "audios").glob("*.wav")):
    link(wav, DEST / "wavs" / wav.name)

print(f"metadata: {len(list((DEST / 'metadata').iterdir()))} links")
print(f"wavs:     {len(list((DEST / 'wavs').iterdir()))} links")
