"""Tests for src/gerda/catalog.py."""

from __future__ import annotations

import json
import re
from importlib.resources import files
from pathlib import Path

import pandas as pd
import pytest

from gerda import catalog, datasets

FIXTURE_DIR = Path(__file__).parent / "fixtures"


def test_catalog_has_59_entries():
    assert len(catalog.load_catalog()) == 59


def test_datasets_returns_dataframe():
    df = datasets()
    assert isinstance(df, pd.DataFrame)
    assert list(df.columns) == [
        "data_name",
        "description",
        "election_type",
        "geographic_level",
        "year_start",
        "year_end",
        "boundary",
        "formats",
        "candidate_info",
    ]
    assert len(df) == 59


def test_every_url_is_well_formed():
    df = catalog.load_catalog()
    url_pattern = re.compile(
        r"^https://github\.com/awiedem/german_election_data/raw/refs/heads/main/data/.+\.(rds|csv)$"
    )
    for url in df["rds_url"]:
        assert url_pattern.match(url), url
    for url in df["csv_url"].dropna():
        assert url_pattern.match(url), url


def test_unique_names():
    names = catalog.names()
    assert len(names) == len(set(names))


def test_find_known_dataset():
    entry = catalog.find("federal_muni_harm_25")
    assert entry["name"] == "federal_muni_harm_25"
    assert entry["rds_url"].endswith("federal_muni_harm_25.rds")
    assert "2025" in entry["description"]


def test_find_unknown_raises():
    with pytest.raises(KeyError):
        catalog.find("not_a_real_dataset")


def test_recent_r_catalog_changes_are_present():
    expected = {
        "federal_wkr_unharm",
        "federal_wkr_unharm_long",
        "federal_wkr_2021_on_2025",
        "wkr_2021_to_2025_crosswalk",
        "ltw_wkr_unharm",
        "ltw_wkr_unharm_long",
        "landrat_unharm",
        "landrat_candidates",
        "county_council_seats",
    }
    assert expected <= set(catalog.names())
    assert "county_elec_harm_21" not in catalog.names()


def test_updated_municipal_metadata():
    entries = catalog.load_catalog().set_index("data_name")
    assert "1969-2026" in entries.loc["municipal_unharm", "description"]
    assert "1990-2026" in entries.loc["municipal_harm", "description"]
    assert "1969-2026" in entries.loc["municipal_harm_25", "description"]


def test_structured_metadata_for_new_families():
    entries = datasets().set_index("data_name")
    assert entries.loc["ltw_wkr_unharm", "geographic_level"] == "wahlkreis"
    assert entries.loc["landrat_candidates", "candidate_info"]
    assert entries.loc["landrat_candidates", "election_type"] == "landrat"
    assert entries.loc["county_council_seats", "boundary"] == "2021"
    assert entries.loc["county_council_seats", "year_start"] == 2008


def test_rds_only_entries_do_not_advertise_csv():
    entry = catalog.find("crosswalk_ags_2023_to_2025")
    assert entry["formats"] == "rds"
    assert entry["rds_url"].endswith(".rds")
    assert entry["csv_url"] is None


def test_catalog_matches_r_0_8_5_snapshot():
    """Guard all names, descriptions, paths, and structured metadata."""
    packaged = json.loads(
        files("gerda").joinpath("_catalog.json").read_text(encoding="utf-8")
    )
    authoritative = json.loads(
        (FIXTURE_DIR / "r_catalog_0_8_5.json").read_text(encoding="utf-8")
    )
    assert packaged == authoritative


def test_year_ranges_match_published_files():
    """Ranges corrected in R gerda 0.8.2 and 0.8.5 to match the published files."""
    entries = datasets().set_index("data_name")
    expected = {
        "state_unharm": (1946, 2026),
        "state_harm": (1990, 2020),
        "federal_cty_unharm": (1953, 2025),
        "european_muni_harm": (2009, 2024),
        "mayoral_unharm": (1945, 2026),
    }
    for name, (start, end) in expected.items():
        assert entries.loc[name, "year_start"] == start, name
        assert entries.loc[name, "year_end"] == end, name


def test_no_current_boundary_label():
    assert "current" not in set(datasets()["boundary"])


def test_december_2026_release_entries():
    entries = datasets().set_index("data_name")
    for base in ("federal_muni_unharm", "federal_muni_harm_21", "federal_muni_harm_25"):
        for suffix in ("_first", "_proportional", "_first_proportional"):
            assert base + suffix in entries.index
        assert base + "_raked" not in entries.index
        assert entries.loc[base, "year_start"] == 1980
    for name in ("european_muni_unharm_proportional", "european_muni_harm_proportional"):
        assert name in entries.index
    assert entries.loc["federal_wkr_unharm", "year_start"] == 1949


def test_late_december_2026_updates():
    entries = catalog.load_catalog().set_index("data_name")
    lists = entries.loc["municipal_lists_unharm"]
    assert (lists["year_start"], lists["year_end"]) == (2020, 2020)
    assert lists["rds_url"].endswith("/municipal_lists_unharm.rds")
    for name in ("state_harm_21", "state_harm_23", "state_harm_25"):
        assert entries.loc[name, "year_start"] == 1946, name
        assert "1946-2026" in entries.loc[name, "description"], name
    assert entries.loc["county_elec_harm_21_muni", "year_start"] == 1990
