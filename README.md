# India EV pack specifications

What India's electric vehicle makers publish about the battery pack, read in the maker's own
document, quoted as printed, with the file hashed.

This is the companion to the India EV battery warranty dataset. It is seeded from that
dataset's maker and model rows and joined to it on `model_id`, so a warranty threshold can be
read next to the number that threshold is a percentage of. The spine has grown past the
warranty dataset since: grouped warranty rows are split where the pack specs differ, and
models the warranty dataset never listed are added with `warranty_source_id` set to
`NOT_IN_WARRANTY_DATASET`.

## Why it exists

The warranty dataset found capacity retention thresholds. Tata warrants 70 percent. Mahindra
warrants 85, 75 and 70 percent at three points. A threshold is a fraction, and a fraction
needs a denominator.

Most pack rows read so far give a capacity figure with no word attached. Not gross,
not usable, nothing. Between gross and usable sits a buffer the battery management system
reserves and the driver never sees, so an owner who measured their pack perfectly still could
not tell which number the warranty divides by.

A handful are different, and they are the interesting ones.

Only Mercedes-Benz and VinFast say `usable` outright, and the second one changes the
argument.

Mercedes-Benz says it across its electric range. The EQS brochure prints `Battery energy content,
usable (WLTP) 107.8 kWh` in its specification table, the EQS SUV brochure says `It has a usable
energy content of up to 122 kWh`, and the Maybach EQS SUV and CLA 200 pages both give
`Usable energy content of battery`.

**VinFast says it on every car it sells here.** Its VF 6, VF 7, VF MPV7 and Limo Green
brochures all head the row `Usable Battery Capacity`. These are not crore-plus cars. A maker
that entered India recently prints the number the incumbents have been leaving undefined for
years, in the same kind of document, for the same kind of buyer.

So the disclosure is possible, it is already happening in India, and it is not a luxury
feature. STATUS.md carries the current tally by qualifier.

Volvo comes closest to joining them. The EC40, EX30 and EX90 pages all print `Battery energy
(nominal)`, which at least names which number it is.

The Tata Tigor.ev owner's manual says `Vehicle battery pack has a maximum energy of 24 kWh`.
That is a qualifier, and it points the other way, at the gross figure.

Ather calls its figure `Installed capacity` on every model it sells. Installed is also a
qualifier, and it also means the gross number. So of everyone who
says anything at all, only Mercedes names the figure the driver can actually use.

Two more things fall out of reading the same documents.

**Range figures on the showroom floor are not comparable.** Eight distinct test cycles are in
use across this dataset and STATUS.md counts them. MIDC Part 1 plus Part 2 is the Indian
certification cycle for passenger cars and IDC is the one for two and three wheelers, but a
large share of range rows name no cycle at all. BYD quotes NEDC, the European cycle retired years
ago, and states in its own footnote that the number comes from internal test conditions, or
from a test house in Spain under ECE R101. Nothing on either page tells a buyer the two
numbers were produced by different tests run by different parties. The `tested_by` column
exists for this.

**The makers who publish two range figures tell you the certified one is a long way high.**
Makers across all three segments publish both a certified figure and their own real world
figure. STATUS.md carries the current list, vehicle by vehicle, with the gap for each, and it
is regenerated on every validator run.

Where they put the two numbers is the finding. The commercial makers, Mahindra Last Mile,
Euler and Altigreen, print the real world figure in the specification table or lead with it
outright. The passenger makers bury it. MG puts the optimistic number in the hero strip and
the honest one in FAQ structured data behind a collapsed accordion. Mahindra's BE 6 page goes
further: the entire specification set, both ranges included, exists only in the page's JSON-LD
structured data, and the page a buyer sees renders navigation and a footer and nothing else.

River is the only maker read so far that publishes a range for every riding mode. Ride the
Indie the way its fastest mode invites and the maker's own table says 70 km against a
certified 160 km. Nobody else lets a buyer see that. Those rows carry `range_kind` of
`mode_selectable` and are deliberately kept out of the certified-against-real-world gap, because
a mode the rider chooses is not the maker measuring the same journey twice. An earlier version of
this file published the Rush mode difference as the widest gap in the dataset, which was a
category error.

