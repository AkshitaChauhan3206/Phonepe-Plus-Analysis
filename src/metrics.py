"""All the calculations of the project. Only pandas is used here so it is easy to test."""

import numpy as np
import pandas as pd

from . import settings
from .geo import STATE_CENTRES


def period_mask(df, year, quarter):
    """True for rows of the chosen year, and of the chosen quarter if one is given."""
    mask = df["year"] == year
    if quarter is not None:
        mask = mask & (df["quarter"] == quarter)
    return mask


def snapshot_period(year, quarter, last=None):
    """Registered users are a running total, so we take one quarter, not a sum.
    With all quarters chosen we use the last quarter of the year."""
    q = 4 if quarter is None else quarter
    if last is not None and (year, q) > last:
        return last
    return year, q


def add_ratios(df):
    """Add average value, amount per user and transactions per user."""
    counts = df["trans_counts"].replace(0, np.nan)
    users = df["users"].replace(0, np.nan)
    df["avg_value"] = df["amount"] / counts
    df["amount_per_user"] = df["amount"] / users
    df["trans_per_user"] = df["trans_counts"] / users
    return df


def trans_by_state(tables, year, quarter, trans_type=None):
    """Transaction count and amount of every state."""
    df = tables["aggregated_transaction"]
    df = df[period_mask(df, year, quarter)]
    if trans_type:
        df = df[df["trans_type"] == trans_type]
    return df.groupby("states", as_index=False)[["trans_counts", "amount"]].sum()


def users_by_state(tables, year, quarter, brand=None):
    """Registered users of every state. Returns the table and the quarter used."""
    if brand:
        y, q = snapshot_period(year, quarter, settings.LAST_BRAND_PERIOD)
        df = tables["aggregated_user"]
        df = df[(df["year"] == y) & (df["quarter"] == q) & (df["brand"] == brand)]
        out = df.groupby("states", as_index=False)["user_counts"].sum()
        out = out.rename(columns={"user_counts": "users"})
    else:
        y, q = snapshot_period(year, quarter)
        df = tables["map_user"]
        df = df[(df["year"] == y) & (df["quarter"] == q)]
        out = df.groupby("states", as_index=False)["registered_user_counts"].sum()
        out = out.rename(columns={"registered_user_counts": "users"})
    return out, (y, q)


def state_table(tables, year, quarter, trans_type=None, brand=None):
    """One row per state with every metric, plus the map position."""
    trans = trans_by_state(tables, year, quarter, trans_type)
    users, snap = users_by_state(tables, year, quarter, brand)
    out = trans.merge(users, on="states", how="outer").fillna(0)
    out = add_ratios(out)
    out["state"] = out["states"].map(lambda key: tables["aggregated_transaction"]
                                     .loc[tables["aggregated_transaction"]["states"] == key, "state"].iloc[0])
    out["lat"] = out["states"].map(lambda key: STATE_CENTRES[key][0])
    out["lon"] = out["states"].map(lambda key: STATE_CENTRES[key][1])
    out.attrs["snapshot"] = snap
    return out


def scope_totals(tables, year, quarter, state=None, trans_type=None, brand=None):
    """Totals for all India, or for one state if a state key is given."""
    table = state_table(tables, year, quarter, trans_type, brand)
    if state:
        table = table[table["states"] == state]
    total = {
        "amount": table["amount"].sum(),
        "trans_counts": table["trans_counts"].sum(),
        "users": table["users"].sum(),
    }
    total = add_ratios(pd.DataFrame([total])).iloc[0].to_dict()
    return total


def quarterly_table(tables, state=None, trans_type=None, brand=None):
    """One row for each quarter from 2018 Q1 to 2022 Q4."""
    trans = tables["aggregated_transaction"]
    if state:
        trans = trans[trans["states"] == state]
    if trans_type:
        trans = trans[trans["trans_type"] == trans_type]
    trans = trans.groupby(["year", "quarter"], as_index=False)[["trans_counts", "amount"]].sum()

    if brand:
        users = tables["aggregated_user"]
        users = users[users["brand"] == brand]
        value_col = "user_counts"
    else:
        users = tables["map_user"]
        value_col = "registered_user_counts"
    if state:
        users = users[users["states"] == state]
    users = users.groupby(["year", "quarter"], as_index=False)[value_col].sum()
    users = users.rename(columns={value_col: "users"})

    out = trans.merge(users, on=["year", "quarter"], how="left")
    out = add_ratios(out)
    out["period"] = out["year"].astype(str) + " Q" + out["quarter"].astype(str)
    return out.sort_values(["year", "quarter"]).reset_index(drop=True)


