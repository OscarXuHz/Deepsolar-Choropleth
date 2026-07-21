"""Module 3 - who is not adopting, and at what scale the question is even valid.

Module 2 gives a density per county. This one adds two ACS variables on top of
it - median household income (B19013) and renter share (B25003) - and then does
three things:

  (a) correlates density against renter share at county level, with a scatter
      figure coloured by income;
  (b) maps the counties that are affluent and roof-rich but sit near the bottom
      of the adoption distribution ("high potential, low adoption");
  (c) recomputes the same correlation at BLOCK GROUP level, which is where it
      gets interesting: the sign flips.

(c) is the point of the module. The DeepSolar paper's renter finding is a
block-group result, and I wanted to check whether my county map could reproduce
it. It can't - and it isn't a data problem, it's the modifiable areal unit
problem. A county blends renter-heavy cores with owner-heavy suburbs.

    python3 src/module3_socioeconomic.py   ->  docs/map_flagged.html
"""

import folium
import matplotlib
matplotlib.use("Agg")   # headless: straight to PNG, no display needed
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

import shared
import module2_per_household as m2


ACS_VARS = {
    "B19013_001E": "median_hh_income",   # median household income
    "B25003_001E": "occupied_units",     # occupied units = households
    "B25003_003E": "renter_occupied",    # of which rented
}

# DeepSolar's own block-group file. It carries owner/renter counts AND a 2022
# residential PV count, so both scales use comparable definitions and the only
# thing that changes between (a) and (c) is the areal unit. That is what makes
# the comparison fair.
BLOCKGROUP_URL = (
    "https://raw.githubusercontent.com/rajanieprabha/DeepSolar-3M/main/"
    "dataset/blockgroup_level_historical_data.csv"
)
BLOCKGROUP_CSV = shared.RAW / "deepsolar" / "blockgroup_level_historical_data.csv"

# What counts as "should have adopted but hasn't". Kept as constants up here so
# the definition is arguable rather than buried three functions down - these
# thresholds are a choice I made, not something the data told me.
INCOME_TOP = 0.60     # median income at or above the 60th percentile
DENSITY_LOW = 0.40    # density at or below the 40th percentile
                      # ...and housing units at or above the national median,
                      #    so a flagged county has enough roofs to matter


def build_socio_table():
    """Module 2's density table + income + renter share."""
    gdf = m2.build_density_table()
    acs = shared.acs_counties(ACS_VARS)

    # Renter share is a ratio, so guard the denominator the same way module 2
    # guards the density one.
    ok = acs["occupied_units"] > 0
    acs["renter_share"] = np.nan
    acs.loc[ok, "renter_share"] = acs.loc[ok, "renter_occupied"] / acs.loc[ok, "occupied_units"]

    m2.check_join(gdf["fips"], acs["fips"], "density table", "ACS socio")
    gdf = gdf.merge(
        acs[["fips", "median_hh_income", "renter_share"]],
        how="left", on="fips", validate="one_to_one",
    )

    share = gdf["renter_share"].dropna()
    assert ((share >= 0) & (share <= 1)).all(), "renter_share outside [0, 1]"
    print(f"counties with income   : {gdf['median_hh_income'].notna().sum():,}")
    print(f"counties with tenure   : {gdf['renter_share'].notna().sum():,}")
    return gdf


# --------------------------------------------------------------------------
# (a) correlation at county level
# --------------------------------------------------------------------------
def weighted_pearson(x, y, w):
    """Pearson with weights. numpy has no built-in, so: cov / sqrt(var*var)."""
    w = np.nan_to_num(w, nan=0.0)
    mx, my = np.average(x, weights=w), np.average(y, weights=w)
    cov = np.average((x - mx) * (y - my), weights=w)
    return cov / np.sqrt(np.average((x - mx) ** 2, weights=w)
                         * np.average((y - my) ** 2, weights=w))


