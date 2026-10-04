#!/usr/bin/env python3
"""Validator for the India EV pack specification dataset.

The dataset's whole claim is that every value was read in a maker's own document.
These checks exist to make that claim mechanically true rather than asserted.
"""
import csv, os, re, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(HERE, "data")

ABSENT = {"NOT_PUBLISHED", "NOT_READ", "NOT_STATED", "NOT_NAMED", "NOT_A_FILE",
          "MODEL_NOT_LISTED"}
# NOT_APPLICABLE is a legitimate cell value but it is not an explanation, so a note
# column carrying it counts as empty.
NO_EXPLANATION = ABSENT | {"NOT_APPLICABLE"}

QUALIFIER = {"gross", "usable", "net", "nominal", "maximum_energy", "installed", "rated",
             "none_stated", "NOT_PUBLISHED", "NOT_READ"}
# A qualifier may only be recorded when the maker's own label carries the word.
QUALIFIER_EVIDENCE = {"gross": "gross", "usable": "usable", "net": "net",
                      "nominal": "nominal", "maximum_energy": "maximum energy",
                      "installed": "installed", "rated": "rated"}
LOCATION = {"spec_table_row", "variant_column_heading", "footnote", "marketing_strip",
            "policy_document_header", "owner_manual_table", "body_text", "NOT_PUBLISHED"}
THERMAL = {"liquid", "liquid_with_heater", "air_natural", "air_forced", "NOT_PUBLISHED"}
READ_STATUS = {"read", "NOT_READ", "MODEL_NOT_LISTED"}
# mode_selectable is a range the rider or driver selects, such as a scooter riding mode. It is
# not the maker measuring the same journey a second time, so it never pairs with a certified
# figure in the gap statistic. River's Rush mode against a certification cycle was published as
# the widest gap in the dataset before this value existed.
RANGE_KIND = {"certified", "real_world", "mode_selectable", "unqualified"}
CYCLE = {"MIDC_P1P2", "MIDC_P1_ONLY", "MIDC_FULL", "ARAI_UNSPECIFIED_CYCLE", "IDC", "NEDC",
         "WLTP", "WMTC",
         "AIS_040_REV1", "MIDC_UNSPECIFIED", "MAKER_OWN_MEASURE", "NOT_NAMED"}
CYCLE_EVIDENCE = {
    "MIDC_P1P2": [r"part\s*(?:-|\s)?\s*(?:1|i)\s*(?:\+|and|plus)\s*part\s*(?:-|\s)?\s*(?:2|ii)",
                  r"\bP1\s*\+\s*P2\b"],
    "MIDC_P1_ONLY": [r"part\s*(?:-|\s)?\s*(?:1|i)\b"],
    "MIDC_FULL": [r"MIDC[\s-]*full", r"full\s*MIDC"],
    "MIDC_UNSPECIFIED": [r"\bMIDC\b"],
    "AIS_040_REV1": [r"AIS\s*040"],
    "ARAI_UNSPECIFIED_CYCLE": [r"\bARAI\b"],
    "IDC": [r"\bIDC\b", r"indian\s*driv(?:e|ing)\s*cycle"],
    "WLTP": [r"\bWLTP\b"],
    "NEDC": [r"\bNEDC\b"],
    "WMTC": [r"\bWMTC\b"],
    "MAKER_OWN_MEASURE": [r"internal", r"in[\s-]house", r"own\s*(?:test|measure)", r"real\s*range",
                          r"median\s*driving", r"test\s*condition", r"C75", r"TrueRange",
                          r"real[\s-]*world"],
}

TESTED_BY = {"certifying_authority", "maker_internal", "named_third_party", "NOT_STATED"}
TEXT_LAYER = {"yes", "no", "partial"}
MARKET = {"IN", "DE", "EU", "UK", "US", "GLOBAL"}
# How the document was read. An automated fetch is a weaker read than a browser read,
# because a small model summarised the page instead of a person seeing the table.
READ_METHOD = {"browser", "automated_fetch", "local_file", "not_read"}

