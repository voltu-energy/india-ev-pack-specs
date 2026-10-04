#!/usr/bin/env bash
# Fetch maker owner's manuals, warranty booklets and charger guides.
#
# WHY THIS EXISTS. Charging rules are not in the warranty booklet. They are in the owner's manual
# charging chapter, the charger guide and the home installation guide. Reading those over a
# summarising fetch tool is not good enough: on 4 October a fetch layer returned seven confident,
# well-formed bullets for a Mahindra fast-charging section that do not exist in the document. The
# only safe way to read a maker document is to hold the file and extract its own text layer.
#
# RUN THIS IN YOUR OWN TERMINAL, not through Claude. The sandboxed shells have an egress
# allowlist that rejects every maker host, so the download has to happen on your Mac directly.
#
#   bash scripts/fetch-manuals.sh            # fetch everything still missing
#   bash scripts/fetch-manuals.sh tata kia   # fetch only those makers
#
# Files land in source-documents/<maker>/ which is gitignored, so nothing large enters git.
# Every file is hashed into source-documents/manifest.csv, and that sha256 is what goes in the
# dataset's sources.csv. The hash is what lets someone else prove they hold the same document
# without us shipping 126 MB of maker PDFs.

set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
ROOT="source-documents"
MANIFEST="$ROOT/manifest.csv"
# shasum on macOS, sha256sum on Linux.
if command -v shasum >/dev/null 2>&1; then SHA() { shasum -a 256 "$1" | cut -d" " -f1; }
else SHA() { sha256sum "$1" | cut -d" " -f1; }; fi

UA='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0 Safari/537.36'

[ -f "$MANIFEST" ] || echo "maker,filename,http_status,bytes,sha256,url,fetched_at" > "$MANIFEST"

ok=0; skip=0; fail=0; FAILED=()

