"""Build Mil Wizard's conus_mie block from a GSA per diem rates workbook.

usage: python3 -I conus_rates.py <xlsx> <fy label, e.g. FY2028> <as_of YYYY-MM-DD> <out.json>

Columns are found by header name, so the FY2026 layout (with an ID column) and the FY2027 one
(without) both parse. One row per non-standard area, [destination, county, M&IE]; seasons repeat
an area's lodging but never its M&IE, and the script refuses a workbook where they would differ.
Checked by rebuilding the published FY2026 block from GSA's FY2026 master file: identical, 296
areas in 48 states. Write the output into packs[].conus_mie in latest.json (see README)."""
import sys, json, re, openpyxl
xlsx, fy, as_of, out = sys.argv[1:5]
ws = openpyxl.load_workbook(xlsx, read_only=True, data_only=True).worksheets[0]
rows = list(ws.iter_rows(values_only=True))
hdr_i = next(i for i, r in enumerate(rows) if r and any(isinstance(c, str) and c.strip().upper() == "STATE" for c in r))
hdr = [str(c).strip().upper() if c is not None else "" for c in rows[hdr_i]]
col = lambda pred: next(i for i, h in enumerate(hdr) if pred(h))
cS, cD, cC = col(lambda h: h == "STATE"), col(lambda h: h == "DESTINATION"), col(lambda h: h.startswith("COUNTY"))
cL, cM = col(lambda h: "LODGING" in h), col(lambda h: "M&IE" in h)
std_row = rows[hdr_i + 1]
std_lodging, std_mie = int(std_row[cL]), int(std_row[cM])
assert "Standard CONUS rate" in str(std_row[cD]), std_row
clean = lambda s: re.sub(r"\s+", " ", str(s or "")).strip()
states, seen, mie_of = {}, set(), {}
for r in rows[hdr_i + 2:]:
    if not r or not r[cS]: continue
    st, dest, cnty, mie = clean(r[cS]), clean(r[cD]), clean(r[cC]), r[cM]
    if not re.fullmatch(r"[A-Z]{2}", st) or mie is None: continue
    mie = int(mie); key = (st, dest, cnty)
    if key in seen:
        assert mie_of[key] == mie, ("M&IE varies by season", key)   # M&IE is set per area, not per season
        continue
    seen.add(key); mie_of[key] = mie
    states.setdefault(st, []).append([dest, cnty, mie])
block = {"as_of": as_of, "fy": fy, "std": std_mie, "std_lodging": std_lodging,
         "source": "GSA %s CONUS per diem rates file (gsa.gov), eff. %s" % (fy, as_of), "states": states}
json.dump(block, open(out, "w"), indent=1, ensure_ascii=True)
print(fy, "std lodging", std_lodging, "std M&IE", std_mie, "states", len(states), "areas", sum(len(v) for v in states.values()))
