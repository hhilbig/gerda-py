# gerda

Lightweight Python loader for the [German Election Database (GERDA)](https://www.german-elections.com).
Downloads and returns pandas DataFrames for German federal, state, local,
mayoral, Landrat, county, and European Parliament elections (1945–2026), plus boundary
crosswalks. Python port of the [gerda R package](https://github.com/hhilbig/gerda).

## Install

```bash
pip install gerda                 # base install (pandas)
pip install "gerda[polars]"       # adds polars output support
```

Requires Python 3.11+.

## Use

```python
import gerda

# List all 62 datasets with geography, years, boundary target, and formats
catalog = gerda.datasets()

# Load federal county-level results
df = gerda.load("federal_cty_harm")

# Load harmonized municipal data and convert to polars
df = gerda.load("federal_muni_harm_25", as_polars=True)

# Force a fresh download (bypass cache)
df = gerda.load("federal_cty_harm", refresh=True)

# State-election results by constituency (Wahlkreis)
ltw = gerda.load("ltw_wkr_unharm")

# County-executive (Landrat) candidates
landrat = gerda.load("landrat_candidates")

# Annual county-council seat composition on current boundaries
seats = gerda.load("county_council_seats")
```

Files are downloaded from the [GERDA data repository](https://github.com/awiedem/german_election_data)
and cached in a platform-specific user cache directory: `~/.cache/gerda/` on
Linux, `~/Library/Caches/gerda/` on macOS, `%LOCALAPPDATA%\gerda\gerda\Cache`
on Windows. The exact path is available at runtime:

```python
from gerda.cache import cache_dir
print(cache_dir())
```

Downloaded files are reused until you ask for a new copy. The package does not
check for newer data, so after a GERDA data release, or after upgrading this
package, call `gerda.load(name, refresh=True)` once per dataset or delete the
files in the cache directory.

Cached files keep their original dataset names (e.g. `federal_cty_harm.rds`),
so it's safe to inspect or prune the cache by hand. RDS files are read with
[`pyreadr`](https://github.com/ofajardo/pyreadr); column dtypes (notably
string AGS codes with leading zeros) are preserved automatically. Copies of
`ags_crosswalks` downloaded before 1 January 2027 store `ags` as a number; call
`gerda.load("ags_crosswalks", refresh=True)` once to get the corrected file.

## Vote shares

Party columns hold vote shares as fractions of 1. The denominator depends on the
file:

| Files | Vote count |
|---|---|
| `federal_muni_unharm`, `federal_muni_unharm_raked`, `federal_muni_unharm_proportional`, `federal_cty_unharm` | `share * number_voters` (all voters, including invalid votes) |
| All other files with party shares, including the harmonized federal files and all first-vote files (`_first`) | `share * valid_votes` |

`federal_muni_raw` holds vote counts, not shares. The `_long` files and
`municipal_lists_unharm` have counts in `votes` and shares in `vote_share`. When
summing parties, leave out columns that repeat others: `far_right`, `far_left`,
`far_left_w_linke`, and `cdu_csu` in files that also have `cdu` and `csu`.

## Dataset keys

The structured columns returned by `gerda.datasets()` can be used to select
datasets by election type, geographic level, years, boundary target, available
formats, and whether they contain candidate information.

- `federal_wkr_*`: federal constituencies, keyed by `wkr_nr`, vote type (`stimme`)
  and election year; long files additionally identify party.
  `federal_wkr_2021_on_2025` has only the 2021 result and no year column.
- `federal_muni_*_raked`: the same files as `federal_muni_unharm`,
  `federal_muni_harm_21` and `federal_muni_harm_25`.
- `ltw_wkr_*`: state constituencies, keyed by state, `wkr_nr`, vote type
  (`stimme`) and election year; long files additionally identify party.
- `landrat_unharm`: county-executive elections, identified by `ags`, election
  date, and round. `landrat_candidates` adds person-level candidates.
- `municipal_lists_unharm`: every list in the Bayern 2020 council elections with
  votes and seats, identified by `ags` and `list_nr`. No other state or year.
- `county_council_seats`: annual county seat composition on 2021 county
  boundaries, identified by county and year.
- `federal_cty_unharm`: use `county_code` and `election_year`. The legacy
  aliases `ags` and `year` remain through Python gerda 0.6 and will be removed
  in v0.7.

## Party crosswalk

Map GERDA party names to ParlGov attributes and PolPaL party IDs:

```python
import gerda

gerda.party_crosswalk(["cdu", "spd", "linke_pds"], "left_right")
# 0    6.2503
# 1    3.6451
# 2    1.2152
# dtype: float64

gerda.party_crosswalk(["cdu", "afd"], "family_name_short")
# 0      chr
# 1    right
```

See `gerda.crosswalk.destinations()` for the full list of 24 destination
columns (party names, family, ideology scales, ParlGov IDs, and the PolPaL IDs
`polpal_id`, `polpal_id_earlier` and `polpal_id_since`). Six party columns hold
one party up to an election and a different party from then on (`grune`/`gruene`,
`die_linke`/`linke_pds`, `graue`/`die_grauen`); for an election year before
`polpal_id_since`, use `polpal_id_earlier`. PolPaL is licensed under ODC-By 1.0:
cite it when you use these IDs.

Parties that ParlGov does not cover, including BSW and WerteUnion, return their
names but missing values for party family, ideology scales, and ParlGov
identifiers. BSW has a `polpal_id`.

## Scope

This package provides three workflows from the broader R package: `load`,
`datasets`, and `party_crosswalk`. The bundled INKAR / Zensus 2022 tables and
their merge helpers (`add_gerda_covariates`, `add_gerda_census`) are
intentionally **not** ported — Python users can do their own merges. If you
need them, use the R package.

## Citation

Heddesheimer, Hilbig, Sichart, and Wiedemann.
"GERDA: The German Election Database."
*Scientific Data* (2025). [doi:10.1038/s41597-025-04811-5](https://doi.org/10.1038/s41597-025-04811-5)
