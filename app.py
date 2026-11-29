"""PhonePe Pulse: Data Visualization and Exploration. A Streamlit dashboard for digital payments in India."""

import inspect

import streamlit as st

from src import boundaries, charts, metrics, settings, theme
from src import formatting as fmt
from src.data_loader import (list_brands, list_districts, list_payment_types,
                             list_states, list_years, load_tables)

st.set_page_config(page_title="PhonePe Pulse | Data Visualization and Exploration", layout="wide",
                   initial_sidebar_state="expanded")
theme.inject_css(st)


@st.cache_data(show_spinner="Loading PhonePe data")
def get_tables():
    """Read the csv files once and keep them in memory."""
    return load_tables()


@st.cache_data(show_spinner="Loading India map")
def get_borders():
    """State borders from data/geo. If the file is missing one download is tried."""
    boundaries.ensure_file()
    return boundaries.load_states()


tables = get_tables()
borders = get_borders()

# Newer Streamlit versions use width="stretch", older ones use use_container_width
STRETCH_PARAM = "width" in inspect.signature(st.plotly_chart).parameters


# Every chart gets its own key, because two charts with the same data would get the same id
chart_counter = [0]


def show(fig):
    """Draw a Plotly figure that fills the column."""
    config = {"displayModeBar": False}
    chart_counter[0] += 1
    key = f"chart_{chart_counter[0]}"
    if STRETCH_PARAM:
        st.plotly_chart(fig, width="stretch", config=config, key=key)
    else:
        st.plotly_chart(fig, use_container_width=True, config=config, key=key)


def section(text, note=None):
    """Big heading of a part of the page."""
    st.markdown(f'<div class="section"><span class="section-title">{text}</span></div>', unsafe_allow_html=True)
    if note:
        st.markdown(f'<div class="section-note">{note}</div>', unsafe_allow_html=True)


def title(text, note=None):
    """Heading above one chart, with an optional grey note."""
    st.markdown(f'<div class="chart-title">{text}</div>', unsafe_allow_html=True)
    if note:
        st.markdown(f'<div class="chart-note">{note}</div>', unsafe_allow_html=True)


def change(new, old):
    """Percent change, or None when it cannot be worked out."""
    if old is None or old != old or new != new or old == 0:
        return None
    return (new / old - 1) * 100


def kpi(label, value_text, delta, compare_text, spark):
    """HTML of one KPI card with the change against the comparison year and a small trend line."""
    if delta is None:
        css, text = "flat", "no comparison"
    else:
        css = "up" if delta >= 0 else "down"
        text = f"{fmt.percent(delta)} vs {compare_text}"
    return (f'<div class="kpi"><div class="kpi-label">{label}</div>'
            f'<div class="kpi-value">{value_text}</div>'
            f'<div class="kpi-delta {css}">{text}</div>{spark}</div>')


def plain_kpi(label, value_text, note):
    """HTML of a KPI card with a grey note."""
    return (f'<div class="kpi"><div class="kpi-label">{label}</div>'
            f'<div class="kpi-value">{value_text}</div>'
            f'<div class="kpi-delta flat">{note}</div></div>')


# The twelve dropdowns of the control panel, in four groups
years = list_years(tables)
state_lookup = {name: key for key, name in list_states(tables)}

with st.sidebar:
    st.markdown('<p class="panel-title">Control panel</p>'
                '<p class="panel-sub">12 dropdowns. Every chart on the page follows them.</p>',
                unsafe_allow_html=True)
    st.markdown('<div class="panel-group">Time</div>', unsafe_allow_html=True)
    year = st.selectbox("1. Year", years, index=len(years) - 1)
    quarter_label = st.selectbox("2. Quarter", settings.QUARTER_CHOICES)
    other_years = [y for y in years if y != year]
    default_compare = other_years.index(year - 1) if (year - 1) in other_years else 0
    compare_year = st.selectbox("3. Compare with year", other_years, index=default_compare,
                                key=f"compare_{year}")
    growth_mode = st.selectbox("4. Growth view", settings.GROWTH_CHOICES)

    st.markdown('<div class="panel-group">Place</div>', unsafe_allow_html=True)
    state_label = st.selectbox("5. State or union territory", ["All India"] + list(state_lookup))
    state_key = state_lookup.get(state_label)
    district_options = ["All districts"] + (list_districts(tables, state_key) if state_key else [])
    district_label = st.selectbox("6. District", district_options, key=f"district_{state_key}")

    st.markdown('<div class="panel-group">Measure</div>', unsafe_allow_html=True)
    metric_name = st.selectbox("7. Map and ranking metric", list(settings.METRICS))
    type_label = st.selectbox("8. Payment type", ["All payment types"] + list_payment_types(tables))
    brand_label = st.selectbox("9. Mobile brand", ["All brands"] + list_brands(tables))

    st.markdown('<div class="panel-group">Display</div>', unsafe_allow_html=True)
    top_n = st.selectbox("10. Show top", settings.TOP_N_CHOICES, index=1)
    order = st.selectbox("11. Ranking order", settings.ORDER_CHOICES)
    label_mode = st.selectbox("12. Map labels", settings.LABEL_CHOICES)

