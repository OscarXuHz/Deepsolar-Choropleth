# DeepSolar-3M county maps

[View the three interactive maps](https://oscarxuhz.github.io/Deepsolar-Choropleth/)

Maps I made while learning GeoPandas and Folium, on the public
[DeepSolar-3M](https://github.com/rajanieprabha/DeepSolar-3M) county aggregates.
It started as one choropleth of raw PV counts and turned into three modules,
because each map made the next question obvious.

| | Question | Script |
|---|---|---|
| 1 | Where are the detected PV systems? | [`src/module1_counts.py`](src/module1_counts.py) |
| 2 | Adoption per 1,000 housing units, not per county | [`src/module2_per_household.py`](src/module2_per_household.py) |
| 3 | Which affluent, roof-rich counties still don't adopt — and can a county map answer that at all? | [`src/module3_socioeconomic.py`](src/module3_socioeconomic.py) |

Short notes on each are in [`notes/`](notes/). The answer to the last half of
question 3 is no, and [`notes/module3.md`](notes/module3.md) is the one worth
reading: the renter/adoption correlation is **−0.19 within block groups** and
**+0.10 across counties**. Same relationship, opposite sign, only the areal unit
changed.

## A few choices I made

- FIPS codes are loaded as strings everywhere, so codes beginning with zero don't
  break the join. `shared.check_fips` asserts it instead of me hoping.
- The 2021 Census county file, because all 3,040 DeepSolar county FIPS match it.
  Newer files use Connecticut's planning regions.
- **ACS 2021, not 2022**, for the same reason — I used 2022 first and lost all of
  Connecticut. See [`notes/module2.md`](notes/module2.md).
- Boundaries converted from NAD83 (`EPSG:4269`) to WGS84 (`EPSG:4326`) before
  Folium sees them.
- Log-spaced bins for raw counts (they span six orders of magnitude), quantile
  bins for density.
- Counties with no matching DeepSolar row stay grey. Missing is not zero.

## Run it

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt

cp .env.example .env     # then paste in a Census API key
                         # https://api.census.gov/data/key_signup.html

python3 src/inspect_data.py           # what I ran before writing any of it
python3 src/module1_counts.py         # -> docs/map_counts.html
python3 src/module2_per_household.py  # -> docs/map_density.html
python3 src/module3_socioeconomic.py  # -> docs/map_flagged.html
```

Module 3 downloads DeepSolar's block-group file (45 MB) on first run and caches
it in `data/raw/`. Everything else is already in the repo.

Then open `docs/index.html`.

## Caveat

Map 1 shows absolute counts, so a dark county is not necessarily a
high-adoption county — that's what map 2 is for. And none of the three can tell
you *why* a county adopts, for the reason in `notes/module3.md`.

## Data

- [DeepSolar-3M](https://github.com/rajanieprabha/DeepSolar-3M) county and
  block-group data, CC BY 4.0
- [2021 U.S. Census county boundaries](https://www.census.gov/geographies/mapping-files/2021/geo/carto-boundary-file.html), 1:5,000,000
- ACS 2021 5-year estimates: B25001 (housing units), B19013 (median household
  income), B25003 (tenure)

More detailed source notes are in [data/README.md](data/README.md).
