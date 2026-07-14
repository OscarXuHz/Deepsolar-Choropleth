from pathlib import Path

import geopandas as gpd
import pandas as pd


ROOT = Path(__file__).resolve().parent
solar = pd.read_csv(
    ROOT / "data/raw/deepsolar/county_level_data.csv",
    dtype={"county_FIPS": "string"},
)
counties = gpd.read_file(
    ROOT / "data/raw/census/cb_2021_us_county_5m/cb_2021_us_county_5m.shp"
)

print("DeepSolar columns:")
print(solar.columns.tolist())
print("\nDeepSolar dtypes:")
print(solar.dtypes)
print("\nCounty boundary columns:")
print(counties.columns.tolist())
print(f"\nBoundary CRS: {counties.crs}")

print("\nJoin-key checks:")
print("DeepSolar FIPS lengths:", solar["county_FIPS"].str.len().value_counts().to_dict())
print("Census GEOID lengths:", counties["GEOID"].str.len().value_counts().to_dict())
print("Duplicate DeepSolar FIPS:", solar["county_FIPS"].duplicated().sum())
print("Duplicate Census GEOID:", counties["GEOID"].duplicated().sum())

solar_only = sorted(set(solar["county_FIPS"]) - set(counties["GEOID"]))
census_only = counties.loc[
    ~counties["GEOID"].isin(solar["county_FIPS"]),
    ["GEOID", "NAME", "STATE_NAME"],
].sort_values("GEOID")
print(f"DeepSolar-only keys: {len(solar_only)}")
print(f"Census-only keys: {len(census_only)}")
print(census_only.head(10).to_string(index=False))

print("\nPV count distribution:")
print(solar["Total PV system count"].describe(percentiles=[0.75, 0.90, 0.99]))
