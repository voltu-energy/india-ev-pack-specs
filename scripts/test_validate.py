import csv, os, shutil, subprocess, sys, tempfile

SRC = os.getcwd()

CASES = [
    ("capacity with no verbatim label",
     "pack.csv", lambda r: r[0].update({"capacity_label_verbatim": "NOT_PUBLISHED"}),
     "no verbatim label"),
    ("claiming usable when the document never says it",
     "pack.csv", lambda r: r[0].update({"capacity_qualifier": "usable"}),
     "does not appear in capacity_label_verbatim"),
    ("coding a chemistry from a brand name",
     "pack.csv", lambda r: r[0].update({"chemistry": "NMC"}),
     "contains no wording that establishes it"),
    ("thermal management with no verbatim",
     "pack.csv", lambda r: r[0].update({"thermal_verbatim": "NOT_PUBLISHED"}),
     "no verbatim wording behind it"),
    ("blank cell",
     "pack.csv", lambda r: r[0].update({"dc_peak_kw": ""}),
     "is blank"),
    ("impossible capacity",
     "pack.csv", lambda r: r[0].update({"capacity_kwh": "4500"}),
     "outside 0.5 to 250"),
    ("unknown model_id",
     "pack.csv", lambda r: r[0].update({"model_id": "ghost--car"}),
     "is not in models.csv"),
    ("cycle code with no verbatim string",
     "range.csv", lambda r: r[0].update({"cycle_verbatim": "NOT_NAMED"}),
     "no verbatim cycle string"),
    ("claiming who tested with no wording",
     "range.csv", lambda r: r[4].update({"tested_by_verbatim": "NOT_STATED"}),
     "no verbatim wording behind it"),
    ("invented cycle code",
     "range.csv", lambda r: r[0].update({"cycle_normalised": "MIDC_P3"}),
     "not one of"),
    ("range that is not a number",
     "range.csv", lambda r: r[0].update({"range_km": "about 500"}),
     "not a number or a number range"),
    ("chemistry read off the 12V battery",
     "pack.csv", lambda r: r[0].update({"chemistry_scope": "low_voltage_battery"}),
     "Only a traction pack chemistry belongs"),
    ("maker battery wording with no chemistry and no note",
     "pack.csv", lambda r: r[15].update({"chemistry_note": "NOT_APPLICABLE"}),
     "chemistry_note does not say why"),
    ("disclaimer clipped instead of quoted in full",
     "disclaimers.csv", lambda r: r[0].update({"text_verbatim": "may vary"}),
     "too short to be a disclaimer"),
    ("an India row citing a German document",
     "pack.csv", lambda r: r[0].update({"source_id": "byd-de-blade-page"}),
     "An India row may only cite an India document"),
    ("a cross-market pair whose other side is an India document",
     "cross-market.csv", lambda r: r[0].update({"other_source_id": "byd-blade-page"}),
     "there is no cross-market comparison here"),
    ("a stale generated STATUS.md",
     "pack.csv", lambda r: r.append(dict(r[0], model_id=r[0]["model_id"], variant="ghost")),
     "STATUS.md is stale"),
    ("a source read but cited by nothing",
     "sources.csv", lambda r: r.append(dict(r[0], source_id="ghost-doc")),
     "cited by no row"),
    ("a range figure with no verbatim wording",
     "range.csv", lambda r: r[0].update({"range_verbatim": "NOT_NAMED"}),
     "with no verbatim wording from the document"),
    ("a cycle code with no wording to establish it",
     "range.csv", lambda r: r[0].update({"cycle_normalised": "WLTP"}),
     "contains no wording that establishes it"),
    ("a chemistry quoted from a different variant",
     "pack.csv", lambda r: [p.update({"chemistry": "LFP",
                                      "chemistry_verbatim": "99 kWh LFP pack",
                                      "chemistry_scope": "traction_pack",
                                      "chemistry_note": "NOT_APPLICABLE"})
                            for p in r if p["capacity_kwh"] == "61"][0],
     "is not evidence about this one"),
    ("a riding mode counted as a maker real world figure",
     "range.csv", lambda r: [x.update({"range_kind": "nonsense"})
                             for x in r if x["range_kind"] == "mode_selectable"][0],
     "'range_kind' is 'nonsense'"),
    ("truncated hash",
     "sources.csv", lambda r: r[0].update({"sha256": "627a2058"}),
     "not 64 hex characters"),
]

# A case whose file name ends in .md mutates the text of that file at the dataset root rather
# than the rows of a CSV in data/.
TEXT_CASES = [
    ("a stale count written into the README prose", "README.md",
     lambda t: t + "\n\nFive makers publish both figures, across 67 models.\n",
     "states a count the data does not hold"),
    ("a stale gap range written into the README prose", "README.md",
     lambda t: t + "\n\nThe gap runs 9 to 56 percent.\n",
     "but the data computes"),
]

passed = failed = 0
for name, fname, mutate, expect in CASES + TEXT_CASES:
    with tempfile.TemporaryDirectory() as td:
        shutil.copytree(SRC, os.path.join(td, "ds"),
                        ignore=shutil.ignore_patterns(".git"))
        if fname.endswith(".md"):
            path = os.path.join(td, "ds", fname)
            open(path, "w", encoding="utf-8").write(
                mutate(open(path, encoding="utf-8").read()))
            out = subprocess.run([sys.executable, os.path.join(td, "ds", "scripts", "validate.py")],
                                 capture_output=True, text=True)
            ok = out.returncode == 1 and expect in out.stdout
            print(("PASS  " if ok else "FAIL  ") + name)
            if not ok:
                print("      expected substring:", expect)
                print("      " + (out.stdout or out.stderr).replace("\n", "\n      ")[:600])
            passed += ok; failed += not ok
            continue
        path = os.path.join(td, "ds", "data", fname)
        rows = list(csv.DictReader(open(path, encoding="utf-8")))
        fn = list(rows[0].keys())
        mutate(rows)
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fn); w.writeheader(); w.writerows(rows)
        out = subprocess.run([sys.executable, os.path.join(td, "ds", "scripts", "validate.py")],
                             capture_output=True, text=True)
        ok = out.returncode == 1 and expect in out.stdout
        print(("PASS  " if ok else "FAIL  ") + name)
        if not ok:
            print("      expected substring:", expect)
            print("      rc:", out.returncode)
            print("      " + (out.stdout or out.stderr).replace("\n", "\n      ")[:600])
        passed += ok; failed += not ok

print(f"\n{passed} guards fired, {failed} did not")
sys.exit(1 if failed else 0)