The makers that publish only the certified number are the majority, and STATUS.md names the
ones that publish both. The real world figures are
themselves the maker's own measurement under its own conditions, which Mahindra spells out as
`moderate ambient temperature, City Drive with Low HVAC, Dry road and Optimal Drive Mode`. So
the spread in STATUS.md is the gap the makers will admit to, measured on a good day.

**The fine print is where the claim actually lives.** Where a maker names who produced its
second, friendlier figure, it names itself. Roughly half the real world rows in the dataset name
nobody at all, which `tested_by` records as NOT_STATED. Tata: `Estimated real world range as per Internal reference.` Mahindra:
`As per tests conducted internally with moderate ambient temperature, City Drive with Low
HVAC, Dry road and Optimal Drive Mode.` BYD: `The 567 km driving range is NEDC tested. The
range figure is based on internal test condition.` Mahindra's wording is the one to read
twice, because moderate ambient temperature and low HVAC is not an Indian summer with the air
conditioning on. Every disclaimer in every document read is quoted in full in
`data/disclaimers.csv`, which is why that file exists.

**Chemistry and cooling are published, just not where buyers look.** The Tata Nexon.ev owner's
manual prints `Battery   45 kWh Lithium Iron Phosphate` and `Nominal voltage   307.2 V`.
Neither appears in the Nexon brochure. This matters to an owner because lithium iron phosphate
and nickel manganese cobalt want different daily charging habits, and because a naturally air
cooled pack in an Indian summer is a different machine from a liquid cooled one.

## Status

This dataset is incomplete and says so in its own numbers. Every count lives in
[STATUS.md](STATUS.md), which is generated by `scripts/stats.py` and checked by the validator
on every run, so it cannot go stale. Nothing in this README is a count.

The two-wheeler and three-wheeler half is the thinnest, and that is where the dataset is
likely to be most useful, because Indian electric scooters are largely passively cooled, live
parked in the sun, and the 2022 fires were thermal.

## Files

| File | What it holds |
|---|---|
| `data/models.csv` | The model spine, with the warranty dataset's source id for joining |
| `data/sources.csv` | Every document read, with type, date, text layer, access notes and hash |
| `data/pack.csv` | One row per model and variant: capacity, chemistry, voltage, cooling, charge rates |
| `data/range.csv` | One row per published range figure, with the cycle and who ran the test |
| `data/disclaimers.csv` | The fine print, quoted in full, from every document read |
| `data/cross-market.csv` | Where a maker tells another market something it does not tell India |
| `scripts/validate.py` | The checks below |
| `scripts/test_validate.py` | Breaks the data on purpose and asserts each check fires |
| `derived/consumption.csv` | Generated. Published kWh over the maker's own certified range |
| `derived/range-pairs.csv` | Generated. Every certified and real world pair, with gap and ratio |
| `scripts/derive.py` | Generates the derived layer |
| `scripts/stats.py` | Generates STATUS.md |
| `scripts/remaining.py` | Generates REMAINING.md |

## The rules the validator enforces

A dataset like this is only worth anything if its discipline is mechanical rather than
promised. These are the checks that carry weight.

1. A capacity figure must carry the verbatim label it was printed under, from the same
   document.
2. A qualifier of gross, usable, net or nominal may only be recorded when that word appears in
   the verbatim label. This is the check the whole dataset turns on.
3. A chemistry code may only be recorded when the maker's own words establish it. A pack brand
   name does not. `BYD Blade Battery` is recorded as the verbatim wording with no chemistry
   code attached, because Blade names an architecture. The quotation must also be about this
   row's variant: a sentence naming a pack size this row does not have is rejected, because the
   30 kWh Punch was once coded from a sentence about the 40 kWh pack.
4. A thermal management value needs the verbatim wording behind it.
5. A normalised test cycle needs the verbatim cycle string, and the reverse. A cycle code may
   only be recorded when the maker's own wording establishes it, the same rule the capacity
   qualifier has. This rule was added after an outside review found the same AIS 040 footnote,
   printed word for word by a pair of makers, normalised to a different code in each case, and
   a WLTP code sitting on a sentence that does not say WLTP.
