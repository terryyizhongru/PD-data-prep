#!/usr/bin/env python3
"""
Combine the per-dataset shared tables into one; this version does not have the task column yet.

Reads:
data/processed/<DATASET>/metadata/<dataset>_shared.csv

Writes:
data/processed/shared_metadata_no_task.csv
"""
import csv
from collections import Counter
from pathlib import Path

PROCESSED = Path("data/processed")
OUT = PROCESSED / "shared_metadata_no_task.csv"

def sources():
    """Iterate through datasets and find the shared metadata files."""
    found = sorted(PROCESSED.glob("*/metadata/*_shared.csv"))
    if not found:
        raise SystemExit(f"no */metadata/*_shared.csv under {PROCESSED.resolve()}")
    for path in found:
        dataset = path.parent.parent.name
        expected = f"{dataset.lower()}_shared.csv"
        if path.name != expected:
            raise SystemExit(f"{path}: expected to be named {expected}")
    return found


def read_table(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        header = next(reader)
        return header, list(reader)


def combine():
    header, rows, counts = None, [], {}

    for path in sources():
        dataset = path.parent.parent.name
        hdr, table = read_table(path)
        if header is None:
            header = hdr
        elif hdr != header:
            raise SystemExit(f"{path}: header {hdr} does not match {header}")
        counts[dataset] = len(table)
        rows.extend(table)

    path_col = header.index("Path")
    paths = [r[path_col] for r in rows]
    if len(set(paths)) != len(paths):
        seen, dupes = set(), set()
        for p in paths:
            dupes.add(p) if p in seen else seen.add(p)
        raise SystemExit(f"{len(dupes)} Path values appear more than once")

    with open(OUT, "w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)

    diag_col = header.index("Diagnosis")
    diagnosis = Counter(r[diag_col] for r in rows)

    print(f"{len(rows)} rows -> {OUT}")
    for dataset in counts:
        print(f"  {dataset}: {counts[dataset]}")
    print(f"  total: {sum(counts.values())}")
    print("  diagnosis:")
    for label, n in diagnosis.most_common():
        print(f"      {label}: {n}")


if __name__ == "__main__":
    combine()
