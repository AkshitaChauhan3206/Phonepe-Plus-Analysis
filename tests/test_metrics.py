"""Simple checks that the calculations and the data agree. Run with: pytest"""

import pytest

from src import metrics
from src.data_loader import load_tables


@pytest.fixture(scope="module")
def tables():
    return load_tables()


def test_files_have_no_missing_values(tables):
    for name, df in tables.items():
        assert df.isna().sum().sum() == 0, name


def test_state_and_district_files_agree(tables):
    agg = tables["aggregated_transaction"]["amount"].sum()
    mapped = tables["map_transaction"]["amount"].sum()
    assert abs(agg - mapped) / agg < 1e-9


def test_brand_users_add_up_to_registered_users(tables):
    brand = tables["aggregated_user"].groupby(["year", "quarter"])["user_counts"].sum()
    reg = tables["map_user"].groupby(["year", "quarter"])["registered_user_counts"].sum()
    assert ((brand / reg.loc[brand.index]) - 1).abs().max() < 1e-9


def test_users_are_not_added_across_quarters(tables):
    full_year, _ = metrics.users_by_state(tables, 2022, None)
    last_quarter, _ = metrics.users_by_state(tables, 2022, 4)
    assert full_year["users"].sum() == last_quarter["users"].sum()


def test_brand_snapshot_stops_at_2022_q1(tables):
    _, snap = metrics.users_by_state(tables, 2022, None, brand="Xiaomi")
    assert snap == (2022, 1)


def test_cagr_example():
    assert round(metrics.cagr(100, 400, 2), 1) == 100.0


def test_state_table_has_all_36_states(tables):
    assert len(metrics.state_table(tables, 2022, None)) == 36


def test_payment_shares_add_to_100(tables):
    mix = metrics.payment_mix(tables, 2022, None)
    assert abs(mix["amount_share"].sum() - 100) < 1e-9