def yearly_table(quarterly):
    """Money and counts are added up. Users take the last quarter of the year."""
    flows = quarterly.groupby("year")[["trans_counts", "amount"]].sum()
    users = quarterly.groupby("year")["users"].last()
    out = flows.join(users).reset_index()
    return add_ratios(out)


def growth_percent(series):
    """Percent change from one value to the next."""
    return series.pct_change() * 100


def cagr(start_value, end_value, years):
    """Compound growth per year in percent."""
    if start_value is None or start_value <= 0 or years <= 0:
        return np.nan
    return ((end_value / start_value) ** (1 / years) - 1) * 100


def state_growth(tables, metric_key, year_a, year_b, quarter, trans_type=None, brand=None):
    """Growth of every state between two years for one metric."""
    start_year, end_year = sorted([year_a, year_b])
    start = state_table(tables, start_year, quarter, trans_type, brand)
    end = state_table(tables, end_year, quarter, trans_type, brand)
    out = start[["states", "state", metric_key]].merge(
        end[["states", metric_key]], on="states", suffixes=("_from", "_to"))
    out = out.rename(columns={f"{metric_key}_from": "from_value", f"{metric_key}_to": "to_value"})
    gap = end_year - start_year
    out["growth_pct"] = np.where(out["from_value"] > 0,
                                 (out["to_value"] / out["from_value"] - 1) * 100, np.nan)
    out["cagr_pct"] = [cagr(a, b, gap) for a, b in zip(out["from_value"], out["to_value"])]
    return out


def district_table(tables, year, quarter, state=None):
    """Transactions and users of every district, for one state or for all India."""
    trans = tables["map_transaction"]
    trans = trans[period_mask(trans, year, quarter)]
    if state:
        trans = trans[trans["states"] == state]
    trans = trans.groupby(["states", "state", "district_name"], as_index=False)[
        ["trans_counts", "amount"]].sum()

    y, q = snapshot_period(year, quarter)
    users = tables["map_user"]
    users = users[(users["year"] == y) & (users["quarter"] == q)]
    if state:
        users = users[users["states"] == state]
    users = users.groupby(["states", "district_name"], as_index=False)["registered_user_counts"].sum()
    users = users.rename(columns={"registered_user_counts": "users"})

    out = trans.merge(users, on=["states", "district_name"], how="outer").fillna(0)
    out["state"] = out["states"].map(lambda key: tables["map_transaction"]
                                     .loc[tables["map_transaction"]["states"] == key, "state"].iloc[0])
    return add_ratios(out)


def district_quarterly(tables, state, district_name):
    """Quarter by quarter numbers of one district."""
    trans = tables["map_transaction"]
    trans = trans[(trans["states"] == state) & (trans["district_name"] == district_name)]
    users = tables["map_user"]
    users = users[(users["states"] == state) & (users["district_name"] == district_name)]
    users = users[["year", "quarter", "registered_user_counts"]].rename(
        columns={"registered_user_counts": "users"})
    out = trans[["year", "quarter", "period", "trans_counts", "amount"]].merge(
        users, on=["year", "quarter"], how="left")
    return add_ratios(out).sort_values(["year", "quarter"]).reset_index(drop=True)


def payment_mix(tables, year, quarter, state=None):
    """Amount, count, share and average value of each payment type."""
    df = tables["aggregated_transaction"]
    df = df[period_mask(df, year, quarter)]
    if state:
        df = df[df["states"] == state]
    out = df.groupby("trans_type", as_index=False)[["trans_counts", "amount"]].sum()
    out["amount_share"] = out["amount"] / out["amount"].sum() * 100
    out["count_share"] = out["trans_counts"] / out["trans_counts"].sum() * 100
    out["avg_value"] = out["amount"] / out["trans_counts"].replace(0, np.nan)
    return out.sort_values("amount", ascending=False).reset_index(drop=True)


