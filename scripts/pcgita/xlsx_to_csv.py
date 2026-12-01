#!/usr/bin/env python3
"""Convert PC-GITA's metadata xlsx to CSV.
"""
import csv
from pathlib import Path

from openpyxl import load_workbook

SRC = Path("data/standardised/PCGITA/metadata/Copia de PCGITA_metadata.xlsx")
OUT = Path("data/standardised/PCGITA/metadata/PCGITA_metadata.csv")

if not SRC.is_file():
    raise SystemExit(f"not found: {SRC.resolve()}")

wb = load_workbook(SRC, read_only=True, data_only=True)
rows = list(wb[wb.sheetnames[0]].iter_rows(values_only=True))
wb.close()

cleaned = []
for row in rows:
    cells = ["" if c is None else str(c).strip() for c in row]
    if any(cells):
        cleaned.append(cells)

OUT.parent.mkdir(parents=True, exist_ok=True)
with open(OUT, "w", newline="") as f:
    writer = csv.writer(f, lineterminator="\n")
    writer.writerows(cleaned)

print(f"{len(rows)} rows in the sheet, {len(cleaned) - 1} with data -> {OUT}")
