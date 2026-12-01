#!/usr/bin/env python3
"""
SAP preparation for the complete metadata table.
"""
import csv
import json
from pathlib import Path

META = Path("data/standardised/SAP/metadata")
FULL = Path("data/processed/SAP/metadata/sap_full.csv")
OUT = Path("data/processed/SAP/metadata/sap_complete.csv")
NULL = "null"
SKIP = {"Contributor ID", "Etiology", "Files", "Filename", "Category Description", "Prompt", "Ratings"}
RATING = "Rating: "

def clean(value):
    return ("" if value is None else str(value)).strip() or NULL

def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames, list(reader)

def keep(d):
    return {k.strip(): v for k, v in d.items() if k not in SKIP}

def prepare_sap():
    full_cols, rows = read(FULL)
    by_file = {r["filename"]: {"Split": Path(r["source_path"]).parts[-4]}
               for r in read(META / "paths.csv")[1]}
    for path in sorted(META.glob("*.json")):
        with open(path, encoding="utf-8") as f:
            j = json.load(f)
        for e in j["Files"]:
            r = by_file[e["Filename"].strip()]
            r.update({**keep(j), **keep(e), **keep(e["Prompt"])})
            for x in e["Ratings"]:
                dim = RATING + x["Dimension Description"].strip()
                r[dim] = f"{r[dim]};{x['Level']}" if dim in r else x["Level"]
                r["RatingDate"] = x["RatingDate"]
                if x["Other"].strip():
                    r["Other"] = x["Other"]

    seen = dict.fromkeys(c for r in by_file.values() for c in r)
    cols = [c for c in seen if not c.startswith(RATING)] + sorted(c for c in seen if c.startswith(RATING))

    with open(OUT, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=full_cols + cols, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            found = by_file[Path(row["Path"]).name]
            writer.writerow({**row, **{c: clean(found.get(c)) for c in cols}})
    print(f"{len(rows)} rows, {len(full_cols + cols)} columns -> {OUT}")

if __name__ == "__main__":
    prepare_sap()
