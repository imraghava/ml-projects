"""Builds JobPilot's training data from the O*NET 31.0 database (U.S. Department of Labor, CC BY 4.0).

Writes, into this folder:
    training.csv     Text, Family, Zone, Code, Kind   one row per job title, task statement or description
    occupations.csv  Code, Title, Family, Zone, Description   the ~1,000 O*NET occupations
    families.csv     Family, Name                      the 22 occupation families (SOC major groups)
    job_zones.csv    Zone, Name, Education, Experience  how much preparation each Job Zone means

Run once with `python data/prepare_data.py`; GitHub Actions runs it when training.csv is missing.
Only the Python standard library is needed.
"""

import csv
import io
import re
import sys
import urllib.request
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = "https://www.onetcenter.org/dl_files/database/db_31_0_csv/"

# SOC 2018 major groups. 55 (Military) is left out: O*NET has no civilian job postings for it.
FAMILIES = {
    "11": "Management", "13": "Business and Financial Operations", "15": "Computer and Mathematical",
    "17": "Architecture and Engineering", "19": "Life, Physical, and Social Science",
    "21": "Community and Social Service", "23": "Legal", "25": "Educational Instruction and Library",
    "27": "Arts, Design, Entertainment, Sports, and Media", "29": "Healthcare Practitioners and Technical",
    "31": "Healthcare Support", "33": "Protective Service", "35": "Food Preparation and Serving Related",
    "37": "Building and Grounds Cleaning and Maintenance", "39": "Personal Care and Service",
    "41": "Sales and Related", "43": "Office and Administrative Support", "45": "Farming, Fishing, and Forestry",
    "47": "Construction and Extraction", "49": "Installation, Maintenance, and Repair", "51": "Production",
    "53": "Transportation and Material Moving",
}


def fetch(name: str) -> list[dict]:
    url = BASE + name
    print(f"downloading {url}", file=sys.stderr)
    req = urllib.request.Request(url, headers={"User-Agent": "JobPilot data prep (github.com/imraghava/ml-projects)"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        text = resp.read().decode("utf-8-sig", errors="replace")
    rows = list(csv.DictReader(io.StringIO(text)))
    print(f"  {len(rows):,} rows, columns: {list(rows[0].keys()) if rows else []}", file=sys.stderr)
    return rows


def clean(text: str) -> str:
    text = (text or "").replace('"', "'")
    return re.sub(r"\s+", " ", text).strip()


def write(name: str, header: list[str], rows) -> None:
    with (HERE / name).open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, quoting=csv.QUOTE_ALL, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def main() -> None:
    code_col = "O*NET-SOC Code"
    occupations = fetch("occupation_data.csv")
    zones = {r[code_col]: r["Job Zone"] for r in fetch("job_zones.csv")}
    reference = fetch("job_zone_reference.csv")

    occ = {}
    for r in occupations:
        family = r[code_col][:2]
        if family in FAMILIES:
            occ[r[code_col]] = (clean(r["Title"]), family, zones.get(r[code_col], ""), clean(r["Description"]))

    rows, seen = [], set()

    def add(text, code, kind):
        text = clean(text)
        if code not in occ or len(text) < 2:
            return
        key = (text.lower(), code)
        if key in seen:
            return
        seen.add(key)
        _, family, zone, _ = occ[code]
        rows.append((text, family, zone, code, kind))

    for code, (title, _, _, description) in occ.items():
        add(title, code, "occupation")
        add(description, code, "description")
    for r in fetch("job_titles.csv"):
        add(r["Job Title"], r[code_col], "title")
        if r.get("Short Title"):
            add(r["Short Title"], r[code_col], "title")
    for r in fetch("sample_of_reported_titles.csv"):
        title_col = next(c for c in r if "Title" in c and c != "Title")
        add(r[title_col], r[code_col], "title")
    for r in fetch("task_statements.csv"):
        add(r["Task"], r[code_col], "task")

    # A lay title can belong to several occupations (e.g. "Supervisor"); the same text with two different
    # families is ambiguous for the family model, so those rows are flagged and left out of family training.
    family_of = {}
    for text, family, *_ in rows:
        family_of.setdefault(text.lower(), set()).add(family)
    write("training.csv", ["Text", "Family", "Zone", "Code", "Kind", "Ambiguous"],
          [(t, f, z, c, k, "1" if len(family_of[t.lower()]) > 1 else "0") for t, f, z, c, k in rows])
    write("occupations.csv", ["Code", "Title", "Family", "Zone", "Description"],
          [(c, t, f, z, d) for c, (t, f, z, d) in sorted(occ.items())])
    write("families.csv", ["Family", "Name"], sorted(FAMILIES.items()))
    write("job_zones.csv", ["Zone", "Name", "Education", "Experience"],
          [(r["Job Zone"], clean(r["Name"]), clean(r["Education"]), clean(r["Experience"])) for r in reference])

    print(f"wrote {len(rows):,} training rows for {len(occ):,} occupations; kinds {dict(Counter(r[4] for r in rows))}; "
          f"families {len(set(r[1] for r in rows))}; zones {dict(Counter(r[2] for r in rows))}", file=sys.stderr)


if __name__ == "__main__":
    main()
