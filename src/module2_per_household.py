"""Module 2 - normalise by housing stock.

Module 1 maps raw counts, which is really a map of where the roofs are. Divide
by the number of housing units and you get adoption *intensity*, which is the
metric the DeepSolar-3M paper uses in its Figure 3. The map changes completely:
the dark band moves off the big metros and onto the Mountain West, the
Southwest and the coasts.

    python3 src/module2_per_household.py   ->  docs/map_density.html

Two things I got wrong first and left notes about below: the ACS vintage
(Connecticut) and what B25001 actually counts.
"""

import folium
import numpy as np

import shared
import module1_counts as m1


# B25001_001E is "total housing units". I first labelled this "households" on
# the map, which is wrong - households are *occupied* units (B25003_001E, used
# in module 3). Housing units is the denominator I want here anyway: an empty
# house still has a roof you could put a panel on.
HOUSING_VAR = {"B25001_001E": "housing_units"}


def check_join(left, right, left_name, right_name):
    """Which keys are on one side only. Print it before trusting the merge."""
    only_left = sorted(set(left) - set(right))
    only_right = sorted(set(right) - set(left))
    print(f"[join] {left_name} ({len(left)}) x {right_name} ({len(right)})")
    print(f"       only in {left_name} : {len(only_left)} {only_left[:8]}")
    print(f"       only in {right_name}: {len(only_right)} {only_right[:8]}")
    return only_left, only_right


def build_density_table():
    """Module 1's table + ACS housing units + PV per 1,000 units."""
    joined = m1.build_counts_table()
    housing = shared.acs_counties(HOUSING_VAR)

    # ---- the Connecticut detour ------------------------------------------
    # First version of this script asked the API for 2022 and every Connecticut
    # county came back NaN. It isn't a bug in the merge: ACS 2022 dropped CT's
    # eight counties for nine planning regions, and DeepSolar's FIPS are the
    # old ones. Pinning ACS_YEAR = 2021 in shared.py lines the keys back up.
    # The check below is what I used to find it, so I left it in.
    ct_solar = joined["fips"].str.startswith("09").sum()
    ct_acs = housing["fips"].str.startswith("09").sum()
    print(f"CT counties in polygons: {ct_solar}, in ACS {shared.ACS_YEAR}: {ct_acs}")
    assert ct_acs == 8, f"expected CT's 8 old counties, got {ct_acs} - wrong ACS vintage?"

    check_join(joined["fips"], housing["fips"], "polygons", "ACS")
    # only-in-polygons is the 13 territories (Puerto Rico etc.) that this ACS
    # county query doesn't cover. Left join, so they stay and draw grey.

    merged = joined.merge(housing, how="left", on="fips", validate="one_to_one")
    assert len(merged) == len(joined), "merge changed the row count"

    # ---- the ratio --------------------------------------------------------
    pv = merged[shared.PV_COLUMN]
    units = merged["housing_units"]
    n_zero = int((units == 0).sum())
    print(f"counties with 0 housing units (would divide by zero): {n_zero}")
    # Divide only where the denominator is a positive number, so the column can
    # never contain inf. A single inf makes every quantile bin useless.
    ok = pv.notna() & units.notna() & (units > 0)
    merged["pv_per_1000_units"] = np.nan
    merged.loc[ok, "pv_per_1000_units"] = 1000 * pv[ok] / units[ok]
    assert np.isfinite(merged.loc[ok, "pv_per_1000_units"]).all()

    print(f"counties with a density value: {ok.sum():,} of {len(merged):,}")
    print(merged["pv_per_1000_units"].describe(percentiles=[0.5, 0.9, 0.99]).round(2))
    return merged


def make_map(merged):
    # Quantile breaks, not log bins. Density is skewed but not over six orders
    # of magnitude, and quantiles spread the counties evenly over the colours,
    # which is what makes the regional pattern show up.
    density = merged["pv_per_1000_units"].dropna()
    edges = np.unique(np.quantile(density, [0, 0.5, 0.75, 0.9, 0.99, 1.0])).tolist()
    print(f"quantile bin edges: {[round(e, 2) for e in edges]}")

    small = merged[["fips", "NAME", "STATE_NAME", shared.PV_COLUMN,
                    "housing_units", "pv_per_1000_units", "geometry"]]

    map_object = folium.Map(location=[39, -98], zoom_start=4, tiles="CartoDB positron")
    choropleth = folium.Choropleth(
        geo_data=small,
        data=small,
        columns=["fips", "pv_per_1000_units"],
        key_on="feature.properties.fips",
        bins=edges,
        fill_color="YlOrRd",
        fill_opacity=0.75,
        line_opacity=0.35,
        line_weight=0.6,
        nan_fill_color="lightgray",
        nan_fill_opacity=0.65,
        legend_name="PV systems per 1,000 housing units (quantile bins)",
        name="PV per 1,000 housing units",
    )
    choropleth.add_to(map_object)

    folium.GeoJsonTooltip(
        fields=["NAME", "STATE_NAME", "pv_per_1000_units", shared.PV_COLUMN,
                "housing_units", "fips"],
        aliases=["County:", "State:", "PV per 1,000 units:", "Detected PV systems:",
                 "Housing units:", "FIPS:"],
        localize=True,
        sticky=False,
    ).add_to(choropleth.geojson)

    shared.save_map(map_object, "map_density.html")


if __name__ == "__main__":
    table = build_density_table()
    print("\ntop 10 counties by density:")
    print(table.sort_values("pv_per_1000_units", ascending=False)
          [["NAME", "STATE_NAME", "pv_per_1000_units", shared.PV_COLUMN]]
          .head(10).to_string(index=False))
    make_map(table)
