"""The published plants table: EIA-860M plants with a place, for the project map."""
import plants


def row(**kw):
    base = {"source": "eia860m", "release": "EIA-860M August 2026", "facility_id": "eia:1:operating",
            "eia_plant_id": "1", "name": "Ripley", "operator": "MN8 Energy LLC", "state": "MD",
            "county": "Charles", "county_fips": "24017", "technology": "solar", "status": "operating",
            "capacity_mw": "27.5", "year": "2023", "latitude": "38.5", "longitude": "-77.0"}
    base.update(kw)
    return base


def test_keeps_eia_plants_with_a_place_and_cites_eia():
    out = plants.build([row()])
    assert len(out) == 1 and list(out[0]) == plants.OUT_FIELDS
    assert out[0]["source_url"] == plants.SOURCE_URL and out[0]["plant_id"] == "1"


def test_leaves_out_retired_duplicates_and_unplaced_rows():
    rows = [row(status="retired"), row(source="uswtdb"), row(county_fips="2401"),
            row(latitude=""), row(longitude="-200"), row(status="")]
    assert plants.build(rows) == []


def test_every_status_the_map_draws_is_kept_in_id_order():
    rows = [row(facility_id=f"eia:{i}:{s}", status=s) for i, s in reversed(list(enumerate(plants.STATUSES)))]
    out = plants.build(rows)
    assert [r["status"] for r in out] == list(plants.STATUSES)


def test_no_row_carries_an_outcome_or_score():
    assert not {"outcome", "score", "severity_score", "outcome_defensible"} & set(plants.OUT_FIELDS)
