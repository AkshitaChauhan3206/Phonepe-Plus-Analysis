"""Works out every number that is written in the project report, so the text never needs typing by hand."""

import numpy as np
import pandas as pd

from . import metrics


def national_story(tables):
    """Yearly and quarterly numbers for all India."""
    qt = metrics.quarterly_table(tables)
    yt = metrics.yearly_table(qt)
    yt["amount_yoy"] = metrics.growth_percent(yt["amount"])
    yt["count_yoy"] = metrics.growth_percent(yt["trans_counts"])
    yt["user_yoy"] = metrics.growth_percent(yt["users"])
    qt["amount_qoq"] = metrics.growth_percent(qt["amount"])
    years = int(yt["year"].iloc[-1] - yt["year"].iloc[0])
    cagrs = {col: metrics.cagr(yt[col].iloc[0], yt[col].iloc[-1], years)
             for col in ["amount", "trans_counts", "users"]}
    falls = qt[qt["amount_qoq"] < 0][["period", "amount_qoq"]]
    return {"quarterly": qt, "yearly": yt, "cagr": cagrs, "falls": falls}


def payment_story(tables):
    """Payment type shares in the first and the last year."""
    trend = metrics.payment_trend(tables)
    first = trend[trend["year"] == trend["year"].min()].set_index("trans_type")
    last = trend[trend["year"] == trend["year"].max()].set_index("trans_type")
    mix_last = metrics.payment_mix(tables, int(trend["year"].max()), None)
    return {"trend": trend, "first": first, "last": last, "mix_last": mix_last}


def state_story(tables, year=2022):
    """Ranking, concentration and growth of states."""
    now = metrics.state_table(tables, year, None).sort_values("amount", ascending=False)
    first = metrics.state_table(tables, 2018, None)
    now["amount_share"] = now["amount"] / now["amount"].sum() * 100
    first["amount_share"] = first["amount"] / first["amount"].sum() * 100
    top5_now = now.head(5)["amount_share"].sum()
    top5_first = first.sort_values("amount", ascending=False).head(5)["amount_share"].sum()
    growth = metrics.state_growth(tables, "amount", 2019, year, None)
    big = growth.merge(now[["states", "amount"]], on="states")
    big = big[big["amount"] >= now["amount"].median()]
    return {"now": now, "first": first, "top5_now": top5_now, "top5_first": top5_first,
            "growth": growth.sort_values("cagr_pct", ascending=False),
            "growth_big": big.sort_values("cagr_pct", ascending=False)}


def user_story(tables):
    """Users and engagement."""
    users_now = metrics.state_table(tables, 2022, 4).sort_values("users", ascending=False)
    brands_first, _ = metrics.brand_table(tables, 2018, 1)
    brands_last, _ = metrics.brand_table(tables, 2022, 1)
    return {"users_now": users_now, "brands_first": brands_first, "brands_last": brands_last}


def district_story(tables, year=2022):
    """Biggest districts by money and by users."""
    dt = metrics.district_table(tables, year, None)
    return {"money": dt.sort_values("amount", ascending=False).head(10),
            "users": dt.sort_values("users", ascending=False).head(10),
            "count": len(dt)}


def quarter_pattern(tables):
    """Average quarter on quarter growth of each quarter number (skipping 2018 Q1)."""
    qt = metrics.quarterly_table(tables)
    qt["qoq"] = metrics.growth_percent(qt["amount"])
    return qt.groupby("quarter")["qoq"].mean()