6. A `tested_by` value other than NOT_STATED needs the wording that establishes it.
7. Every cell carries a value or an explicit absence token. Blanks are rejected.
8. Every hash is 64 hex characters, or PENDING, or NOT_A_FILE for an HTML page.
9. A chemistry may only be recorded against the traction pack. BYD's Sealion 7 page states
   Lithium Iron Phosphate for the low voltage 12V battery, which is a different battery, and
   `chemistry_scope` exists so that sentence can never be read onto the pack.
10. Where the maker's battery wording is recorded but no chemistry is coded, `chemistry_note`
    must say why.
11. Any document that carries a range figure must have had its disclaimers read. The validator
    warns until it has.
12. Any phrase of the form "N of M" in this README or the changelog must use a denominator the
    data supports.
13. A bare count in this README's prose, of the form `<number> makers` or `<number> model
    spine`, must match a number the data actually holds. Counts belong in STATUS.md, which is
    generated. Both of these checks exist because an earlier dataset in this family shipped a
    stale denominator, and because three stale prose counts survived the first check by not
    having a denominator at all.
14. STATUS.md, REMAINING.md and everything under `derived/` are regenerated and compared on
    every run, so none of them can drift from the data. Nothing under `data/` is computed and
    nothing under `derived/` was read. The directory is the boundary between what a maker
    printed and what we divided. REMAINING.md's blocker list is built from the access note on each NOT_READ
    row's own source rather than written by hand.

Run them:

```
python3 scripts/validate.py
python3 scripts/test_validate.py
```

## On BYD and Blade, and what Germany is told

BYD's Blade Battery is lithium iron phosphate. BYD India does not say so about the traction
pack in any document read here. Its Blade Battery page describes `a conventional lithium iron
phosphate block battery` as a thing Blade is compared against, and its timeline legend defines
LFP and NCM without applying either to the 2020 Blade entry, which reads `Blade Cell / Super
Pack`. The one explicit `Lithium Iron Phosphate (LFP)` on bydautoindia.com is about the
Sealion 7's low voltage 12V battery, which is a different battery.

So the India rows record `BYD Blade Battery` as the maker's wording, leave the chemistry
uncoded, and explain why in `chemistry_note`.

BYD's German page opens by saying it. `Die Blade Battery ist eine
Lithium-Eisenphosphat-Batterie (LFP)`. It then runs a Blade LFP against conventional NCM
comparison table covering cycle life, thermal behaviour and ageing, and states a battery
warranty of `8 Jahre / 250.000 km mit SOH > 70 %` with `Garantierte Kapazität von mindestens
70%`.

BYD India's own warranty policy for the Atto 3 and the Seal says the opposite: `The normal
attenuation of battery capacity or battery damage caused by human or accidental collision,
water immersion, etc. is not included in the scope of this warranty`, over 8 years and 160,000
km.

Those pairs live in `data/cross-market.csv`. Read them with two caveats in front of you. The
German page is published by BYD Europe B.V. and the Indian documents by BYD India Pvt. Ltd.,
which are different legal entities under different law, and the German page is marketing
rather than the binding warranty conditions, which that site links separately. The comparison
is still worth having, because it is the same company and the same battery, and a buyer in
Pune can read both pages in a browser.

## Absence is a value

`NOT_PUBLISHED` means the document was read and does not carry the figure. `NOT_READ` means
the document could not be read. They are different results and the dataset keeps them apart.
BYD's ATTO 3 brochure on byd.com is 20 pages of images that yield one extractable character,
which is recorded as a source with `text_layer` set to no, because a maker document a machine
cannot read is a finding about that document.

## What this dataset does not do

It does not measure any battery. It reports what the maker wrote. Nothing here tells an owner
the health of their own pack.

## Corrections

Open an issue. A correction needs the document, the page and the wording as printed. Anything
in here that cannot be traced to a document should be removed rather than footnoted.

## Licence

CC BY 4.0. See LICENSE.
