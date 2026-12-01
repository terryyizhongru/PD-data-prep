#!/usr/bin/env python3
"""
Dataset statistics of the processed data, printed as Markdown tables.

Reads:
data/processed/complete_metadata.csv               combined table (speakers, tasks, harmonised columns)
data/processed/<DS>/metadata/<ds>_excluded_v2.csv  excluded items
data/processed/SAP/metadata/sap_complete.csv       SAP Train / Dev split
the processed wavs (header only), for durations

Usage, from /projects/prjs1869:
    python3 data-prep/scripts/stats_report.py --durations <file.tsv> > stats.md
--durations is a cache of "<Path>\t<seconds>" lines: read if it exists, otherwise
written (reading all headers takes about 5 minutes on GPFS).
"""
import argparse
import csv
import statistics as st
import wave
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

csv.field_size_limit(10**9)
PROCESSED = Path("data/processed")
COMBINED = PROCESSED / "complete_metadata.csv"
NULL = "null"
ORDER = ["EWADB", "MPOWER", "NEUROVOZ", "PCGITA", "SAP"]


def durations(rows, cache):
    if cache.exists():
        with open(cache) as f:
            return {p: float(d) for p, d in (line.rstrip("\n").split("\t") for line in f)}

    def one(p):
        with wave.open(p) as w:
            return p, w.getnframes() / w.getframerate()

    paths = list(dict.fromkeys(r["Path"] for r in rows))
    with ThreadPoolExecutor(32) as ex:
        out = dict(ex.map(one, paths, chunksize=256))
    with open(cache, "w") as f:
        f.writelines(f"{p}\t{d}\n" for p, d in out.items())
    return out


def h(sec):
    return f"{sec / 3600:,.1f}"


def num(v):
    return None if v == NULL else float(v)