# Turn the dropdown choices into values the calculations understand
quarter = None if quarter_label == "All quarters" else int(quarter_label[1])
trans_type = None if type_label.startswith("All") else type_label
brand = None if brand_label == "All brands" else brand_label
district = None if district_label == "All districts" else district_label
spec = settings.METRICS[metric_name]
key, kind, divisor = spec["key"], spec["kind"], spec["divisor"]
additive = key in ("amount", "trans_counts", "users")
scope_name = state_label if state_key else "All India"
period_text = f"{year} full year" if quarter is None else f"{year} Q{quarter}"
compare_text = f"{compare_year}" if quarter is None else f"{compare_year} Q{quarter}"
side = "Highest" if order == "Highest first" else "Lowest"

# Numbers for the selected period and for the comparison year
state_df = metrics.state_table(tables, year, quarter, trans_type, brand)
then_df = metrics.state_table(tables, compare_year, quarter, trans_type, brand)
snapshot = state_df.attrs.get("snapshot")
now = metrics.scope_totals(tables, year, quarter, state_key, trans_type, brand)
then = metrics.scope_totals(tables, compare_year, quarter, state_key, trans_type, brand)
qt = metrics.quarterly_table(tables, state_key, trans_type, brand)
yt = metrics.yearly_table(qt)

# Table used by the map and the rankings
valid = state_df.copy()
valid["value"] = valid[key]
valid = valid[valid["value"].notna()]
if additive:
    valid = valid[valid["value"] > 0]
valid["rank"] = valid["value"].rank(ascending=False, method="min").astype(int)
total_value = valid["value"].sum()
valid["hover"] = [
    f"<b>{s}</b><br>{spec['words'].capitalize()}: {fmt.by_kind(kind, v)}"
    + (f"<br>{v / total_value * 100:.1f}% of India" if additive else "")
    + f"<br>Rank {r} of {len(valid)}"
    for s, v, r in zip(valid["state"], valid["value"], valid["rank"])
]
ranked = valid.sort_values("value", ascending=(order == "Lowest first")).head(top_n)

# District table of the chosen state, or of all India
dt = metrics.district_table(tables, year, quarter, state_key)
dt["value"] = dt[key]
dt = dt[dt["value"].notna()]
dt["label"] = dt["district_name"] if state_key else dt["district_name"] + " (" + dt["state"] + ")"
ranked_d = dt.sort_values("value", ascending=(order == "Lowest first")).head(top_n)

# Project heading
st.markdown(
    '<div class="hero"><div>'
    '<div class="eyebrow">Fintech | Digital payments in India</div>'
    '<p class="hero-title">PhonePe Pulse</p>'
    '<div class="hero-sub">Data Visualization and Exploration: how India pays, state by state, quarter by quarter</div>'
    '</div><div class="chips"><span class="chip">2018 Q1 to 2022 Q4</span>'
    f'<span class="chip">{len(state_lookup)} states and union territories</span>'
    f'<span class="chip">{dt["district_name"].nunique() if not state_key else len(dt)} districts in view</span>'
    f'<span class="chip">Showing: {scope_name}, {period_text}</span></div></div>'
    '<div class="tricolor"></div>', unsafe_allow_html=True)

# One sentence that tells the main story of the chosen view
top_row = valid.sort_values("value", ascending=False).iloc[0]
story = (f"In {period_text}, <b>{top_row['state']}</b> had the highest {spec['words']} "
         f"at {fmt.by_kind(kind, top_row['value'])}")
if additive:
    story += f", which is {top_row['value'] / total_value * 100:.1f}% of India"
