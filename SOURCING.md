# Documents the script cannot fetch

Companion to `scripts/fetch-manuals.sh`. That script fetches everything with a direct URL into
`source-documents/<maker>/`, which is gitignored. This file is tracked, so the list of what is
still missing survives even though the documents themselves never enter git.

`scripts/fetch-manuals.sh` covers everything with a direct URL. These need a browser, a form, or
a device. Ordered by what the dataset gains.

## Gated behind a form

**MG vehicle e-manuals, ZS EV and Comet EV.** `mgmotor.co.in/emanual-download` wants name, email
and mobile. Windsor EV is the only one reachable without the form, served as an interactive site
at `windsor-ev.netlify.app`, linked from MG's own e-manual page. That site is MG's content on a
third-party host, so if we cite it the dataset must say so. Windsor is reported to tell owners to
charge to 100 percent before dropping below 30, which is the exact opposite of Kia's 80 percent.
Two makers, same market, incompatible instructions. Worth having properly.

## Behind JavaScript

**BYD India, all models.** `byd.com/in/service/owners-manual` is India-market but serves the PDF
links through an unpopulated template, so the URLs are not in the markup. Needs Chrome: open the
page, pick a model from the dropdown, copy the resulting PDF link. Highest-value gap of the lot.
BYD is LFP, and LFP guidance normally runs the opposite way to Kia's 80 percent, so BYD is the
one maker most likely to break the pattern.

**Mercedes-Benz EQ vehicle manuals.** `mercedes-benz.co.in/passengercars/services/manuals.html`
lists 62 models but each opens a viewer that wants a model, year and sometimes a VIN. We hold the
14-day zero-charge clause already, which suggests there is more in the vehicle manual.

**Kia EV6 HTML manual.** Clean, India-market, no PDF. Chapters follow
`kia.com/content/dam/kia2/in/en/content/ev6-manual/topics/chapter1_N.html` for N = 1 to 15.
Save chapters 1_1, 1_9 and 1_11. Easy win, just tedious.

**River Indie manual.** `rideriver.com/care/usermanuals` renders its links behind a JS version
selector. A newer revision exists, River-20250924-Indie-UserManual-V3.

## Published nowhere

**VinFast India.** No owner's manual, no warranty booklet, no charging guide. The nearest thing
is a blog post giving warranty periods with no conditions. Checked across the whole site. The
absence is the finding and deserves its own row.

**Maruti e VITARA.** Not on marutisuzuki.com at all. Comes from the Maruti Suzuki app with a
registered mobile number. We hold it only because Abhi downloaded it. Already recorded as
NOT_PUBLISHED_ONLINE with a sha256.

**Mahindra Last Mile Mobility, Treo and Zor.** No manual, no charger guide, brochures only. The
Treo Zor page tells owners to phone 1800-120-150-150. mahindraelectric.com no longer resolves.

**Mahindra home charger install guide.** Does not exist publicly, yet the warranty excludes
"failure to follow Mahindra's instructions / guidelines with respect to proper charging and
charger installation". An exclusion pointing at instructions the maker does not publish. That is
a finding in itself and should be stated as one.

**Greaves three-wheelers.** A 1 year battery warranty figure is advertised with no published
terms of any kind. The only manuals on the Greaves download page are two-wheeler scooters.

**Hero Electric.** Nothing anywhere. The company has largely ceased operations and its web
presence went with it. A web sweep will not close this. Needs a physical manual to scan.

**Audi India.** No owner's manual and no charging page. Service booking and warranty plans only.

**Maruti e VITARA wallbox accessory page.** 404 and delisted, still in search indexes. If it
reappears it is the likeliest home for a Maruti installation requirement.

## Blocked, not absent

**Strom Motors.** strommotors.com could not be reached from any sandboxed shell. Do not record
Strom as an absence until someone loads it in a normal browser.

## Scope corrections to confirm while reading

- The two Ampere exclusions in the dataset come from a policy whose own scope line says electric
  two wheelers. Check they are not being applied to Greaves three-wheelers.
- Toyota's India BEV is the Urban Cruiser Ebella, not the bZ4X. The warranty-terms row still says
  "BEV range".
- Exponent publishes e-pump terms that bind the owner to nothing about charging. Worth recording
  as a documented negative rather than silence.

## The rule that produced this list

One agent's fetch tool returned seven confident, well-formed bullets for a Mahindra section
headed "Points to remember during Fast Charging", including a 45 degree limit and a no-fast-
charging-above-80-percent rule. Literal-string checks against the same document found none of
them. The only "45" in the document is a frunk load limit. The section is real, it is in the
manual index, and its content has still not been read.

No clause enters the dataset until it has been read in the maker's own file.
