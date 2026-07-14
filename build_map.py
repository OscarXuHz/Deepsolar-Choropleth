from pathlib import Path

import folium
import geopandas as gpd
import pandas as pd


ROOT = Path(__file__).resolve().parent
SOLAR_CSV = ROOT / "data/raw/deepsolar/county_level_data.csv"
COUNTY_SHP = ROOT / "data/raw/census/cb_2021_us_county_5m/cb_2021_us_county_5m.shp"
OUTPUT_HTML = ROOT / "docs/index.html"
PV_COLUMN = "Total PV system count"
PV_BINS = [0, 1, 10, 100, 1_000, 10_000, 100_000, 200_000]


solar = pd.read_csv(SOLAR_CSV, dtype={"county_FIPS": "string"})
counties = gpd.read_file(COUNTY_SHP)

if not solar["county_FIPS"].str.fullmatch(r"\d{5}").all():
    raise ValueError("Every DeepSolar county_FIPS must be a five-digit string.")
if not counties["GEOID"].str.fullmatch(r"\d{5}").all():
    raise ValueError("Every Census GEOID must be a five-digit string.")
if solar["county_FIPS"].duplicated().any() or counties["GEOID"].duplicated().any():
    raise ValueError("Join keys must be unique before the county merge.")

solar_only = set(solar["county_FIPS"]) - set(counties["GEOID"])
if solar_only:
    raise ValueError(f"DeepSolar contains unmatched county FIPS: {sorted(solar_only)}")

print(f"Boundary CRS before transformation: {counties.crs}")
counties_wgs84 = counties.to_crs("EPSG:4326")
print(f"Boundary CRS passed to Folium: {counties_wgs84.crs}")

county_solar = counties_wgs84.merge(
    solar,
    how="left",
    left_on="GEOID",
    right_on="county_FIPS",
    validate="one_to_one",
)
if len(county_solar) != len(counties_wgs84):
    raise RuntimeError("The left join changed the number of Census polygons.")

missing_count = county_solar[PV_COLUMN].isna().sum()
print(f"Census polygons: {len(county_solar):,}")
print(f"DeepSolar county rows: {len(solar):,}")
print(f"Polygons without DeepSolar data: {missing_count:,}")

map_object = folium.Map(
    location=[39, -98],
    zoom_start=4,
    tiles="CartoDB positron",
)
choropleth = folium.Choropleth(
    geo_data=county_solar,
    data=county_solar,
    columns=["GEOID", PV_COLUMN],
    key_on="feature.properties.GEOID",
    bins=PV_BINS,
    fill_color="YlOrRd",
    fill_opacity=0.75,
    line_opacity=0.35,
    line_weight=0.6,
    nan_fill_color="lightgray",
    nan_fill_opacity=0.65,
    legend_name="Detected PV systems (raw count; log-spaced bins)",
    name="DeepSolar-3M county PV count",
)
choropleth.add_to(map_object)

folium.GeoJsonTooltip(
    fields=["NAME", "STATE_NAME", "GEOID", PV_COLUMN],
    aliases=["County:", "State:", "FIPS:", "Detected PV systems:"],
    localize=True,
    sticky=False,
).add_to(choropleth.geojson)

OUTPUT_HTML.parent.mkdir(parents=True, exist_ok=True)
map_object.save(OUTPUT_HTML)
print(f"Saved interactive map to {OUTPUT_HTML.relative_to(ROOT)}")