story += "."
india_now = metrics.scope_totals(tables, year, quarter, None, trans_type, brand)[key]
india_then = metrics.scope_totals(tables, compare_year, quarter, None, trans_type, brand)[key]
india_change = change(india_now, india_then)
if india_change is not None:
    story += (f" Across India, {spec['words']} changed by <b>{fmt.percent(india_change)}</b> "
              f"compared with {compare_text}.")
st.markdown(f'<div class="story">{story}</div>', unsafe_allow_html=True)

if brand and snapshot != (year, 4 if quarter is None else quarter):
    st.caption(f"Brand data ends in 2022 Q1, so user numbers show {snapshot[0]} Q{snapshot[1]}.")

# KPI cards with a small trend line of the last 20 quarters
tile_info = [
    ("Money moved", fmt.money(now["amount"]), change(now["amount"], then["amount"]), "amount"),
    ("Transactions", fmt.count(now["trans_counts"]), change(now["trans_counts"], then["trans_counts"]),
     "trans_counts"),
    ("Average payment", fmt.rupee(now["avg_value"]), change(now["avg_value"], then["avg_value"]), "avg_value"),
    ("Registered users", fmt.count(now["users"]), change(now["users"], then["users"]), "users"),
    ("Transactions per user", fmt.ratio(now["trans_per_user"]),
     change(now["trans_per_user"], then["trans_per_user"]), "trans_per_user"),
    ("Money per user", fmt.rupee(now["amount_per_user"]), change(now["amount_per_user"], then["amount_per_user"]),
     "amount_per_user"),
]
for column, (label, value_text, delta, column_name) in zip(st.columns(6), tile_info):
    column.markdown(kpi(label, value_text, delta, compare_text,
                        charts.sparkline_svg(qt[column_name].tolist())), unsafe_allow_html=True)

# The India map and the ranking. The map is kept compact so the box has no big empty areas.
MAP_HEIGHT = 540
section("India map", f"{metric_name} by state, {period_text}")
map_col, rank_col = st.columns([1.1, 1])
with map_col:
    note = ("Darker to brighter fill means a higher value. The white outline is the state you picked."
            if borders else "Bigger and brighter dot means a higher value. The white ring is the state you "
            "picked. Add data/geo/india_states.geojson to draw state borders.")
    st.markdown(f'<div class="stage-head">{metric_name}, {period_text}</div>'
                f'<div class="stage-note">{note}</div>', unsafe_allow_html=True)
    show(charts.india_map(valid, label_mode, state_label if state_key else None, borders=borders,
                          value_text=lambda v: fmt.by_kind(kind, v), height=MAP_HEIGHT))
with rank_col:
    title(f"{side} {top_n} states", f"{metric_name}, {period_text}")
    show(charts.ranked_bars(ranked, "state", "value", kind, divisor,
                            highlight=state_label if state_key else None,
                            height=max(MAP_HEIGHT - 70, 36 * len(ranked) + 40)))

tab_over, tab_growth, tab_pay, tab_geo, tab_users, tab_data = st.tabs([
    "Overview", "Growth and trends", "Payment types", "Geography and districts",
    "Users and devices", "Data and notes"])

with tab_over:
    section("Overview", f"{scope_name}, the main charts in one place")
    left, right = st.columns(2)
    with left:
        title("Money moved and registered users", f"{scope_name}, every quarter")
        show(charts.dual_axis(qt["period"], qt["amount"] / 1e7, qt["users"] / 1e5,
                              "Money moved (Rs crore)", "Registered users (lakh)"))
    with right:
        title("Year on year growth", f"{scope_name}")
        growth_frame = yt.iloc[1:]
        show(charts.grouped_bars(
            growth_frame["year"].astype(str),
            [("Money moved", metrics.growth_percent(yt["amount"]).iloc[1:], theme.BLUE),
             ("Transactions", metrics.growth_percent(yt["trans_counts"]).iloc[1:], theme.SAFFRON),
             ("Registered users", metrics.growth_percent(yt["users"]).iloc[1:], theme.TEAL)], y_suffix="%"))
    left, right = st.columns(2)
    with left:
        title("How the metric is shared between states", f"{metric_name}, {period_text}. Bigger box is higher")
        show(charts.treemap(valid, "state", "value", kind))
    with right:
        title(f"Top states, {period_text} against {compare_text}", "Money moved")
        top_money = state_df.sort_values("amount", ascending=False).head(8)
        then_money = then_df.set_index("states").loc[top_money["states"], "amount"].tolist()
        show(charts.compare_bars(top_money["state"].tolist(), top_money["amount"].tolist(), then_money,
                                 period_text, compare_text, "money", 1e7))
    left, mid, right = st.columns(3)
    mix = metrics.payment_mix(tables, year, quarter, state_key)
    with left:
        title("Payment types", f"Share of money moved, {scope_name}")
        show(charts.donut(mix["trans_type"], mix["amount"]))
    with mid:
        title(f"{side} {top_n} districts", f"{metric_name}, {scope_name}")
        show(charts.ranked_bars(ranked_d, "label", "value", kind, divisor, highlight=district,
                                height=max(320, 32 * len(ranked_d) + 40)))
    with right:
        brands_now, bsnap = metrics.brand_table(tables, year, quarter, state_key)
        title("Phone brands", f"Share of users, {bsnap[0]} Q{bsnap[1]}")
        show(charts.ranked_bars(brands_now.head(8), "brand", "share", "share", height=340))

