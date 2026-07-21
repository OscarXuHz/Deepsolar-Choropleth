# Data sources

This project keeps the two small source datasets in `data/raw/` so that the maps can be rebuilt without relying on a live download during execution. The two large inputs are not in the repo: the block-group file is downloaded and cached on first run, and the ACS estimates come from the Census API.

## DeepSolar-3M county aggregates

- File: `raw/deepsolar/county_level_data.csv`
- Source: [Rajanie Prabha et al., DeepSolar-3M](https://github.com/rajanieprabha/DeepSolar-3M)
- Original path: [`dataset/county_level_data.csv`](https://github.com/rajanieprabha/DeepSolar-3M/blob/main/dataset/county_level_data.csv)
- Join key: `county_FIPS`, read as a five-character string
- License: [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/)

The CSV is used without changing its source values. The map joins those values to county polygons and classifies the raw counts into log-spaced display bins.

## 2021 U.S. county cartographic boundaries

- Directory: `raw/census/cb_2021_us_county_5m/`
- Source: [U.S. Census Bureau, 2021 Cartographic Boundary Files](https://www.census.gov/geographies/mapping-files/2021/geo/carto-boundary-file.html)
- Original archive: [`cb_2021_us_county_5m.zip`](https://www2.census.gov/geo/tiger/GENZ2021/shp/cb_2021_us_county_5m.zip)
- Resolution: 1:5,000,000, intended for small-scale thematic maps
- Source CRS: NAD83 (`EPSG:4269`)
- Join key: `GEOID`, stored as a five-character string

The 2021 vintage was selected after checking the join keys in both directions. It contains every county FIPS present in the DeepSolar county aggregate. Newer county files include Connecticut planning-region changes that are not compatible with DeepSolar's older county identifiers.

The Census-only polygons are retained by the left join and shown as missing data, not as zero PV systems.

## DeepSolar-3M block-group historical data

- File: `raw/deepsolar/blockgroup_level_historical_data.csv` (about 45 MB, gitignored)
- Source: [`dataset/blockgroup_level_historical_data.csv`](https://github.com/rajanieprabha/DeepSolar-3M/blob/main/dataset/blockgroup_level_historical_data.csv)
- Downloaded and cached by `src/module3_socioeconomic.py` on first run
- Columns used: `Blkgrp_FIPS_code`, `cumulative num of residential PVs by 2022`, `num of owner-occupied housing units`, `num of renter-occupied housing units`
- Join key: none — this file is used tabularly, not mapped

`Blkgrp_FIPS_code` is stored as an integer, so block groups in states 01–09 arrive with the leading zero missing (11 digits instead of 12). It is zero-padded to 12 characters before use.

This file is only used for the block-group vs county correlation comparison in module 3. It carries both tenure counts and a PV count, which is what makes the two scales comparable.

## ACS 2021 5-year estimates

- Retrieved live from the [Census Data API](https://www.census.gov/data/developers/data-sets/acs-5year.html), not stored in the repo
- Requires a free API key in `.env` (see `.env.example`); the API stopped answering keyless requests
- Tables: **B25001** total housing units, **B19013** median household income, **B25003** tenure
- Join key: `state` + `county` concatenated into a five-character FIPS

The 2021 vintage is required, not preferred. ACS 2022 replaced Connecticut's eight counties with nine planning regions, and DeepSolar's FIPS are the older ones, so a 2022 join drops all of Connecticut. `shared.ACS_YEAR` pins it and module 2 asserts that exactly eight Connecticut counties come back.

Median income uses a jam value (`-666666666`) where a median cannot be computed. One county is affected; it is converted to `NaN` on load rather than treated as an income.