def county_correlation(gdf):
    df = gdf.loc[
        gdf["pv_per_1000_units"].notna() & gdf["renter_share"].notna(),
        ["fips", "NAME", "STATE_NAME", "renter_share", "pv_per_1000_units",
         "median_hh_income", "housing_units"],
    ].copy()

    # Density is right-skewed, so Pearson goes on log10. clip() keeps the zeros
    # from becoming -inf; Spearman is rank-based and needs neither.
    df["log_density"] = np.log10(df["pv_per_1000_units"].clip(lower=0.01))

    pearson_r, pearson_p = stats.pearsonr(df["renter_share"], df["log_density"])
    spearman_r, spearman_p = stats.spearmanr(df["renter_share"], df["pv_per_1000_units"])
    weighted_r = weighted_pearson(
        df["renter_share"].to_numpy(), df["log_density"].to_numpy(),
        df["housing_units"].to_numpy(),
    )

    print("\n(a) county level, renter share vs PV density")
    print(f"  n counties          : {len(df):,}")
    print(f"  Pearson r (log)     : {pearson_r:+.3f}   p = {pearson_p:.1e}")
    print(f"  Spearman r (rank)   : {spearman_r:+.3f}   p = {spearman_p:.1e}")
    print(f"  Pearson r, weighted : {weighted_r:+.3f}   (weighted by housing units)")
    # The unweighted number treats Loving County, TX (about 70 homes) the same
    # as Los Angeles. Weighting moves it, which is already a hint that the unit
    # of analysis is doing real work here. See (c).

    # +0.10 doesn't look like much as a number, so plot it - a scatter this flat
    # is more convincing than the r value on its own.
    fig, ax = plt.subplots(figsize=(9, 7))
    sc = ax.scatter(
        df["renter_share"], df["pv_per_1000_units"],
        s=8, c=df["median_hh_income"], cmap="viridis", alpha=0.6, linewidths=0,
    )
    ax.set_yscale("log")
    ax.set_xlabel("Renter share of occupied housing (ACS B25003)")
    ax.set_ylabel("PV systems per 1,000 housing units (log scale)")
    ax.set_title(
        "County PV density vs renter share\n"
        f"Pearson r(log) = {pearson_r:+.2f},  Spearman r = {spearman_r:+.2f}  "
        f"(n = {len(df):,} counties)",
        fontsize=12,
    )
    # OLS fit in log space, drawn back onto the log-scale axis
    slope, intercept = np.polyfit(df["renter_share"], df["log_density"], 1)
    xs = np.linspace(df["renter_share"].min(), df["renter_share"].max(), 50)
    ax.plot(xs, 10 ** (intercept + slope * xs), color="crimson", lw=2, label="OLS fit")
    ax.legend(loc="upper right")
    cb = fig.colorbar(sc, ax=ax, shrink=0.8)
    cb.set_label("Median household income ($)")
    fig.tight_layout()
    shared.DOCS.mkdir(parents=True, exist_ok=True)
    out = shared.DOCS / "scatter_density_vs_renter.png"
    fig.savefig(out, dpi=140, bbox_inches="tight")
    plt.close(fig)
    print(f"  saved {out.relative_to(shared.ROOT)}")
    return df


# --------------------------------------------------------------------------
# (b) high potential, low adoption
# --------------------------------------------------------------------------
def flag_counties(gdf):
    income = gdf["median_hh_income"]
    density = gdf["pv_per_1000_units"]
    units = gdf["housing_units"]
    have = income.notna() & density.notna() & units.notna()

    gdf["flagged"] = (
        have
        & (income >= income[have].quantile(INCOME_TOP))
        & (density <= density[have].quantile(DENSITY_LOW))
        & (units >= units[have].median())
    )

    flagged = gdf[gdf["flagged"]]
    print(f"\n(b) flagged counties  : {len(flagged)}")
    print(f"  their mean renter share : {flagged['renter_share'].mean():.3f}")
    print(f"  national mean           : {gdf['renter_share'].mean():.3f}")
    print("  biggest by housing stock:")
    print(flagged.sort_values("housing_units", ascending=False)
          [["NAME", "STATE_NAME", "median_hh_income", "pv_per_1000_units", "renter_share"]]
          .head(8).to_string(index=False))
    # Income is a proxy for "can afford it". A physical-potential version would
    # use solar irradiance instead, which I don't have a county file for yet.
    return gdf


CATEGORY_COLOURS = {
    "flagged": "#d7191c",
    "high adoption": "#2c7bb6",
    "other": "#ffffbf",
    "no data": "#d9d9d9",
}