def payment_trend(tables, state=None):
    """Yearly amount and count for each payment type."""
    df = tables["aggregated_transaction"]
    if state:
        df = df[df["states"] == state]
    out = df.groupby(["year", "trans_type"], as_index=False)[["trans_counts", "amount"]].sum()
    out["amount_share"] = out["amount"] / out.groupby("year")["amount"].transform("sum") * 100
    out["count_share"] = out["trans_counts"] / out.groupby("year")["trans_counts"].transform("sum") * 100
    return out


def brand_table(tables, year, quarter, state=None):
    """Users of each phone brand. Returns the table and the quarter used."""
    y, q = snapshot_period(year, quarter, settings.LAST_BRAND_PERIOD)
    df = tables["aggregated_user"]
    df = df[(df["year"] == y) & (df["quarter"] == q)]
    if state:
        df = df[df["states"] == state]
    out = df.groupby("brand", as_index=False)["user_counts"].sum()
    out["share"] = out["user_counts"] / out["user_counts"].sum() * 100
    return out.sort_values("user_counts", ascending=False).reset_index(drop=True), (y, q)


def brand_trend(tables, state=None, top_brands=6):
    """Share of the biggest brands in every quarter. Smaller brands are joined as Other brands."""
    df = tables["aggregated_user"]
    if state:
        df = df[df["states"] == state]
    out = df.groupby(["period", "brand"], as_index=False)["user_counts"].sum()
    total = out.groupby("period")["user_counts"].transform("sum")
    out["share"] = out["user_counts"] / total * 100

    last = out["period"].max()
    leaders = (out[out["period"] == last].sort_values("user_counts", ascending=False)
               .head(top_brands)["brand"].tolist())
    out["brand"] = np.where(out["brand"].isin(leaders), out["brand"], "Other brands")
    return out.groupby(["period", "brand"], as_index=False)["share"].sum()


def top_lists(tables, year, quarter, state=None, top_n=10):
    """Top districts by transactions and by users from the two top files.
    These files are quarterly, so with all quarters chosen the last quarter is used."""
    q = 4 if quarter is None else quarter
    trans = tables["top_transaction"]
    users = tables["top_user"]
    trans = trans[(trans["year"] == year) & (trans["quarter"] == q)]
    users = users[(users["year"] == year) & (users["quarter"] == q)]
    if state:
        trans = trans[trans["states"] == state]
        users = users[users["states"] == state]
    trans = trans.sort_values("amount", ascending=False).head(top_n)
    users = users.sort_values("registered_user_counts", ascending=False).head(top_n)
    return trans, users, q


def build_state_master(tables):
    """Merge the transaction and user files into one table of state, year and quarter."""
    trans = tables["aggregated_transaction"].groupby(
        ["states", "state", "year", "quarter"], as_index=False)[["trans_counts", "amount"]].sum()
    users = tables["map_user"].groupby(
        ["states", "year", "quarter"], as_index=False)["registered_user_counts"].sum()
    users = users.rename(columns={"registered_user_counts": "users"})
    out = trans.merge(users, on=["states", "year", "quarter"], how="left")
    return add_ratios(out)


def build_district_master(tables):
    """Merge district transactions and district users into one table."""
    trans = tables["map_transaction"][["states", "state", "district_name", "year", "quarter",
                                       "trans_counts", "amount"]]
    users = tables["map_user"][["states", "district_name", "year", "quarter",
                                "registered_user_counts"]].rename(
        columns={"registered_user_counts": "users"})
    out = trans.merge(users, on=["states", "district_name", "year", "quarter"], how="left")
    return add_ratios(out)


def payment_quarterly(tables, state=None):
    """Amount and count of each payment type in every quarter."""
    df = tables["aggregated_transaction"]
    if state:
        df = df[df["states"] == state]
    out = df.groupby(["period", "trans_type"], as_index=False)[["trans_counts", "amount"]].sum()
    return out.sort_values("period").reset_index(drop=True)


def engagement_spread(tables):
    """Transactions per registered user of every state in each year (year of payments over year end users)."""
    frames = []
    for year in sorted(tables["aggregated_transaction"]["year"].unique()):
        table = state_table(tables, int(year), None)
        frames.append(table[["state", "trans_per_user"]].assign(year=str(int(year))))
    return pd.concat(frames, ignore_index=True)


def pareto_table(state_df, key):
    """States sorted from big to small with the running share of the total."""
    out = state_df[state_df[key] > 0].sort_values(key, ascending=False).reset_index(drop=True)
    out["cumulative_share"] = out[key].cumsum() / out[key].sum() * 100
    return out
