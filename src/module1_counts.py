"""Module 1 - raw PV counts per county.

The first map I made. It shows the number of PV systems DeepSolar-3M detected
in each county, joined onto 2021 Census county polygons.

The caveat is the whole reason module 2 exists: a raw-count choropleth is
mostly a map of where the housing is. Los Angeles is dark because it has four
million roofs, not because Angelenos are especially keen on solar.

    python3 src/module1_counts.py   ->  docs/map_counts.html
"""

import folium

import shared


# Counts run 0 -> ~200k and are very skewed, so equal-width bins would give a
# map with two colours in it. Log-spaced bins instead, but the tooltip still
# shows the raw number so nobody has to read the legend backwards.
PV_BINS = [0, 1, 10, 100, 1_000, 10_000, 100_000, 200_000]


def build_counts_table():
    """Left-join PV counts onto the polygons. Module 2 imports this."""
    solar = shared.load_deepsolar()
    counties = shared.load_counties()

    # Check before merging, not after. If DeepSolar has a county the 2021
    # boundary file doesn't, the join would drop it and I'd never notice.
    solar_only = set(solar["fips"]) - set(counties["fips"])
    if solar_only:
        raise ValueError(f"DeepSolar counties missing from cb_2021: {sorted(solar_only)}")

    joined = counties.merge(
        solar[["fips", shared.PV_COLUMN]],
        how="left",              # polygons are the spine: a left join can only
        on="fips",               # keep the count fixed, never fan it out
        validate="one_to_one",
    )
    assert len(joined) == len(counties), "the left join changed the polygon count"

    n_missing = joined[shared.PV_COLUMN].isna().sum()
    print(f"census polygons        : {len(joined):,}")
    print(f"deepsolar county rows  : {len(solar):,}")
    print(f"polygons with no PV row: {n_missing:,}")
    # Those stay NaN and draw grey. "No data" is not "zero systems" and the
    # map should not pretend otherwise.
    return joined


def make_map(joined):
    # Only the columns the map needs. Passing the whole frame works, but folium
    # embeds every column into the GeoJSON and the html doubles in size.
    small = joined[["fips", "NAME", "STATE_NAME", shared.PV_COLUMN, "geometry"]]

    map_object = folium.Map(location=[39, -98], zoom_start=4, tiles="CartoDB positron")
    choropleth = folium.Choropleth(
        geo_data=small,
        data=small,
        columns=["fips", shared.PV_COLUMN],
        key_on="feature.properties.fips",
        bins=PV_BINS,
        fill_color="YlOrRd",
        fill_opacity=0.75,
        line_opacity=0.35,
        line_weight=0.6,
        nan_fill_color="lightgray",
        nan_fill_opacity=0.65,
        legend_name="Detected PV systems (raw count, log-spaced bins)",
        name="DeepSolar-3M county PV count",
    )
    choropleth.add_to(map_object)

    folium.GeoJsonTooltip(
        fields=["NAME", "STATE_NAME", "fips", shared.PV_COLUMN],
        aliases=["County:", "State:", "FIPS:", "Detected PV systems:"],
        localize=True,
        sticky=False,
    ).add_to(choropleth.geojson)

    shared.save_map(map_object, "map_counts.html")


if __name__ == "__main__":
    make_map(build_counts_table())
