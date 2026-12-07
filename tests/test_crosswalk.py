"""Tests for src/gerda/crosswalk.py."""

from __future__ import annotations

import math

import pandas as pd
import pytest

from gerda import party_crosswalk
from gerda.crosswalk import _lookup, destinations


def test_lookup_loads():
    lt = _lookup()
    assert isinstance(lt, pd.DataFrame)
    assert "party_gerda" in lt.columns
    assert len(lt) > 0


def test_destinations_has_24_options():
    """Mirrors the R docs: 24 destination columns excluding party_gerda."""
    assert len(destinations()) == 24
    assert "party_gerda" not in destinations()


def test_left_right_known_values():
    """R README: party_crosswalk(c("cdu","spd","linke_pds",NA), "left_right")."""
    out = party_crosswalk(["cdu", "spd", "linke_pds", None], "left_right")
    assert out.iloc[0] == pytest.approx(6.2503, abs=1e-4)
    assert out.iloc[1] == pytest.approx(3.6451, abs=1e-4)
    assert out.iloc[2] == pytest.approx(1.2152, abs=1e-4)
    assert math.isnan(out.iloc[3])


def test_family_name_short():
    """R README: party_crosswalk(c("cdu","afd"), "family_name_short")."""
    out = party_crosswalk(["cdu", "afd"], "family_name_short")
    assert out.iloc[0] == "chr"
    assert out.iloc[1] == "right"


def test_unknown_party_returns_nan_numeric():
    out = party_crosswalk(["cdu", "this_is_not_a_party"], "left_right")
    assert out.iloc[0] == pytest.approx(6.2503, abs=1e-4)
    assert math.isnan(out.iloc[1])


def test_unknown_party_returns_na_string():
    out = party_crosswalk(["cdu", "totally_fake"], "family_name_short")
    assert out.iloc[0] == "chr"
    assert pd.isna(out.iloc[1])


def test_invalid_destination_raises():
    with pytest.raises(ValueError, match="not a valid destination"):
        party_crosswalk(["cdu"], "not_a_real_column")


def test_destination_must_be_string():
    with pytest.raises(TypeError):
        party_crosswalk(["cdu"], ["left_right"])


def test_single_string_input_rejected():
    """party_crosswalk('cdu', ...) should error, not silently iterate over chars."""
    with pytest.raises(TypeError, match="sequence of strings"):
        party_crosswalk("cdu", "left_right")


def test_non_string_element_rejected():
    with pytest.raises(TypeError, match="strings or None"):
        party_crosswalk([1, 2, 3], "left_right")


def test_empty_input():
    out = party_crosswalk([], "left_right")
    assert isinstance(out, pd.Series)
    assert len(out) == 0


def test_returns_pd_series():
    out = party_crosswalk(["cdu"], "party_name_short")
    assert isinstance(out, pd.Series)


def test_parties_not_in_parlgov_have_names_only():
    """BSW and WerteUnion were added in R gerda 0.8.2 with names only."""
    short = party_crosswalk(["bsw", "werteunion"], "party_name_short")
    assert list(short) == ["BSW", "WerteUnion"]
    assert party_crosswalk(["bsw", "werteunion"], "left_right").isna().all()
    assert party_crosswalk(["bsw"], "family_name").isna().all()


def test_afd_left_right_refreshed():
    assert party_crosswalk(["afd"], "left_right").iloc[0] == pytest.approx(8.8)


def test_polpal_ids():
    """Mirrors the R test of the PolPaL destinations (gerda 0.8.4)."""
    ids = party_crosswalk(["cdu", "grune", "dkp", "kpd", "unknown"], "polpal_id")
    assert ids.iloc[:3].tolist() == [1375.0, 1816.0, 9629.0]
    assert ids.iloc[3:].isna().all()
    split = ["grune", "linke_pds", "die_grauen"]
    assert party_crosswalk(split, "polpal_id_earlier").tolist() == [10.0, 86.0, 1652.0]
    assert party_crosswalk(split, "polpal_id_since").tolist() == [1994.0, 2009.0, 2017.0]


def test_parlgov_id_changes():
    assert math.isnan(party_crosswalk(["dkp"], "party_id").iloc[0])
    assert party_crosswalk(["b90_gr", "grune"], "party_id").tolist() == [255.0, 772.0]