# A chemistry value is only allowed when the maker's own words name a chemistry.
# "BYD Blade Battery" names a pack architecture, not a chemistry. "High Energy
# Density Lithium-Ion" names a marketing phrase, not a cathode. This table is the
# only route from verbatim text to a chemistry code.
CHEM_SCOPE = {"traction_pack", "low_voltage_battery", "NOT_APPLICABLE"}

CHEMISTRY_EVIDENCE = {
    "LFP": [r"iron\s*phosphate", r"\bLFP\b"],
    "NMC": [r"nickel\s*manganese\s*cobalt", r"\bNMC\b"],
    "NCA": [r"nickel\s*cobalt\s*alumini?um", r"\bNCA\b"],
    "LTO": [r"lithium\s*titanate", r"\bLTO\b"],
    "lithium_ion_unspecified": [r"lithium[\s-]*ion", r"li[\s-]*ion"],
}

errors, warnings = [], []


def rows(name):
    with open(os.path.join(D, name), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def nonblank(table, i, field, value):
    if value is None or value.strip() == "":
        errors.append(f"{table} line {i}: '{field}' is blank. Every cell must carry a "
                      f"value or an explicit absence token.")
        return False
    return True


def enum(table, i, field, value, allowed):
    if value not in allowed:
        errors.append(f"{table} line {i}: '{field}' is '{value}', which is not one of "
                      f"{sorted(allowed)}")


def main():
    models = rows("models.csv")
    sources = rows("sources.csv")
    pack = rows("pack.csv")
    rng = rows("range.csv")
    disc = rows("disclaimers.csv")
    xm = rows("cross-market.csv")

    model_ids = {m["model_id"] for m in models}
    source_ids = {s["source_id"] for s in sources}
    src_by_id = {s["source_id"]: s for s in sources}

    if len(model_ids) != len(models):
        errors.append("models.csv: duplicate model_id")
    # A grouped row that has been split must not also carry rows of its own, or the same
    # vehicle is counted twice.
    # Only a row that has been replaced by another row may not carry data. An out of scope
    # row is excluded from the counts but its document has still been read.
    sup = {m["model_id"] for m in models
           if m.get("status", "active").startswith(("superseded_by", "renamed_", "not_a_vehicle"))}
    for i, p in enumerate(pack, 2):
        if p["model_id"] in sup:
            errors.append(f"pack.csv line {i}: '{p['model_id']}' is a grouped row superseded by "
                          f"a split. File this against the real model.")

    # ---------- sources ----------
    for i, s in enumerate(sources, 2):
        for k, v in s.items():
            if k == "archive_url":
                continue
            nonblank("sources.csv", i, k, v)
        enum("sources.csv", i, "text_layer", s["text_layer"], TEXT_LAYER)
        enum("sources.csv", i, "market", s["market"], MARKET)
        enum("sources.csv", i, "read_method", s["read_method"], READ_METHOD)
        h = s["sha256"]
        if not (re.fullmatch(r"[0-9a-f]{64}", h) or h in {"PENDING", "NOT_A_FILE"}):
            errors.append(f"sources.csv line {i}: sha256 '{h}' is not 64 hex characters, "
                          f"PENDING, or NOT_A_FILE")
        if not re.match(r"https?://", s["url"]):
            errors.append(f"sources.csv line {i}: url is not an http(s) URL")

    # ---------- pack ----------
    covered, read_ok = set(), set()
    for i, p in enumerate(pack, 2):
        for k, v in p.items():
            nonblank("pack.csv", i, k, v)
        if p["model_id"] not in model_ids:
            errors.append(f"pack.csv line {i}: model_id '{p['model_id']}' is not in models.csv")
        if p["source_id"] not in source_ids:
            errors.append(f"pack.csv line {i}: source_id '{p['source_id']}' is not in sources.csv")
        elif src_by_id[p["source_id"]]["market"] != "IN":
            errors.append(f"pack.csv line {i}: cites '{p['source_id']}', which is a "
                          f"{src_by_id[p['source_id']]['market']} market document. An India row may "
                          f"only cite an India document.")
        covered.add(p["model_id"])
        if p["read_status"] == "read":
            read_ok.add(p["model_id"])

        enum("pack.csv", i, "capacity_qualifier", p["capacity_qualifier"], QUALIFIER)
        enum("pack.csv", i, "capacity_location", p["capacity_location"], LOCATION)
        enum("pack.csv", i, "thermal_management", p["thermal_management"], THERMAL)
        enum("pack.csv", i, "read_status", p["read_status"], READ_STATUS)

        cap = p["capacity_kwh"]
        if cap not in ABSENT:
            # THE RULE. A capacity figure must carry the label it was printed under.
            if p["capacity_label_verbatim"] in ABSENT or not p["capacity_label_verbatim"].strip():
                errors.append(f"pack.csv line {i}: {p['model_id']} states a capacity of {cap} "
                              f"with no verbatim label from the document")
            if p["capacity_location"] == "NOT_PUBLISHED":
                errors.append(f"pack.csv line {i}: {p['model_id']} states a capacity but "
                              f"capacity_location says NOT_PUBLISHED")
            try:
                f = float(cap)
                if not 0.5 <= f <= 250:
                    errors.append(f"pack.csv line {i}: capacity {cap} kWh is outside 0.5 to 250")
            except ValueError:
                errors.append(f"pack.csv line {i}: capacity '{cap}' is not a number")

        # A qualifier word may only be claimed when the document uses it.
        q = p["capacity_qualifier"]
        if q in QUALIFIER_EVIDENCE:
            if QUALIFIER_EVIDENCE[q] not in p["capacity_label_verbatim"].lower():
                errors.append(f"pack.csv line {i}: capacity_qualifier says '{q}' but the wording "
                              f"'{QUALIFIER_EVIDENCE[q]}' does not appear in "
                              f"capacity_label_verbatim '{p['capacity_label_verbatim']}'")

        # Chemistry may only be coded from words the maker actually printed.
        chem = p["chemistry"]
        if chem not in ABSENT:
            if chem not in CHEMISTRY_EVIDENCE:
                errors.append(f"pack.csv line {i}: chemistry '{chem}' is not a recognised code "
                              f"{sorted(CHEMISTRY_EVIDENCE)}")
            else:
                vb = p["chemistry_verbatim"]
                if vb in ABSENT or not any(re.search(pat, vb, re.I)
                                           for pat in CHEMISTRY_EVIDENCE[chem]):
                    errors.append(
                        f"pack.csv line {i}: chemistry is coded '{chem}' but chemistry_verbatim "
                        f"'{vb}' contains no wording that establishes it. A pack brand name or a "
                        f"marketing phrase is not a chemistry.")

        # A quotation that names a different pack size than this row's is not evidence about
        # this row. The 30 kWh Punch was coded LFP from a sentence reading "40kWh LFP prismatic
        # cell battery pack", and the token check alone let it through.
        if chem not in ABSENT and cap not in ABSENT:
            sizes = {m.group(1) for m in re.finditer(r"(\d+(?:\.\d+)?)\s*kWh",
                                                    p["chemistry_verbatim"], re.I)}
            if sizes and cap not in sizes:
                errors.append(
                    f"pack.csv line {i}: chemistry_verbatim names pack size(s) {sorted(sizes)} kWh "
                    f"but this row's capacity is {cap} kWh. A sentence about another variant is "
                    f"not evidence about this one.")

        enum("pack.csv", i, "chemistry_scope", p["chemistry_scope"], CHEM_SCOPE)
        # A chemistry read off a sentence about the 12V battery is not the pack's chemistry.
        # BYD's Sealion 7 page states LFP for the low voltage battery and says nothing about
        # the traction pack, which is exactly the trap this guard exists for.
        if p["chemistry"] not in ABSENT and p["chemistry_scope"] != "traction_pack":
            errors.append(f"pack.csv line {i}: a chemistry code is recorded but chemistry_scope "
                          f"is '{p['chemistry_scope']}'. Only a traction pack chemistry belongs "
                          f"in this column.")
        if p["chemistry"] in ABSENT and p["chemistry_verbatim"] not in ABSENT \
                and p["chemistry_note"] in NO_EXPLANATION:
            errors.append(f"pack.csv line {i}: the maker's battery wording is recorded but no "
                          f"chemistry is coded and chemistry_note does not say why.")

        if p["thermal_management"] not in ABSENT and p["thermal_verbatim"] in ABSENT:
            errors.append(f"pack.csv line {i}: thermal_management is '{p['thermal_management']}' "
                          f"with no verbatim wording behind it")

        if p["read_status"] == "NOT_READ":
            s = src_by_id.get(p["source_id"])
            if s and s["text_layer"] == "yes":
                errors.append(f"pack.csv line {i}: read_status NOT_READ but the source has a "
                              f"text layer. Say why it could not be read.")
        # MODEL_NOT_LISTED is the opposite case: the document was read perfectly well and the
        # maker simply no longer lists the model. It therefore requires a readable source.
        if p["read_status"] == "MODEL_NOT_LISTED":
            s = src_by_id.get(p["source_id"])
            if s and s["text_layer"] != "yes":
                errors.append(f"pack.csv line {i}: MODEL_NOT_LISTED must cite a document that "
                              f"was actually read, so that the absence is evidenced.")

        nv = p["nominal_voltage_v"]
        if nv not in ABSENT:
            try:
                if not 20 <= float(nv) <= 1000:
                    errors.append(f"pack.csv line {i}: nominal voltage {nv} V is implausible")
            except ValueError:
                errors.append(f"pack.csv line {i}: nominal voltage '{nv}' is not a number")

    # ---------- range ----------
    for i, r in enumerate(rng, 2):
        for k, v in r.items():
            nonblank("range.csv", i, k, v)
        if r["model_id"] not in model_ids:
            errors.append(f"range.csv line {i}: model_id '{r['model_id']}' is not in models.csv")
        if r["source_id"] not in source_ids:
            errors.append(f"range.csv line {i}: source_id '{r['source_id']}' is not in sources.csv")
        enum("range.csv", i, "range_kind", r["range_kind"], RANGE_KIND)
        enum("range.csv", i, "cycle_normalised", r["cycle_normalised"], CYCLE)
        enum("range.csv", i, "tested_by", r["tested_by"], TESTED_BY)

        # Every range figure must carry the sentence it was printed in, the same rule the
        # capacity column has had from the start.
        if r["range_verbatim"] in ABSENT or len(r["range_verbatim"]) < 8:
            errors.append(f"range.csv line {i}: a range of {r['range_km']} km with no verbatim "
                          f"wording from the document")
        if r["cycle_normalised"] != "NOT_NAMED" and r["cycle_verbatim"] in ABSENT:
            errors.append(f"range.csv line {i}: cycle_normalised is "
                          f"'{r['cycle_normalised']}' with no verbatim cycle string")
        # THE CYCLE RULE, the twin of the capacity rule. A normalised cycle code may only be
        # recorded when the maker's own wording establishes it.
        cn = r["cycle_normalised"]
        if cn in CYCLE_EVIDENCE:
            cv = r["cycle_verbatim"]
            if cv in ABSENT or not any(re.search(pat, cv, re.I) for pat in CYCLE_EVIDENCE[cn]):
                errors.append(
                    f"range.csv line {i}: cycle_normalised is '{cn}' but cycle_verbatim '{cv}' "
                    f"contains no wording that establishes it.")

        if r["cycle_normalised"] == "NOT_NAMED" and r["cycle_verbatim"] not in ABSENT:
            errors.append(f"range.csv line {i}: cycle_normalised says NOT_NAMED but a verbatim "
                          f"cycle string is present")
        if r["tested_by"] != "NOT_STATED" and r["tested_by_verbatim"] in ABSENT:
            errors.append(f"range.csv line {i}: tested_by is '{r['tested_by']}' with no verbatim "
                          f"wording behind it")
        if not re.fullmatch(r"\d+(-\d+)?", r["range_km"]):
            errors.append(f"range.csv line {i}: range_km '{r['range_km']}' is not a number or a "
                          f"number range")
        if r["model_id"] not in covered:
            warnings.append(f"range.csv line {i}: {r['model_id']} has a range row but no pack row")

    # ---------- disclaimers ----------
    for i, d in enumerate(disc, 2):
        for k, v in d.items():
            nonblank("disclaimers.csv", i, k, v)
        if d["source_id"] not in source_ids:
            errors.append(f"disclaimers.csv line {i}: source_id '{d['source_id']}' is not in "
                          f"sources.csv")
        if len(d["text_verbatim"]) < 15:
            errors.append(f"disclaimers.csv line {i}: text_verbatim is too short to be a "
                          f"disclaimer quoted in full")
        if d["text_verbatim"] != d["text_verbatim"].strip():
            errors.append(f"disclaimers.csv line {i}: text_verbatim has surrounding whitespace")

    # Any source that carries a range figure should have had its disclaimers read.
    disc_sources = {d["source_id"] for d in disc}
    for sid in sorted({r["source_id"] for r in rng} - disc_sources):
        warnings.append(f"source '{sid}' carries a range figure but no disclaimer has been "
                        f"recorded from it. Read the fine print.")

    # ---------- cross market ----------
    # These rows exist only to record where a maker tells another market something it does not
    # tell India. They never feed an India row, and the market guard above enforces that.
    for i, x in enumerate(xm, 2):
        for k, v in x.items():
            nonblank("cross-market.csv", i, k, v)
        for key, want in (("india_source_id", "IN"), ("other_source_id", None)):
            sid = x[key]
            if sid not in source_ids:
                errors.append(f"cross-market.csv line {i}: source_id '{sid}' is not in sources.csv")
                continue
            mkt = src_by_id[sid]["market"]
            if want and mkt != want:
                errors.append(f"cross-market.csv line {i}: india_source_id '{sid}' is a {mkt} "
                              f"document")
            if not want and mkt == "IN":
                errors.append(f"cross-market.csv line {i}: other_source_id '{sid}' is an India "
                              f"document, so there is no cross-market comparison here")
        if x["other_market"] != "NOT_APPLICABLE" and \
                src_by_id.get(x["other_source_id"], {}).get("market") != x["other_market"]:
            errors.append(f"cross-market.csv line {i}: other_market says '{x['other_market']}' but "
                          f"the cited document is not from that market")
        for key in ("india_verbatim", "other_verbatim"):
            if x[key] not in ABSENT and len(x[key]) < 15:
                errors.append(f"cross-market.csv line {i}: {key} is too short to be a quotation")

    # A source that was read but is cited by nothing is an undocumented reading. Either it
    # produced a value, or it produced an absence, and an absence is a row too.
    cited = ({p["source_id"] for p in pack} | {r["source_id"] for r in rng}
             | {d["source_id"] for d in disc}
             | {x["india_source_id"] for x in xm} | {x["other_source_id"] for x in xm})
    for s_ in sources:
        if s_["source_id"] not in cited:
            errors.append(f"sources.csv: '{s_['source_id']}' is read but cited by no row. "
                          f"Record what it said, or record what it did not say.")

    # ---------- denominators ----------
    # Counts exclude grouped rows that have been split, same as STATUS.md.
    active = [m for m in models if m.get("status", "active") == "active"]
    total = len(active)
    read_models = len(covered)
    frac = re.compile(r"\b(\d+)\s+of\s+(\d+)\b")
    for fname in ("README.md", "CHANGELOG.md"):
        path = os.path.join(HERE, fname)
        if not os.path.exists(path):
            continue
        text = open(path, encoding="utf-8").read()
        for m in frac.finditer(text):
            n, d = int(m.group(1)), int(m.group(2))
            allowed = {total, read_models, len(pack), len(rng), len(sources), len(disc)}
            if d not in allowed:
                errors.append(f"{fname}: the phrase '{m.group(0)}' uses a denominator of {d}, "
                              f"which matches nothing the data counts {sorted(allowed)}.")
            if n > d:
                errors.append(f"{fname}: the phrase '{m.group(0)}' has a numerator above its "
                              f"denominator")

    # "N of M" was only half the leak. Prose like "Five makers publish both" or "the 67 model
    # spine" carries a count with no denominator at all, and three of those went stale in the
    # README before anyone noticed. A count in prose is now rejected unless the data supports it.
    COUNTED = r"(?:models?|makers?|documents?|sources?|pack rows?|range rows?|disclaimers?|vehicles?)"
    WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
             "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12}
    counted = re.compile(r"\b(\d+|" + "|".join(WORDS) + r")[\s-]+(?:model\s+)?" + COUNTED + r"\b",
                         re.I)
    livecounts = {total, read_models, len(pack), len(rng), len(sources), len(disc), len(models),
                  len(xm), len({p_["source_id"] for p_ in pack})}
    for fname in ("README.md", "CHANGELOG.md"):
        path = os.path.join(HERE, fname)
        if not os.path.exists(path):
            continue
        for line in open(path, encoding="utf-8"):
            # The changelog is a dated record of what was true at the time, so only the README
            # is held to the live data. The changelog is checked for the "N of M" form only.
            if fname != "README.md":
                continue
            for m in counted.finditer(line):
                raw = m.group(1).lower()
                n = WORDS.get(raw, None)
                if n is None:
                    n = int(raw)
                if n not in livecounts:
                    errors.append(
                        f"README.md: the phrase '{m.group(0).strip()}' states a count the data "
                        f"does not hold {sorted(livecounts)}. Counts belong in STATUS.md, which "
                        f"is generated. Rewrite the sentence without the number.")

    # STATUS.md holds every count and is generated. If it is stale the dataset is lying
    # about itself, so regenerate and compare rather than trusting whoever last edited it.
    try:
        sys.path.insert(0, os.path.join(HERE, "scripts"))
        import stats
        want = stats.build()
        path = os.path.join(HERE, "STATUS.md")
        have = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
        if have != want:
            errors.append("STATUS.md is stale. Run python3 scripts/stats.py")
        # The derived layer is arithmetic over the evidence, so it must never be edited by hand
        # and must never drift from the rows it is computed from.
        import derive
        want_c, want_p = derive.build()
        for fname, want in (("consumption.csv", want_c), ("range-pairs.csv", want_p)):
            dpath = os.path.join(HERE, "derived", fname)
            if not os.path.exists(dpath):
                errors.append(f"derived/{fname} is missing. Run python3 scripts/derive.py")
                continue
            have = list(csv.DictReader(open(dpath, encoding="utf-8")))
            if [{k: str(v) for k, v in r.items()} for r in want] != have:
                errors.append(f"derived/{fname} is stale. Run python3 scripts/derive.py")

        import remaining
        rpath = os.path.join(HERE, "REMAINING.md")
        rhave = open(rpath, encoding="utf-8").read() if os.path.exists(rpath) else ""
        if rhave != remaining.build():
            errors.append("REMAINING.md is stale. Run python3 scripts/remaining.py")
    except Exception as exc:
        errors.append(f"STATUS.md could not be checked: {exc}")

    print(f"models      {total} active, {len(models)} rows in all")
    print(f"pack rows   {len(pack)}  against {read_models} model ids, active and not")
    # Where a maker publishes both a certified figure and its own real world figure, the gap
    # between them is the maker marking its own homework twice. Recomputed every run so it can
    # never go stale in the README.
    def top(x):
        """Top of a range like '350-375', or None when the cell is not numeric at all."""
        try:
            return float(x.split("-")[-1])
        except ValueError:
            return None
    certified = {(r["model_id"], r["variant"]): r["range_km"]
                 for r in rng if r["range_kind"] == "certified"}
    gaps = []
    for r in rng:
        if r["range_kind"] != "real_world":
            continue
        # Pair a real world figure with its model's certified figure. River lists a range per
        # riding mode as separate variants, so an exact variant match is not enough and the
        # certified row's variant is matched as a prefix.
        base = certified.get((r["model_id"], r["variant"]))
        if base is None:
            cands = [c for (m, v), c in certified.items()
                     if m == r["model_id"] and r["variant"].startswith(v)]
            base = cands[0] if len(cands) == 1 else None
        a, b = (top(r["range_km"]), top(base)) if base else (None, None)
        if a is not None and b:
            gaps.append((r["variant"], round(100 * (1 - a / b))))

    cathode = sum(1 for p in pack if p["chemistry"] in {"LFP", "NMC", "NCA", "LTO"})
    print(f"range rows  {len(rng)}")
    print(f"chemistry   {cathode} of {len(pack)} pack rows name a cathode, "
          f"{sum(1 for p in pack if p['chemistry'] == 'lithium_ion_unspecified')} say "
          f"lithium-ion only")
    if gaps:
        print(f"range gap   {len(gaps)} vehicles publish both a certified and a maker real world "
              f"figure, gaps {min(g for _, g in gaps)} to {max(g for _, g in gaps)} percent")
    # A published gap range is the single most quotable number this project produces, and it
    # went stale twice: once when the River riding modes were still inside the statistic, and
    # once when a corrupt Euler verbatim put the top of the range six points too high. Any prose
    # file in the repo that states a gap range must agree with the computed one.
    if gaps:
        lo, hi = min(g for _, g in gaps), max(g for _, g in gaps)
        gaptext = re.compile(r"gaps?\s+(?:runs?\s+)?(\d+)\s+to\s+(\d+)\s+percent", re.I)
        for fname in ("README.md", "CHANGELOG.md", "STATUS.md",
                      os.path.join("..", "..", "FACTS.md")):
            path = os.path.join(HERE, fname)
            if not os.path.exists(path):
                continue
            for line in open(path, encoding="utf-8"):
                # A line that explicitly retracts a figure is allowed to quote the old one.
                if "Do not state" in line or "was a riding mode" in line:
                    continue
                for m in gaptext.finditer(line):
                    if (int(m.group(1)), int(m.group(2))) != (lo, hi):
                        errors.append(
                            f"{os.path.basename(path)}: states '{m.group(0)}' but the data "
                            f"computes {lo} to {hi} percent.")


    print(f"disclaimers {len(disc)}  from {len(disc_sources)} documents")
    print(f"cross-market {len(xm)} paired claims")
    weak = [s["source_id"] for s in sources if s["read_method"] == "automated_fetch"]
    if weak:
        print(f"weak reads  {len(weak)} source(s) read by automated fetch rather than in a "
              f"browser: {', '.join(weak)}")
    print(f"sources     {len(sources)}  "
          f"({sum(1 for s in sources if s['sha256'] == 'PENDING')} hashes pending, "
          f"{sum(1 for s in sources if not s['archive_url'])} not archived)")
    # Both sides against the active spine. The out-of-scope truck rows used to land in the
    # numerator while being excluded from the denominator, which printed a coverage figure two
    # higher than the segment lines in STATUS.md summed to.
    act = {m["model_id"] for m in active}
    print(f"coverage    {len(read_ok & act)} of {total} models read, "
          f"{len((covered - read_ok) & act)} attempted and recorded NOT_READ")
    print()
    for w in warnings:
        print("WARN  " + w)
    for e in errors:
        print("ERROR " + e)
    print()
    if errors:
        print(f"{len(errors)} error(s)")
        return 1
    print(f"0 errors, {len(warnings)} warning(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