get() {   # get <maker> <filename> <url>
  local maker="$1" name="$2" url="$3" dir="$ROOT/$1" out
  [ $# -lt 3 ] && return
  if [ -n "${ONLY:-}" ] && [[ " $ONLY " != *" $maker "* ]]; then return; fi
  mkdir -p "$dir"; out="$dir/$name"
  if [ -s "$out" ]; then printf '  skip  %-10s %s\n' "$maker" "$name"; skip=$((skip+1)); return; fi
  local code
  code=$(curl -sS -L --compressed --max-time 180 -A "$UA" -w '%{http_code}' -o "$out" "$url" 2>/dev/null) || code="000"
  local bytes; bytes=$(wc -c < "$out" 2>/dev/null | tr -d ' ')
  # An HTML error page saved under a .pdf name is the most common silent failure here.
  if [ "$code" != "200" ] || [ "${bytes:-0}" -lt 20000 ] || { [[ "$name" == *.pdf ]] && ! head -c 5 "$out" | grep -q '%PDF'; }; then
    printf '  FAIL  %-10s %-44s http=%s bytes=%s\n' "$maker" "$name" "$code" "${bytes:-0}"
    mv "$out" "$out.failed" 2>/dev/null
    FAILED+=("$maker/$name  http=$code  $url"); fail=$((fail+1)); return
  fi
  local hash; hash=$(SHA "$out")
  printf '  ok    %-10s %-44s %8s KB\n' "$maker" "$name" "$((bytes/1024))"
  printf '%s,%s,%s,%s,%s,%s,%s\n' "$maker" "$name" "$code" "$bytes" "$hash" "$url" "$(date -u +%Y-%m-%d)" >> "$MANIFEST"
  ok=$((ok+1))
}

ONLY="${*:-}"
echo "Fetching maker documents into $ROOT/"
echo

# ---------------------------------------------------------------- Tata
# Confirmed: these eight are already cited in the warranty dataset's sources.csv. They are
# disallowed to automated retrieval by robots.txt, which is why they have never been held locally.
T=https://ev.tata.cars/content/dam/tml/ev/pdf/owners-manual
get tata nexon-ev-om.pdf      "$T/nexon-ev/nexon-ev-new-owners-manual.pdf"
get tata harrier-ev-om.pdf    "$T/harrier-ev-onwers-manual.pdf"
get tata curvv-ev-om.pdf      "$T/curvv-ev/curvv-ev-owners-manual.pdf"
get tata curvv-ev-suppl.pdf   "$T/curvv-ev/supplement-of-curvv-ev-manual.pdf"
get tata punch-ev-om.pdf      "$T/punch-ev/april/punch-ev-mce-rev00-07-04-26.pdf"
get tata tiago-ev-om.pdf      "$T/tiago-ev/tiago-ev-mce-2.pdf"
get tata tigor-ev-om.pdf      "$T/tigor-ev/tigor-owners-manual.pdf"
get tata sierra-ev-om.pdf     "$T/sierra-ev/sierra-ev.pdf"
get tata xprest-om.pdf        "https://xprest.tatamotors.com/electric/assets/images/downloads/content/brochures/TATA%20XPRES-T-EV-Owner-Manual.pdf"

# ---------------------------------------------------------------- Mahindra
# PRIORITY. Reported to carry an AC-to-100-percent-every-4-DC-cycles rule on page 23, the same
# number Tata uses, plus a warranty-voiding 24 hour plug-in deadline after an over-discharge stop.
# Neither is in the dataset and neither has been read at source.
M=https://www.mahindraelectricsuv.com/on/demandware.static/-/Library-Sites-eSUVSharedLibrary/default
get mahindra be6-wsig.pdf     "$M/dw2696a5b4/ImportantDocs/BE6_WSIG.pdf"
get mahindra xev9e-wsig.pdf   "$M/dw78109ccd/ImportantDocs/XEV9e_WSIG.pdf"
get mahindra xev9s-wsig.pdf   "$M/dw52810946/ImportantDocs/XEV9S_WSIG.pdf"
# The owner's manuals are single ~757-page HTML files. Save them as .html and grep them locally.
# Section 13 holds "Points to remember during Fast Charging", which has never been read.
B=https://booking.mahindra.com/on/demandware.static/-/Library-Sites-eSUVSharedLibrary/default
get mahindra xev9e-om.html    "$B/dw5ad7dd6c/OwnerManual/XEV_9e_HTML/XEV9e-OM.html"
get mahindra be6-om.html      "$B/dwa7118d5c/OwnerManual/BE_6_HTML/BE6_OM.html"

# ---------------------------------------------------------------- Hyundai
H=https://www.hyundai.com/content/dam/hyundai/in/en/data/connect-to-service/owners-manual
get hyundai ioniq5-om-2022.pdf "$H/2025/ioniq5Oct2022-present.pdf"
get hyundai ioniq5-om-2026.pdf "$H/2026/ioniqmay2026-present.pdf"
get hyundai kona-om.pdf        "$H/2025/konaevJun2022-present.pdf"
# Creta Electric uses a subsetted font where digits render as private-use glyphs. Two percentage
# figures must be read by eye from the rendered page, never from extracted text.
get hyundai creta-ev-om.pdf    "$H/pc/cretaev.pdf"

# ---------------------------------------------------------------- Kia
# PRIORITY. Clavis EV and EV9 are reported to carry an explicit 80 percent daily charge
# recommendation. That would be the first numeric daily cap from a mass-market maker in India.
K=https://www.kia.com/content/dam/kia2/in/en
get kia clavis-ev-om.pdf      "$K/images/service/service-and-maintenance/owners-manual/clavis-EV.pdf"
get kia ev9-om.pdf            "$K/service/owners-manual/EV9-Owners-Manual.pdf"
get kia ev6-om.pdf            "$K/images/service/service-and-maintenance/owners-manual/New_EV6_Owners_manual.pdf"
get kia k-charge-manual.pdf   "$K/data/K-Charge_Manual_2026.pdf"

# ---------------------------------------------------------------- TVS
# The iQube 9 revision is reported to have added charging exclusions the 2023 revision does not
# carry. Both revisions are fetched so the tightening can be dated from the documents themselves.
get tvs iqube-9-om.pdf        "https://www.tvsmotor.com/-/media/Feature/Owners/05-06-24/TVS-iQUBE-Electric-9.pdf"
get tvs iqube-rev4-om.pdf     "https://www.tvsmotor.com/-/media/Feature/Owners/17-11-23/TVS-iQube.pdf"
get tvs orbiter-om.pdf        "https://www.tvsmotor.com/-/media/Feature/Owners/UserManual2026/03-04-26/TVS-Orbiter.pdf"

# ---------------------------------------------------------------- Ultraviolette
get ultraviolette f77-om.pdf  "https://s3.ap-south-1.amazonaws.com/www.ultraviolette.com/app/manual.pdf"

# ---------------------------------------------------------------- Altigreen
# PRIORITY. Reported to specify phase-to-neutral 230V +/- 15V, neutral-to-earth about 2V, 2.5 sq mm
# wire, MCB and RCCB. The best grid-quality evidence found anywhere, and it sits in a charger guide
# that no warranty-page sweep would ever reach.
get altigreen charger-guide.pdf "https://cdn.prod.website-files.com/632d46bde68d3aeb4736aafb/636f79f74679d8122333f527_how%20to%20use%20a%20charger_pdf.pdf"

# ---------------------------------------------------------------- MG
# The vehicle e-manuals are behind a lead-capture form. This installation guide is not.
get mg charger-install-guide.pdf "https://s7ap1.scene7.com/is/content/mgmotor/mgmotor/documents/EV%20Charger%20Installation%20Guide.pdf"

# ---------------------------------------------------------------- Mercedes-Benz
get mercedes wallbox-om.pdf   "https://www.mercedes-benz.co.in/content/dam/hq/passengercars/technology-innovation/Mercedes-Benz-Wallbox-Owners-Manual-DE-GB-FR-IT-E.pdf"

# ---------------------------------------------------------------- Citroen
# Aug 2025 edition, newer than the booklet in the dataset and explicitly covering eC3.
get citroen c3x-maintenance-warranty.pdf "https://ds-prod.citroen.in/static-assets/ds-static/s3fs-public/2025-08/C3X_Maintenance_Warranty.pdf"

# ---------------------------------------------------------------- Piaggio
get piaggio ape-e-city-brochure.pdf "https://piaggio-cv.co.in/apeelectrik/wp-content/uploads/2021/07/Ape-E-City_English.pdf"

echo
echo "ok $ok   already had $skip   failed $fail"
if [ ${#FAILED[@]} -gt 0 ]; then
  echo
  echo "Failed, needs a look in the browser:"
  printf '  %s\n' "${FAILED[@]}"
  echo
  echo "A 403 usually means the host wants a referer or a real session. Open the URL in Chrome,"
  echo "save the file into source-documents/<maker>/ by hand, then re-run to hash it."
fi
echo
echo "Manifest: $MANIFEST"