with tab_growth:
    section("Growth and trends", "How fast the numbers move, and when")
    left, right = st.columns(2)
    with left:
        title(f"{metric_name} each quarter", f"{scope_name}, in {spec['unit']}")
        show(charts.area_line(qt["period"], qt[key], kind, y_title=spec["unit"], divisor=divisor))
    with right:
        if growth_mode == "Year on year":
            title("Year on year growth", f"{metric_name}, {scope_name}")
            g = metrics.growth_percent(yt[key])
            keep = g.notna()
            show(charts.percent_bars([str(y) for y in yt["year"][keep]], g[keep].tolist()))
        elif growth_mode == "Quarter on quarter":
            title("Quarter on quarter growth", f"{metric_name}, {scope_name}")
            g = metrics.growth_percent(qt[key])
            keep = g.notna()
            show(charts.percent_bars(qt["period"][keep].tolist(), g[keep].tolist()))
        else:
            title(f"Compound growth per year, {compare_year} and {year}",
                  f"{metric_name}, the {side.lower()} {top_n} states")
            sg = metrics.state_growth(tables, key, year, compare_year, quarter,
                                      trans_type, brand).dropna(subset=["cagr_pct"])
            sg = sg.sort_values("cagr_pct", ascending=(order == "Lowest first")).head(top_n)
            show(charts.percent_bars(sg["state"].tolist(), sg["cagr_pct"].tolist(), horizontal=True,
                                     height=max(330, 34 * len(sg) + 40)))

    first, last = yt.iloc[0], yt.iloc[-1]
    gap = int(last["year"] - first["year"])
    for column, (label, col) in zip(st.columns(3), [("Money moved", "amount"), ("Transactions", "trans_counts"),
                                                    ("Registered users", "users")]):
        value = metrics.cagr(first[col], last[col], gap)
        column.markdown(plain_kpi(f"{label}: compound growth per year", fmt.percent(value, signed=False),
                                  f"{int(first['year'])} to {int(last['year'])}, {scope_name}"),
                        unsafe_allow_html=True)

    left, right = st.columns(2)
    with left:
        title("Quarter on quarter growth", f"{metric_name}, {scope_name}")
        g = metrics.growth_percent(qt[key])
        keep = g.notna()
        show(charts.percent_bars(qt["period"][keep].tolist(), g[keep].tolist()))
    with right:
        title("Quarter pattern", f"{metric_name} by year and quarter, in {spec['unit']}")
        show(charts.season_heatmap(qt.pivot(index="year", columns="quarter", values=key), divisor))
    left, right = st.columns(2)
    with left:
        title("Five biggest states over time" if not state_key else "Share of India",
              "Money moved, Rs crore" if not state_key else f"{state_label} share of all money moved")
        if state_key:
            india_q = metrics.quarterly_table(tables, None, trans_type, brand)
            share = qt["amount"].values / india_q["amount"].values * 100
            show(charts.multi_line(qt["period"], [(f"{state_label} share", share, theme.SAFFRON)],
                                   y_suffix="%"))
        else:
            lines = []
            for i, state_id in enumerate(state_df.nlargest(5, "amount")["states"]):
                series = metrics.quarterly_table(tables, state_id, trans_type)
                name = state_df.loc[state_df["states"] == state_id, "state"].iloc[0]
                lines.append((name, series["amount"] / 1e7,
                              theme.CATEGORY_COLORS[i % len(theme.CATEGORY_COLORS)]))
            show(charts.multi_line(qt["period"], lines))
    with right:
        title("Year summary", scope_name)
        summary = yt.copy()
        summary["Money growth"] = metrics.growth_percent(summary["amount"]).map(fmt.percent)
        summary["Transaction growth"] = metrics.growth_percent(summary["trans_counts"]).map(fmt.percent)
        summary["Money moved"] = summary["amount"].map(fmt.money)
        summary["Transactions"] = summary["trans_counts"].map(fmt.count)
        summary["Registered users"] = summary["users"].map(fmt.count)
        summary["Year"] = summary["year"].astype(str)
        st.dataframe(summary[["Year", "Money moved", "Money growth", "Transactions",
                              "Transaction growth", "Registered users"]], hide_index=True)

