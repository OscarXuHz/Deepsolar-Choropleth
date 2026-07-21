"""Bits the three modules share.

I pulled these out after pasting the same loading code into module 2 and then
again into module 3. Nothing here is clever. The point is that the join key
(FIPS) and the ACS vintage get handled in exactly one place, because those are
the two things that broke every time I got them wrong.
"""

import os
from pathlib import Path

import geopandas as gpd
import pandas as pd
import requests
from dotenv import find_dotenv, load_dotenv


ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
DOCS = ROOT / "docs"

SOLAR_CSV = RAW / "deepsolar" / "county_level_data.csv"
COUNTY_SHP = RAW / "census" / "cb_2021_us_county_5m" / "cb_2021_us_county_5m.shp"
PV_COLUMN = "Total PV system count"

# ACS 5-year vintage. 2021 and not 2022, on purpose.
# DeepSolar's county FIPS are pre-2022, so Connecticut is still its eight old
# counties (09001-09015). ACS 2022 replaced those with nine planning regions
# (09110-09190), and joining against 2022 silently drops all of Connecticut.
# I hit this in module 2 first, as every CT county coming back null after a
# merge that looked correct on both sides - the keys just weren't the same
# vintage of Connecticut.
ACS_YEAR = 2021
ACS_URL = f"https://api.census.gov/data/{ACS_YEAR}/acs/acs5"

# ACS "jam values". A median that can't be computed comes back as a big
# negative number instead of null (-666666666 is the usual one). Leave it in
# and it quietly wrecks every mean and every colour scale downstream.
ACS_SENTINEL = -100_000_000


def census_api_key():
    """Read the key from a .env file (searched upwards from this file).

    api.census.gov used to answer keyless requests; it doesn't anymore, it
    returns an HTML page saying "a valid key must be included". Keys are free
    and instant: https://api.census.gov/data/key_signup.html
    """
    load_dotenv(find_dotenv(usecwd=True))
    key = os.environ.get("census_api_key") or os.environ.get("CENSUS_API_KEY")
    if not key:
        raise RuntimeError(
            "No Census API key. Copy .env.example to .env and put your key in "
            "it (get one at https://api.census.gov/data/key_signup.html)."
        )
    return key


def check_fips(series, width, name):
    """Fail loudly if a join key isn't a clean fixed-width FIPS string.

    Every join bug I had was this: a FIPS read as an integer, so 01001 becomes
    1001, so every county in states 01-09 silently fails to match.
    """
    assert series.isna().sum() == 0, f"{name}: has null FIPS"
    bad = ~series.str.fullmatch(rf"\d{{{width}}}")
    assert not bad.any(), (
        f"{name}: {bad.sum()} keys are not {width}-digit FIPS, "
        f"e.g. {series[bad].head().tolist()}"
    )
    assert not series.duplicated().any(), f"{name}: duplicate FIPS"


def load_deepsolar():
    """County PV counts. dtype=string on the way in so 01001 stays 01001."""
    solar = pd.read_csv(SOLAR_CSV, dtype={"county_FIPS": "string"})
    # The CSV happens to store them already zero-padded, but zfill is cheap
    # insurance against a re-download that doesn't.
    solar["fips"] = solar["county_FIPS"].str.zfill(5)
    check_fips(solar["fips"], 5, "DeepSolar")
    return solar


def load_counties():
    """2021 county polygons, reprojected to WGS84 for Folium."""
    counties = gpd.read_file(COUNTY_SHP)
    print(f"boundary CRS as read : {counties.crs}")   # EPSG:4269, NAD83
    counties = counties.to_crs("EPSG:4326")           # what Leaflet expects
    print(f"boundary CRS for map : {counties.crs}")
    counties["fips"] = counties["GEOID"].str.zfill(5)
    check_fips(counties["fips"], 5, "Census cb_2021")
    return counties


def acs_counties(variables):
    """Pull one row per county from the ACS 5-year API.

    `variables` maps ACS codes to the names I want, e.g.
    {"B25001_001E": "housing_units"}. All variables come back in one request.
    """
    codes = list(variables)
    response = requests.get(
        ACS_URL,
        params={"get": ",".join(codes), "for": "county:*", "key": census_api_key()},
        timeout=60,
    )
    response.raise_for_status()
    rows = response.json()
    acs = pd.DataFrame(rows[1:], columns=rows[0])

    # state + county are returned as separate 2- and 3-digit strings.
    acs["fips"] = acs["state"] + acs["county"]
    check_fips(acs["fips"], 5, f"ACS {ACS_YEAR}")

    out = pd.DataFrame({"fips": acs["fips"]})
    for code, name in variables.items():
        values = pd.to_numeric(acs[code], errors="coerce")
        out[name] = values.mask(values <= ACS_SENTINEL)
        n_jam = int((values <= ACS_SENTINEL).sum())
        if n_jam:
            print(f"  {code} -> {name}: {n_jam} jam values set to NaN")
    print(f"ACS {ACS_YEAR}: {len(out)} counties, variables {list(variables.values())}")
    return out


def download_if_missing(url, dest):
    """Cache a big file in data/raw/ instead of re-fetching it every run.

    Only module 3's block-group file needs this (45 MB, gitignored). Everything
    else in data/raw/ is small enough to keep in the repo.
    """
    dest = Path(dest)
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    print(f"downloading {url}\n  -> {dest} (this one is ~45 MB, once)")
    with requests.get(url, stream=True, timeout=300) as response:
        response.raise_for_status()
        part = dest.with_suffix(dest.suffix + ".part")
        with open(part, "wb") as handle:
            for chunk in response.iter_content(chunk_size=1 << 20):
                handle.write(chunk)
    part.replace(dest)
    return dest


def save_map(map_object, filename):
    DOCS.mkdir(parents=True, exist_ok=True)
    out = DOCS / filename
    map_object.save(out)
    size_mb = out.stat().st_size / 1e6
    print(f"saved {out.relative_to(ROOT)}  ({size_mb:.1f} MB)")
