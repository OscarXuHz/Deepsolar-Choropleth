# DeepSolar-3M County Choropleth

[Open the interactive map](https://oscarxuhz.github.io/Deepsolar-Choropleth/)

An exploratory, interactive U.S. county map of detected solar photovoltaic systems using the public [DeepSolar-3M](https://github.com/rajanieprabha/DeepSolar-3M) county aggregate. I built this v1 to learn the full geospatial pipeline—from inspecting coordinate reference systems and protecting FIPS identifiers to validating a spatial-data join and publishing the result with Folium.

## What the map shows

Each county is colored by its **raw number of PV systems detected by DeepSolar-3M**. Hovering reveals the county, state, five-digit FIPS code, and detected count.

The count distribution is strongly right-skewed, so the map uses log-spaced class boundaries (`0, 1, 10, 100, ...`) while keeping the legend and tooltip in raw system counts. Gray means that DeepSolar has no county row for that Census polygon; it does **not** mean zero systems.

## Method

1. Read DeepSolar `county_FIPS` as text so leading zeros are preserved.
2. Load the Census county polygons and inspect their source CRS, NAD83 (`EPSG:4269`).
3. Explicitly transform the polygons to WGS84 (`EPSG:4326`) before the Folium handoff.
4. Validate both key sets, then left-join Census `GEOID` to DeepSolar `county_FIPS` with a one-to-one constraint.
5. Render the raw PV count with log-spaced bins and keep unmatched Census polygons as missing data.

The 2021 Census boundary vintage is intentional: all 3,040 DeepSolar county FIPS match it. A newer 2024 boundary file reflects Connecticut's planning-region geography and is not key-compatible with DeepSolar's older Connecticut county identifiers.

## Run locally

Python 3.9 or newer is recommended.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 inspect_data.py
python3 build_map.py
```

Then open `docs/index.html` in a browser. The generated file is also the GitHub Pages entry point.

## Scope and limitations

- This is a map of **detected absolute counts**, not PV adoption per capita, per household, or per unit area.
- Large or populous counties are not directly comparable to small counties without a denominator.
- The bins are nonlinear; color steps represent orders of magnitude rather than equal count intervals.
- DeepSolar observations and the 2021 display boundaries are not claimed to share an exact survey vintage. The boundary choice ensures key compatibility for this exploratory map.
- Missing DeepSolar rows remain missing rather than being silently converted to zero.

## Sources and attribution

- Rajanie Prabha et al., [DeepSolar-3M](https://github.com/rajanieprabha/DeepSolar-3M), county-level aggregate, licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- U.S. Census Bureau, [2021 county cartographic boundary file](https://www.census.gov/geographies/mapping-files/2021/geo/carto-boundary-file.html), 1:5,000,000.

See [data/README.md](data/README.md) and [NOTICE.md](NOTICE.md) for provenance details.
