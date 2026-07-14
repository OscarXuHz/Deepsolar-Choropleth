# Data sources

This project keeps the two small source datasets in `data/raw/` so that the map can be rebuilt without relying on a live download during execution.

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
