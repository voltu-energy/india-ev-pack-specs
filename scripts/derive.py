#!/usr/bin/env python3
"""Generate the derived layer from the read evidence.

Everything under data/ is what a maker printed. Nothing in it is computed. This script
produces the arithmetic that follows from those rows, and writes it to derived/, so the
boundary between "the maker said this" and "we divided two of their numbers" stays visible
in the directory structure rather than in a column nobody reads.

Regenerated and compared by the validator on every run, like STATUS.md.
"""
import csv, os, re
from collections import defaultdict

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(HERE, "data")
OUT = os.path.join(HERE, "derived")


def rows(name):
    with open(os.path.join(D, name), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def nums(s):
    return [int(x) for x in re.findall(r"\d+", s)]


def top(s):
    n = nums(s)
    return max(n) if n else None


def build():
    rng, pack = rows("range.csv"), rows("pack.csv")
    models = {m["model_id"]: m for m in rows("models.csv")}

    # Capacity, preferring an exact variant match over the model's first row.
    # A variant whose own pack row states no capacity must NOT inherit a sibling variant's
    # figure. Ather sells one Rizta variant code at "2.7 kWh / 2.9 kWh" against a single range,
    # and falling back to the 3.5 kWh sibling produced a consumption figure for a pairing the
    # maker never published.
    cap, qual, known_variants = {}, {}, set()
    for p in pack:
        known_variants.add((p["model_id"], p["variant"]))
        try:
            c = float(p["capacity_kwh"])
        except ValueError:
            continue
        cap[(p["model_id"], p["variant"])] = c
        qual[(p["model_id"], p["variant"])] = p["capacity_qualifier"]
        cap.setdefault(p["model_id"], c)
        qual.setdefault(p["model_id"], p["capacity_qualifier"])

    # ---------- implied consumption ----------
    # The published pack size divided by the maker's own certified range. This is NOT the
    # vehicle's efficiency. It is efficiency multiplied by (published kWh / usable kWh), so a
    # low figure means the published number is close to usable or the range is generous, and a
    # high one means a large hidden buffer or a thirsty car. The dataset cannot separate those,
    # which is the whole denominator problem. What it can do is show the size of the spread.
    cons = []
    for r in rng:
        if r["range_kind"] != "certified":
            continue
        k = (r["model_id"], r["variant"])
        if k in known_variants and k not in cap:
            continue  # the variant exists and publishes no capacity. Do not borrow one.
        c = cap.get(k) or cap.get(r["model_id"])
        km = top(r["range_km"])
        if not c or not km:
            continue
        m = models[r["model_id"]]
        cons.append(dict(
            model_id=r["model_id"], maker=m["maker"], model=m["model"], segment=m["segment"],
            variant=r["variant"], capacity_kwh=f"{c:g}",
            capacity_qualifier=qual.get(k) or qual.get(r["model_id"], "NOT_PUBLISHED"),
            certified_km=km, cycle_normalised=r["cycle_normalised"],
            implied_wh_per_km=f"{1000 * c / km:.1f}", source_id=r["source_id"]))
    cons.sort(key=lambda x: (x["segment"], x["cycle_normalised"], float(x["implied_wh_per_km"])))

    # ---------- certified against the maker's own real world figure ----------
    cert, real = {}, {}
    for r in rng:
        k = (r["model_id"], r["variant"])
        if r["range_kind"] == "certified":
            cert.setdefault(k, r)
        if r["range_kind"] == "real_world":
            real.setdefault(k, r)
    pairs = []
    for k, rw in real.items():
        c = cert.get(k)
        if not c:
            for ck, cv in cert.items():
                if ck[0] == k[0] and (k[1].startswith(ck[1]) or ck[1].startswith(k[1])):
                    c = cv
                    break
        if not c:
            continue
        ct, rt = top(c["range_km"]), top(rw["range_km"])
        pairs.append(dict(
            model_id=k[0], maker=models[k[0]]["maker"], segment=models[k[0]]["segment"],
            variant=k[1], certified_km=ct, real_world_km=rt,
            gap_percent=round(100 * (1 - rt / ct)),
            real_to_certified=f"{rt / ct:.3f}",
            certified_is_multiple_of_5="yes" if all(v % 5 == 0 for v in nums(c["range_km"])) else "no",
            real_world_is_multiple_of_5="yes" if all(v % 5 == 0 for v in nums(rw["range_km"])) else "no",
            certified_source=c["source_id"], real_world_source=rw["source_id"]))
    pairs.sort(key=lambda x: (x["maker"], x["gap_percent"]))
    return cons, pairs


def write():
    cons, pairs = build()
    os.makedirs(OUT, exist_ok=True)
    for name, data in (("consumption.csv", cons), ("range-pairs.csv", pairs)):
        with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0].keys()))
            w.writeheader()
            w.writerows(data)
    return cons, pairs


if __name__ == "__main__":
    c, p = write()
    print(f"derived/consumption.csv: {len(c)} rows")
    print(f"derived/range-pairs.csv: {len(p)} rows")