with tab_pay:
    section("Payment types", "What people pay for. This tab always compares all payment types")
    trend = metrics.payment_trend(tables, state_key)
    pay_q = metrics.payment_quarterly(tables, state_key)
    left, right = st.columns(2)
    with left:
        title("Share of money moved", f"{scope_name}, {period_text}")
        show(charts.donut(mix["trans_type"], mix["amount"]))
    with right:
        title("Average payment size", "Rupees per transaction")
        show(charts.ranked_bars(mix.sort_values("avg_value", ascending=False),
                                "trans_type", "avg_value", "rupee"))
    left, right = st.columns(2)
    with left:
        title("Share of money moved by year", scope_name)
        show(charts.stacked_share(trend, "year", "trans_type", "amount_share"))
    with right:
        title("Share of transactions by year", scope_name)
        show(charts.stacked_share(trend, "year", "trans_type", "count_share"))
    left, right = st.columns(2)
    with left:
        title("Money moved by payment type", f"{scope_name}, every quarter, Rs crore")
        show(charts.stacked_area(pay_q, "period", "trans_type", "amount", divisor=1e7))
    with right:
        title("Transactions by payment type", f"{scope_name}, every quarter, lakh")
        show(charts.stacked_area(pay_q, "period", "trans_type", "trans_counts", divisor=1e5))

with tab_geo:
    section("Geography and districts", "Where inside India and inside a state the activity is")
    left, right = st.columns(2)
    with left:
        title(f"{side} {top_n} districts", f"{metric_name}, {scope_name}, {period_text}")
        show(charts.ranked_bars(ranked_d, "label", "value", kind, divisor, highlight=district,
                                height=max(320, 34 * len(ranked_d) + 40)))
        st.caption("District files do not split by payment type or phone brand.")
    with right:
        title("How a few states carry the money", "Bars are money moved, the line is the running share of India")
        show(charts.pareto(metrics.pareto_table(state_df, "amount"), "state", "amount", "money", 1e7))
    left, right = st.columns(2)
    with left:
        title("Users and money moved for every state", "Both axes use a log scale")
        scatter_df = state_df[(state_df["users"] > 0) & (state_df["amount"] > 0)]
        show(charts.state_scatter(scatter_df, state_label if state_key else None))
    with right:
        low = valid.sort_values("value").head(top_n)
        title(f"Lowest {top_n} states", f"{metric_name}, {period_text}")
        show(charts.ranked_bars(low, "state", "value", kind, divisor,
                                height=max(340, 32 * len(low) + 40)))

    top_trans, top_users, q_used = metrics.top_lists(tables, year, quarter, state_key, top_n)
    section("Top performers", f"Top districts from the two top files, {year} Q{q_used}")
    suffix_t = "" if state_key else " (" + top_trans["state"] + ")"
    suffix_u = "" if state_key else " (" + top_users["state"] + ")"
    top_trans = top_trans.assign(label=top_trans["district_name"] + suffix_t)
    top_users = top_users.assign(label=top_users["district_name"] + suffix_u)
    left, right = st.columns(2)
    with left:
        title("Top districts by money moved", scope_name)
        show(charts.ranked_bars(top_trans, "label", "amount", "money", 1e7,
                                height=max(320, 34 * len(top_trans) + 40)))
    with right:
        title("Top districts by registered users", scope_name)
        show(charts.ranked_bars(top_users, "label", "registered_user_counts", "count", 1e5,
                                height=max(320, 34 * len(top_users) + 40)))

    if state_key:
        section("State and district in focus", state_label)
        shares = dt.sort_values("amount", ascending=False).head(15)
        left, right = st.columns(2)
        with left:
            title("District share of the state", "Money moved")
            show(charts.treemap(dt[dt["amount"] > 0], "district_name", "amount", "money"))
        with right:
            if district:
                dq = metrics.district_quarterly(tables, state_key, district)
                title(f"{district}: money moved each quarter", "Rs crore")
                show(charts.area_line(dq["period"], dq["amount"], "money", theme.SAFFRON,
                                      y_title="Rs crore", divisor=1e7))
            else:
                rank_now = valid.loc[valid["state"] == state_label, "rank"]
                if len(rank_now):
                    st.caption(f"{state_label} ranks {int(rank_now.iloc[0])} of {len(valid)} states for "
                               f"{metric_name.lower()}. Pick a district in the control panel to open it.")
        if district:
            row = dt[dt["district_name"] == district]
            if len(row):
                r = row.iloc[0]
                state_amount = dt["amount"].sum()
                infos = [("Money moved", fmt.money(r["amount"])), ("Transactions", fmt.count(r["trans_counts"])),
                         ("Registered users", fmt.count(r["users"])),
                         ("Share of state money", fmt.percent(
                             r["amount"] / state_amount * 100 if state_amount else None, signed=False))]
                for column, (label, value_text) in zip(st.columns(4), infos):
                    column.markdown(plain_kpi(label, value_text, f"{district}, {state_label}"),
                                    unsafe_allow_html=True)

