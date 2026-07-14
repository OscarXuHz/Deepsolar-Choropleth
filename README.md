# DeepSolar-3M county map

[View the interactive map](https://oscarxuhz.github.io/Deepsolar-Choropleth/)

This is a small map I made while learning GeoPandas and Folium. It shows the number of PV systems detected in each county in the public [DeepSolar-3M](https://github.com/rajanieprabha/DeepSolar-3M) dataset.

## A few choices I made

- I loaded FIPS codes as strings so codes beginning with zero would not break the join.
- I used the 2021 Census county file because all 3,040 DeepSolar county FIPS match it. The 2024 file has newer Connecticut planning regions.
- I converted the boundaries from NAD83 (`EPSG:4269`) to WGS84 (`EPSG:4326`) before passing them to Folium.
- The counts are heavily skewed, so I used log-spaced bins (`0, 1, 10, 100, ...`) but kept the displayed values as raw counts.

Counties without a matching DeepSolar row are gray. I left them as missing rather than treating them as zero.

## Run it

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 inspect_data.py
python3 build_map.py
```

Open `docs/index.html` after the script finishes.

## Caveat

This map shows absolute detected counts, not adoption per person or per household. A darker county does not necessarily have a higher adoption rate.

## Data

- [DeepSolar-3M county data](https://github.com/rajanieprabha/DeepSolar-3M), CC BY 4.0
- [2021 U.S. Census county boundaries](https://www.census.gov/geographies/mapping-files/2021/geo/carto-boundary-file.html), 1:5,000,000

More detailed source notes are in [data/README.md](data/README.md).
