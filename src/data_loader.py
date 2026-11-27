"""Reads the six csv files and adds clean name columns and a period label."""

import pandas as pd

from . import settings
from .geo import pretty_district, pretty_state


def load_tables():
    """Return a dictionary with one cleaned dataframe for every csv file."""
    tables = {}
    for name, path in settings.FILES.items():
        df = pd.read_csv(path, index_col=0)

        # Keep the original state key and add a readable name
        df["state"] = df["states"].map(pretty_state)

        # Label like "2022 Q4" so charts sort in time order
        df["period"] = df["year"].astype(str) + " Q" + df["quarter"].astype(str)

        # Only the district files have a district column
        if "district" in df.columns:
            df["district_name"] = df["district"].map(pretty_district)

        tables[name] = df
    return tables


def list_years(tables):
    """All years present in the transaction data."""
    return sorted(tables["aggregated_transaction"]["year"].unique().tolist())


def list_states(tables):
    """Pairs of (state key, readable name) sorted by readable name."""
    df = tables["aggregated_transaction"][["states", "state"]].drop_duplicates()
    return sorted(df.itertuples(index=False, name=None), key=lambda pair: pair[1])


def list_payment_types(tables):
    return sorted(tables["aggregated_transaction"]["trans_type"].unique().tolist())


def list_brands(tables):
    return sorted(tables["aggregated_user"]["brand"].unique().tolist())


def list_districts(tables, state_key):
    """Readable district names for one state."""
    df = tables["map_transaction"]
    names = df.loc[df["states"] == state_key, "district_name"].unique().tolist()
    return sorted(names)