def table(header, rows):
    print("| " + " | ".join(header) + " |")
    print("|" + "|".join("---" for _ in header) + "|")
    for r in rows:
        print("| " + " | ".join(str(x) for x in r) + " |")
    print()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--durations", type=Path, required=True)
    args = ap.parse_args()

    with open(COMBINED, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    dur = durations(rows, args.durations)

    spk = {}                                   # speaker -> first row (speaker fields are constant)
    rec = defaultdict(Counter)                 # dataset -> diagnosis -> recordings
    sec = defaultdict(Counter)                 # dataset -> diagnosis -> seconds
    task_n, task_s = defaultdict(Counter), defaultdict(Counter)
    per_spk = defaultdict(Counter)
    for r in rows:
        ds, dg, d = r["Dataset_name"], r["Diagnosis"], dur[r["Path"]]
        spk.setdefault(r["Speaker_id"], r)
        rec[ds][dg] += 1
        sec[ds][dg] += d
        task_n[ds][r["Task"]] += 1
        task_s[ds][r["Task"]] += d
        per_spk[ds][r["Speaker_id"]] += 1
    nspk = defaultdict(Counter)
    for r in spk.values():
        nspk[r["Dataset_name"]][r["Diagnosis"]] += 1
    lang = {r["Dataset_name"]: r["Language"] for r in spk.values()}

    print("## Overview\n")
    print(f"Source: `{COMBINED}`; durations from the processed wav headers. "
          "Hours are total audio length. PD / HC / other = speakers.\n")
    out = []
    for ds in ORDER:
        ex = PROCESSED / ds / "metadata" / f"{ds.lower()}_excluded_v2.csv"
        with open(ex, encoding="utf-8-sig") as f:
            exr = list(csv.DictReader(f))
        reasons = Counter(r["reason"] for r in exr)
        other = sum(v for k, v in nspk[ds].items() if k not in ("PD", "HC"))
        all_d = [dur[r["Path"]] for r in rows if r["Dataset_name"] == ds]
        out.append([ds, lang[ds], *(f"{x:,}" for x in (nspk[ds]["PD"], nspk[ds]["HC"], other, sum(nspk[ds].values()))),
                    f"{len(all_d):,}", h(sum(all_d)), f"{st.median(all_d):.1f}",
                    f"{st.median(per_spk[ds].values()):g}",
                    ", ".join(f"{k} {v:,}" for k, v in reasons.most_common()) or "none"])
    tot = [sum(nspk[d]["PD"] for d in ORDER), sum(nspk[d]["HC"] for d in ORDER),
           sum(v for d in ORDER for k, v in nspk[d].items() if k not in ("PD", "HC")), len(spk)]
    out.append(["**total**", "", *(f"{x:,}" for x in tot), f"{len(rows):,}", h(sum(dur[r['Path']] for r in rows)), "", "", ""])
    table(["dataset", "language", "PD", "HC", "other", "speakers", "recordings", "hours",
           "median rec. (s)", "median rec. per speaker", "excluded items (reason)"], out)

    print("## PD and HC: recordings and hours\n")
    table(["dataset", "PD recordings", "PD hours", "HC recordings", "HC hours"],
          [[ds, f"{rec[ds]['PD']:,}", h(sec[ds]["PD"]), f"{rec[ds]['HC']:,}", h(sec[ds]["HC"])] for ds in ORDER])

    print("## Other diagnoses (speakers)\n")
    table(["dataset", "diagnosis", "speakers", "recordings", "hours"],
          [[ds, dg, n, f"{rec[ds][dg]:,}", h(sec[ds][dg])]
           for ds in ORDER for dg, n in nspk[ds].most_common() if dg not in ("PD", "HC")])

    print("## Tasks: recordings (hours)\n")
    tasks = sorted({t for ds in ORDER for t in task_n[ds]})
    table(["task"] + ORDER,
          [[t] + [f"{task_n[ds][t]:,} ({h(task_s[ds][t])})" if task_n[ds][t] else "—" for ds in ORDER]
           for t in tasks])

    print("## Demographics and clinical scores (PD and HC speakers)\n")
    print("Age as mean ± SD [min–max]; Years since diagnosis and Hoehn & Yahr as median [IQR]; "
          "n = speakers with a value. — = not available in the dataset.\n")

    def summ(vals, kind):
        if not vals:
            return "—"
        if kind == "mean":
            return f"{st.mean(vals):.1f} ± {st.stdev(vals) if len(vals) > 1 else 0:.1f} [{min(vals):g}–{max(vals):g}] (n={len(vals)})"
        q = st.quantiles(vals, n=4) if len(vals) > 1 else [vals[0]] * 3
        return f"{st.median(vals):g} [{q[0]:g}–{q[2]:g}] (n={len(vals)})"

    out = []
    for ds in ORDER:
        for dg in ("PD", "HC"):
            g = [r for r in spk.values() if r["Dataset_name"] == ds and r["Diagnosis"] == dg]
            if not g:
                continue
            ages = [a for a in (num(r["Age"]) for r in g) if a is not None]
            sex = Counter(r["Sex"] for r in g)
            known = sex["M"] + sex["F"]
            fem = f"{100 * sex['F'] / known:.0f}% (n={known})" if known else "—"
            ysd = [y for y in (num(r["Years_since_diagnosis"]) for r in g) if y is not None]
            hy = [y for y in (num(r["Hoehn_Yahr"]) for r in g) if y is not None]
            out.append([ds, dg, len(g), summ(ages, "mean"), fem,
                        summ(ysd, "median") if dg == "PD" else "", summ(hy, "median") if dg == "PD" else ""])
    table(["dataset", "group", "speakers", "age", "female", "years since diagnosis", "Hoehn & Yahr"], out)

    with open(PROCESSED / "SAP" / "metadata" / "sap_complete.csv", encoding="utf-8-sig") as f:
        split = Counter()
        seen = set()
        for r in csv.DictReader(f):
            if r["Speaker_id"] not in seen:
                seen.add(r["Speaker_id"])
                split[(r["Split"], r["Diagnosis"])] += 1
    print("## SAP split (speakers)\n")
    table(["split", "PD", "other", "total"],
          [[s, split[(s, "PD")], sum(v for (a, b), v in split.items() if a == s and b != "PD"),
            sum(v for (a, _), v in split.items() if a == s)] for s in ("Train", "Dev")])


if __name__ == "__main__":
    main()
