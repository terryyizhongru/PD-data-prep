#!/usr/bin/env python3
"""
Keep only the PD and HC rows of the combined shared table.

Reads:  data/processed/shared_metadata_no_task.csv
Writes: data/processed/shared_metadata_no_task_pdhc.csv

The others - Alzheimer, MCI, Alzheimer-Parkinson (from EWADB), Cerebral Palsy, ALS,
Down Syndrome, Stroke (from SAP) are dropped.
"""
import csv
from collections import Counter
from pathlib import Path

SRC = Path("data/processed/shared_metadata_no_task.csv")
OUT = Path("data/processed/shared_metadata_no_task_pdhc.csv")
KEEP = {"PD", "HC"}


def filter_pdhc():
    if not SRC.is_file():
        raise SystemExit(f"not found: {SRC.resolve()}")

    with open(SRC, encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        header = next(reader)
        rows = list(reader)

    diag_col = header.index("Diagnosis")
    ds_col = header.index("Dataset_name")
    kept = [r for r in rows if r[diag_col] in KEEP]
    dropped = Counter(r[diag_col] for r in rows if r[diag_col] not in KEEP)

    with open(OUT, "w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(kept)

    print(f"{len(kept)} rows -> {OUT}")
    print(f"  dropped: {sum(dropped.values())}")
    for label, n in dropped.most_common():
        print(f"      {label}: {n}")
    print("  kept by dataset:")
    for ds, n in sorted(Counter(r[ds_col] for r in kept).items()):
        print(f"      {ds}: {n}")
    print("  kept by diagnosis:")
    for label, n in Counter(r[diag_col] for r in kept).most_common():
        print(f"      {label}: {n}")


if __name__ == "__main__":
    filter_pdhc()
