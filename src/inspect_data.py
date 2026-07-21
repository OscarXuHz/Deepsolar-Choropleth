"""Scratch script. This is what I actually ran before writing the modules.

It doesn't produce anything for the site - it just prints the things I needed
to see: are the FIPS the right length, does either side of the join have
duplicates, how many rows fall out, where does the distribution sit. Most of
the assertions in the three modules started life as a print statement in here.

I've left the commented-out lines where they were. They're the variants I tried
and didn't keep.

    python3 src/inspect_data.py
"""

import pandas as pd

import shared


def print_df_info(df, brief=True, columns=False):
    print(df.shape)
    if not brief:
        print(df.head(10))
        print(df.dtypes)
    if columns:
        print(df.columns)


df = pd.read_csv(shared.SOLAR_CSV, dtype={"county_FIPS": str})
gdf = shared.load_counties()

print("==========DeepSolar==========")
print(df.columns)
print(df.head(5))
print(df.dtypes)

# TEST - are all the FIPS 5 characters, or did some lose a leading zero?
lengths = df["county_FIPS"].apply(len)
print("==========Length of FIPS Codes:==========")
print(lengths.groupby(lengths).size().sort_values(ascending=False))
# print(lengths.value_counts())
# TEST_END

# TEST - same question on the Census side
geoid_lengths = gdf["GEOID"].apply(len)
print("==========Length of GEOID Codes:==========")
print(geoid_lengths.groupby(geoid_lengths).size().sort_values(ascending=False))
# TEST_END

print("==========Duplicates==========")
dupes = df.groupby("county_FIPS").size()
print("duplicates in DeepSolar:", dupes[dupes > 1].sum())
dupes = gdf.groupby("GEOID").size()
print("duplicates in Census   :", dupes[dupes > 1].sum())

print()
print("==========Row count before merge==========")
print(len(gdf))
joined = gdf.merge(df, how="left", left_on="GEOID", right_on="county_FIPS")
print("==========Row count after merge==========")
print(len(joined))
print("type:", type(joined))
print("crs :", joined.crs)          # the merge must not drop the crs
print("NAs :", joined[shared.PV_COLUMN].isnull().sum())

# Which keys are on one side only. The Census-only ones are the counties with
# no detected PV plus the territories; DeepSolar-only should be empty, and if
# it ever isn't, the boundary vintage is wrong.
df_only = df[~df["county_FIPS"].isin(gdf["GEOID"])].sort_values("county_FIPS")
print("==========DeepSolar only==========")
print(df_only["county_FIPS"].head(10))
gdf_only = gdf[~gdf["GEOID"].isin(df["county_FIPS"])].sort_values("GEOID")
print("==========Census only==========")
print(gdf_only[["GEOID", "NAME", "STATE_NAME"]].head(10).to_string(index=False))

print()
print("median PV count:", joined[shared.PV_COLUMN].median())
print("75%:", joined[shared.PV_COLUMN].quantile(0.75))
print("90%:", joined[shared.PV_COLUMN].quantile(0.9))
print("99%:", joined[shared.PV_COLUMN].quantile(0.99))
print("max:", joined[shared.PV_COLUMN].max())
print("==========10 counties with the highest PV count==========")
print(joined.sort_values(shared.PV_COLUMN, ascending=False)
      [["GEOID", shared.PV_COLUMN, "NAME", "STATE_NAME"]].head(10).to_string(index=False))

# This is where module 1's log-spaced bins came from - I wanted to see how many
# counties land in each one before committing to them.
bin_counts = pd.cut(
    joined[shared.PV_COLUMN].dropna(),
    bins=[0, 1, 10, 100, 1000, 10000, 100000, 200000],
    include_lowest=True,
).value_counts(sort=False)
print("==========PV count bins==========")
print(bin_counts)

# ---------------------------------------------------------------------------
# The ACS vintage check. This is the one that cost me an evening: with
# ACS_YEAR = 2022 every Connecticut county came back null after the merge, and
# I spent a while assuming the merge was broken before I looked at the FIPS.
# ---------------------------------------------------------------------------
housing = shared.acs_counties({"B25001_001E": "housing_units"})
merged = joined.merge(housing, how="outer", left_on="GEOID", right_on="fips",
                      indicator=True)
print("==========After outer merge==========")
print_df_info(merged)
for side in ("left_only", "right_only"):
    print(f"{side}:", (merged["_merge"] == side).sum())

print("==========Connecticut==========")
print("DeepSolar:", df[df["county_FIPS"].str.startswith("09")].shape[0])
print("Census   :", gdf[gdf["GEOID"].str.startswith("09")].shape[0])
print("ACS      :", housing[housing["fips"].str.startswith("09")].shape[0])
print(sorted(housing.loc[housing["fips"].str.startswith("09"), "fips"]))
# With ACS 2022 that last line prints 09110...09190 (the planning regions) and
# the join drops all of Connecticut. With 2021 it prints 09001...09015 and
# everything lines up.