with tab_users:
    section("Users and devices", "Who uses the app, on which phones, and how often")
    st.caption("Phone brand data in the source files ends in 2022 Q1.")
    brands, bsnap = metrics.brand_table(tables, year, quarter, state_key)
    left, right = st.columns(2)
    with left:
        title("Phone brands by share of users", f"{scope_name}, {bsnap[0]} Q{bsnap[1]}")
        show(charts.ranked_bars(brands.head(top_n), "brand", "share", "share",
                                height=max(320, 34 * min(top_n, len(brands)) + 40)))
    with right:
        title("Brand share over time", scope_name)
        trend_brand = metrics.brand_trend(tables, state_key)
        show(charts.stacked_area(trend_brand, "period", "brand", "share", percent=True))
    left, right = st.columns(2)
    with left:
        title("Registered users each quarter", f"{scope_name}, in lakh users")
        show(charts.area_line(qt["period"], qt["users"], "count", theme.SAFFRON,
                              y_title="lakh users", divisor=1e5))
    with right:
        title("Transactions per registered user", f"{scope_name}, a simple measure of engagement")
        show(charts.area_line(qt["period"], qt["trans_per_user"], "ratio", y_title="transactions per user"))
    left, right = st.columns(2)
    with left:
        title("Engagement of states by year", "Each box is the spread of transactions per user across states")
        show(charts.box_by_year(metrics.engagement_spread(tables), "year", "trans_per_user"))
    with right:
        users_top = state_df.sort_values("users", ascending=False).head(top_n)
        title(f"Top {top_n} states by registered users", period_text)
        show(charts.ranked_bars(users_top, "state", "users", "count", 1e5,
                                highlight=state_label if state_key else None,
                                height=max(340, 32 * len(users_top) + 40)))

with tab_data:
    section("Data and notes", "Check the numbers behind the charts")
    table = state_df[["state", "amount", "trans_counts", "users", "avg_value",
                      "amount_per_user", "trans_per_user"]].copy()
    table = table.sort_values("amount", ascending=False).round(2)
    table.columns = ["State", "Amount (Rs)", "Transactions", "Registered users",
                     "Average payment (Rs)", "Amount per user (Rs)", "Transactions per user"]
    title("State table", f"{period_text}, after your payment type and brand choices")
    st.dataframe(table, hide_index=True)
    st.download_button("Download this table as csv", table.to_csv(index=False).encode("utf-8"),
                       file_name=f"pulse_states_{year}.csv", mime="text/csv")
    with st.expander("About the data and the units", expanded=True):
        st.markdown(
            "- Source: PhonePe Pulse files given with the project. 36 states and union territories, "
            "732 state and district pairs, 2018 Q1 to 2022 Q4.\n"
            "- Amounts are in rupees. 1 lakh is 1,00,000 and 1 crore is 1,00,00,000. L Cr means lakh crore.\n"
            "- Registered users is a running total, so a year shows its last quarter and is never added "
            "across quarters.\n"
            "- Money moved is the value of payments. It is not the revenue of PhonePe.\n"
            "- Transactions per user is used as a simple measure of engagement.\n"
            "- State borders come from the geojson file in data/geo. States missing in that file show only "
            "in the ranking.")