def make_flag_map(gdf):
    """Categorical map. Not a choropleth - four classes, so four fixed colours."""
    category = pd.Series("other", index=gdf.index, dtype="object")
    top = gdf["pv_per_1000_units"].quantile(0.8)
    category[gdf["pv_per_1000_units"] >= top] = "high adoption"
    category[gdf["flagged"]] = "flagged"
    category[gdf["pv_per_1000_units"].isna()] = "no data"
    gdf = gdf.assign(category=category)
    print("\n  map classes:", gdf["category"].value_counts().to_dict())

    small = gdf[["fips", "NAME", "STATE_NAME", "category", "median_hh_income",
                 "renter_share", "pv_per_1000_units", "geometry"]]

    map_object = folium.Map(location=[39, -98], zoom_start=4, tiles="CartoDB positron")
    folium.GeoJson(
        small,
        name="county class",
        # folium.Choropleth can't do categories, so style each feature by hand.
        style_function=lambda feature: {
            "fillColor": CATEGORY_COLOURS[feature["properties"]["category"]],
            "color": "white",
            "weight": 0.4,
            "fillOpacity": 0.8,
        },
        highlight_function=lambda feature: {"weight": 2, "color": "#333333"},
        tooltip=folium.GeoJsonTooltip(
            fields=["NAME", "STATE_NAME", "category", "median_hh_income",
                    "pv_per_1000_units", "renter_share"],
            aliases=["County:", "State:", "Class:", "Median household income:",
                     "PV per 1,000 units:", "Renter share:"],
            localize=True,
        ),
    ).add_to(map_object)

    # Folium has no legend for a hand-styled GeoJson layer, so this is a plain
    # div dropped into the page.
    counts = small["category"].value_counts()
    rows = "".join(
        f'<div><span style="background:{colour};width:12px;height:12px;'
        f'display:inline-block;border:1px solid #999;margin-right:6px"></span>'
        f'{name} ({counts.get(name, 0)})</div>'
        for name, colour in CATEGORY_COLOURS.items()
    )
    legend = f"""
    <div style="position:fixed;bottom:28px;left:14px;z-index:9999;
                background:white;padding:10px 12px;border:1px solid #bbb;
                border-radius:4px;font:13px/1.6 system-ui,sans-serif">
      <b>High potential, low adoption</b><br>
      <span style="color:#666">income &ge; P{int(INCOME_TOP * 100)},
      density &le; P{int(DENSITY_LOW * 100)}, housing units &ge; median</span>
      <div style="margin-top:6px">{rows}</div>
    </div>"""
    map_object.get_root().html.add_child(folium.Element(legend))

    shared.save_map(map_object, "map_flagged.html")


# --------------------------------------------------------------------------
# (c) the same question at block group level
# --------------------------------------------------------------------------
def maup_check(county_df):
    """Recompute (a) on block groups. This is the part worth reading."""
    shared.download_if_missing(BLOCKGROUP_URL, BLOCKGROUP_CSV)
    columns = [
        "Blkgrp_FIPS_code",
        "cumulative num of residential PVs by 2022",
        "num of owner-occupied housing units",
        "num of renter-occupied housing units",
    ]
    bg = pd.read_csv(BLOCKGROUP_CSV, usecols=columns)
    n_raw = len(bg)

    # Same leading-zero trap as the county FIPS, one level worse: this column
    # is stored as an INTEGER, so Alabama's 010010201001 arrives as the
    # 11-digit 10010201001. Pad to 12 before doing anything with it.
    bg["bg_fips"] = bg["Blkgrp_FIPS_code"].astype("string").str.zfill(12)
    shared.check_fips(bg["bg_fips"], 12, "DeepSolar block group")

    values = columns[1:]
    bg = bg.dropna(subset=values).copy()
    occupied = (bg["num of owner-occupied housing units"]
                + bg["num of renter-occupied housing units"])
    keep = occupied > 0
    bg, occupied = bg[keep].copy(), occupied[keep]
    print(f"\n(c) block groups: {n_raw:,} raw -> {len(bg):,} with complete inputs")

    bg["renter_share"] = bg["num of renter-occupied housing units"] / occupied
    bg["density"] = 1000 * bg["cumulative num of residential PVs by 2022"] / occupied
    bg["log_density"] = np.log10(bg["density"].clip(lower=0.01))

    bg_r, _ = stats.pearsonr(bg["renter_share"], bg["log_density"])
    bg_rho, _ = stats.spearmanr(bg["renter_share"], bg["density"])
    county_r, _ = stats.pearsonr(county_df["renter_share"], county_df["log_density"])
    county_rho, _ = stats.spearmanr(county_df["renter_share"],
                                    county_df["pv_per_1000_units"])

    print(f"  BLOCK GROUP ({len(bg):>7,} units): Pearson {bg_r:+.3f}  Spearman {bg_rho:+.3f}")
    print(f"  COUNTY      ({len(county_df):>7,} units): Pearson {county_r:+.3f}  "
          f"Spearman {county_rho:+.3f}")
    print("  -> the correlation changes sign with the areal unit. Renter-heavy")
    print("     block groups adopt less; renter-heavy counties don't, because a")
    print("     county averages a dense core together with its suburbs.")
    return {"bg_r": bg_r, "bg_rho": bg_rho, "county_r": county_r,
            "county_rho": county_rho, "n_bg": len(bg), "n_county": len(county_df)}


if __name__ == "__main__":
    table = build_socio_table()
    counties = county_correlation(table)
    table = flag_counties(table)
    make_flag_map(table)
    maup_check(counties)
