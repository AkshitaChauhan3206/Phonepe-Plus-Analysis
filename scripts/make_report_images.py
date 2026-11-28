"""Step 3 of the project: draw every picture used in the report with matplotlib."""

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import matplotlib.patheffects as effects
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyBboxPatch

from src import boundaries, insights, metrics, settings
from src.data_loader import load_tables

# Colours that match the dashboard
INK, BLUE, SAFFRON, GREEN, RED, TEAL, BERRY, GREY = (
    "#0F1B3D", "#2F5BEA", "#F29A0E", "#1B9E6B", "#D64550", "#14A3A8", "#B5446E", "#8A94AD")
PALETTE = [BLUE, SAFFRON, TEAL, BERRY, GREY, GREEN]

# Dim amber to bright yellow, the same glow used on the dashboard map
GLOW = LinearSegmentedColormap.from_list("glow", ["#7A4A00", "#F29A0E", "#FFF3C4"])

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": "#B8C0D6",
    "axes.spines.top": False, "axes.spines.right": False, "axes.titleweight": "bold",
    "axes.titlesize": 12, "figure.dpi": 150, "axes.grid": True, "grid.color": "#E4E8F2",
    "axes.axisbelow": True,
})


def save(fig, name):
    """Save a figure into the report images folder."""
    settings.IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(settings.IMAGE_DIR / name, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("saved", name)


def box(ax, x, y, w, h, text, color, text_color="white", size=9):
    """Draw a rounded box with centred text."""
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.015",
                                facecolor=color, edgecolor="none"))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", color=text_color,
            fontsize=size, wrap=True)


def fig_workflow():
    """Picture of the steps of the project."""
    fig, ax = plt.subplots(figsize=(9, 2.4))
    ax.axis("off")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    steps = ["6 csv files", "Load and\nclean", "Check and\nmerge", "Calculate\nKPIs and growth",
             "Streamlit\ndashboard", "Insights\nand report"]
    colors = [GREY, BLUE, BLUE, TEAL, SAFFRON, GREEN]
    width = 0.135
    for i, (text, color) in enumerate(zip(steps, colors)):
        x = 0.01 + i * 0.165
        box(ax, x, 0.25, width, 0.5, text, color, size=9)
        if i < len(steps) - 1:
            ax.annotate("", xy=(x + 0.165 - 0.005, 0.5), xytext=(x + width + 0.005, 0.5),
                        arrowprops=dict(arrowstyle="->", color=INK, lw=1.5))
    save(fig, "fig01_workflow.png")


def fig_data_map(tables):
    """Picture that shows how the six files are used."""
    fig, ax = plt.subplots(figsize=(9, 4.4))
    ax.axis("off")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    rows = {name: len(df) for name, df in tables.items()}

    def file_box(x, y, name, note, color):
        box(ax, x, y, 0.28, 0.2, f"{name}\n{rows[name]:,} rows\n{note}", color, size=8)

    file_box(0.02, 0.75, "aggregated_transaction", "state and payment type", BLUE)
    file_box(0.02, 0.42, "map_transaction", "district", BLUE)
    file_box(0.02, 0.09, "top_transaction", "top districts", BLUE)
    file_box(0.70, 0.75, "map_user", "district", TEAL)
    file_box(0.70, 0.42, "aggregated_user", "state and phone brand", TEAL)
    file_box(0.70, 0.09, "top_user", "top districts", TEAL)

    box(ax, 0.37, 0.72, 0.26, 0.24, "State master table\nstate, year, quarter\n720 rows", SAFFRON, INK, 9)
    box(ax, 0.37, 0.39, 0.26, 0.24, "District master table\ndistrict, year, quarter\n14,636 rows", SAFFRON, INK, 9)
    box(ax, 0.37, 0.06, 0.26, 0.24, "Read directly\ntop lists and\nphone brand charts", GREY, "white", 9)

    arrow = dict(arrowstyle="->", color=INK, lw=1.2)
    ax.annotate("", xy=(0.37, 0.85), xytext=(0.30, 0.85), arrowprops=arrow)
    ax.annotate("", xy=(0.37, 0.51), xytext=(0.30, 0.52), arrowprops=arrow)
    ax.annotate("", xy=(0.37, 0.18), xytext=(0.30, 0.19), arrowprops=arrow)
    ax.annotate("", xy=(0.63, 0.85), xytext=(0.70, 0.85), arrowprops=arrow)
    ax.annotate("", xy=(0.63, 0.55), xytext=(0.70, 0.78), arrowprops=arrow)
    ax.annotate("", xy=(0.63, 0.24), xytext=(0.70, 0.45), arrowprops=arrow)
    ax.annotate("", xy=(0.63, 0.15), xytext=(0.70, 0.18), arrowprops=arrow)
    save(fig, "fig02_data_files.png")


def fig_layout():
    """Wireframe of the dashboard page."""
    fig, ax = plt.subplots(figsize=(9, 5.6))
    ax.axis("off")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    box(ax, 0.0, 0.0, 0.18, 1.0, "Control panel\n\n12 dropdowns\n\nYear\nQuarter\nMetric\nState\nPayment type\n"
        "Mobile brand\nDistrict\nCompare year\nShow top\nRanking order\nGrowth view\nMap labels", INK, size=8)
    box(ax, 0.2, 0.9, 0.8, 0.1, "Title and one line story that changes with the dropdowns", GREY, size=9)
    labels = ["Money moved", "Transactions", "Average\npayment", "Registered\nusers", "Transactions\nper user"]
    for i, label in enumerate(labels):
        box(ax, 0.2 + i * 0.1625, 0.76, 0.1525, 0.12, label + "\n+ change", "#DCE2EF", INK, 7.5)
    box(ax, 0.2, 0.25, 0.52, 0.49, "Night map of India\nglowing bubbles for each state\nbigger and brighter is higher",
        "#0A1228", size=10)
    box(ax, 0.74, 0.25, 0.26, 0.49, "Top states\nranking bars", "#DCE2EF", INK, 10)
    box(ax, 0.2, 0.0, 0.8, 0.23, "Six tabs\nGrowth and trends | Payment types | States and districts\n"
        "Top performers | Phones and users | Data and notes", SAFFRON, INK, 8.5)
    save(fig, "fig03_dashboard_layout.png")


def fig_national(story):
    """Money moved in every quarter."""
    qt = story["quarterly"]
    fig, ax = plt.subplots(figsize=(8, 3.8))
    ax.plot(qt["period"], qt["amount"] / 1e12, color=BLUE, lw=2.5, marker="o", ms=4)
    ax.fill_between(range(len(qt)), qt["amount"] / 1e12, color=BLUE, alpha=0.08)
    dip = qt.index[qt["period"] == "2020 Q2"][0]
    ax.annotate("Only fall:\n2020 Q2 (lockdown)", xy=(dip, qt["amount"][dip] / 1e12),
                xytext=(dip - 4.5, 11), arrowprops=dict(arrowstyle="->", color=RED), color=RED)
    ax.set_xticks(range(0, len(qt), 2))
    ax.set_xticklabels(qt["period"][::2], rotation=45, ha="right")
    ax.set_ylabel("Money moved (₹ lakh crore)")
    ax.set_title("Money moved on PhonePe, every quarter")
    save(fig, "fig04_national_growth.png")


def fig_yoy(story):
    """Year on year growth of money, transactions and users."""
    yt = story["yearly"].iloc[1:]
    x = np.arange(len(yt))
    fig, ax = plt.subplots(figsize=(8, 3.8))
    for i, (col, label, color) in enumerate([("amount_yoy", "Money moved", BLUE),
                                             ("count_yoy", "Transactions", SAFFRON),
                                             ("user_yoy", "Registered users", TEAL)]):
        bars = ax.bar(x + (i - 1) * 0.26, yt[col], 0.26, label=label, color=color)
        ax.bar_label(bars, labels=[f"{v:.0f}%" for v in yt[col]], fontsize=7, padding=2)
    ax.set_xticks(x)
    ax.set_xticklabels(yt["year"])
    ax.set_ylabel("Growth over last year (%)")
    ax.set_title("Year on year growth")
    ax.legend(frameon=False)
    save(fig, "fig05_yoy_growth.png")


def fig_payment(pay):
    """Share of each payment type in 2018 and 2022."""
    types = ["Peer-to-peer payments", "Merchant payments", "Recharge & bill payments",
             "Financial Services", "Others"]
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.8), sharey=True)
    for ax, col, title in [(axes[0], "amount_share", "Share of money moved"),
                           (axes[1], "count_share", "Share of transactions")]:
        bottom = np.zeros(2)
        for i, kind in enumerate(types):
            values = np.array([pay["first"].loc[kind, col], pay["last"].loc[kind, col]])
            ax.bar(["2018", "2022"], values, bottom=bottom, color=PALETTE[i], label=kind, width=0.55)
            for j, v in enumerate(values):
                if v > 5:
                    ax.text(j, bottom[j] + v / 2, f"{v:.0f}%", ha="center", va="center",
                            color="white", fontsize=9, fontweight="bold")
            bottom += values
        ax.set_title(title)
        ax.grid(False)
    axes[0].set_ylabel("Share (%)")
    axes[1].legend(frameon=False, fontsize=7, loc="center left", bbox_to_anchor=(1, 0.5))
    save(fig, "fig06_payment_types.png")


def fig_avg_payment(story, pay):
    """Average payment size and the share of merchant payments by year."""
    yt = story["yearly"]
    merchant = pay["trend"][pay["trend"]["trans_type"] == "Merchant payments"]
    fig, ax = plt.subplots(figsize=(8, 3.6))
    ax.plot(yt["year"], yt["avg_value"], color=BLUE, lw=2.5, marker="o", label="Average payment (₹)")
    ax.set_ylabel("Average payment (₹)")
    ax2 = ax.twinx()
    ax2.plot(merchant["year"], merchant["count_share"], color=SAFFRON, lw=2.5, marker="s",
             label="Merchant share of transactions (%)")
    ax2.set_ylabel("Merchant share of transactions (%)")
    ax2.grid(False)
    ax2.spines["right"].set_visible(True)
    ax.set_xticks(yt["year"])
    ax.set_title("Average payment size and merchant payments")
    lines = ax.get_lines() + ax2.get_lines()
    ax.legend(lines, [l.get_label() for l in lines], frameon=False, loc="upper center",
              bbox_to_anchor=(0.5, -0.12), ncol=2)
    save(fig, "fig07_average_payment.png")


def bubble_map(df, column, title, name, divisor, unit):
    """Map of India. With a border file the states are filled and outlined, otherwise bubbles are used."""
    fig, ax = plt.subplots(figsize=(6.6, 6.6))
    ax.set_facecolor("#0A1228")
    values = df[column]
    scaled = np.sqrt(values / values.max())
    states = boundaries.load_states()
    if states:
        by_key = dict(zip(df["states"], scaled))
        for feature, key in zip(states["geojson"]["features"], states["keys"]):
            color = GLOW(by_key[key]) if key in by_key else "#16234A"
            for ring in boundaries._rings_of(feature["geometry"]):
                xs, ys = zip(*[(point[0], point[1]) for point in ring])
                ax.fill(xs, ys, facecolor=color, edgecolor="#7C94D6", linewidth=0.5)
        ax.autoscale()
        ax.set_aspect(1.1)
        footer = "Darker to brighter fill means a higher value"
    else:
        order = np.argsort(-values.values)
        ax.scatter(df["lon"].values[order], df["lat"].values[order], s=(30 + 1500 * scaled).values[order],
                   c=scaled.values[order], cmap=GLOW, vmin=0, vmax=1, alpha=0.9, edgecolor="white",
                   linewidth=0.4, zorder=3)
        ax.set_xlim(67, 98.5)
        ax.set_ylim(6, 37.5)
        ax.set_aspect(1.1)
        footer = "Each bubble sits at the centre of its state"
    for _, row in df.nlargest(12, column).iterrows():
        label = ax.text(row["lon"], row["lat"], row["state"], color="white", fontsize=6.5, ha="center",
                        zorder=5)
        label.set_path_effects([effects.withStroke(linewidth=2.2, foreground="#0A1228")])
    ax.grid(False)
    ax.set_xticks([])
    ax.set_yticks([])
    for side in ax.spines.values():
        side.set_visible(False)
    ax.set_title(title, color=INK)
    fig.text(0.5, 0.06, footer, color="#6B7AA8", fontsize=7, ha="center")
    save(fig, name)


def fig_top_states(state):
    """Top ten states by money moved."""
    top = state["now"].head(10).iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    bars = ax.barh(top["state"], top["amount"] / 1e12, color=BLUE)
    ax.bar_label(bars, labels=[f"{s:.1f}%" for s in top["amount_share"]], padding=3, fontsize=8)
    ax.set_xlabel("Money moved in 2022 (₹ lakh crore)   label shows share of India")
    ax.set_title("Top 10 states by money moved, 2022")
    ax.grid(axis="y", visible=False)
    save(fig, "fig09_top_states.png")


def fig_concentration(state):
    """Share held by the five biggest states."""
    fig, ax = plt.subplots(figsize=(5.5, 3.4))
    bars = ax.bar(["2018", "2022"], [state["top5_first"], state["top5_now"]], color=[GREY, SAFFRON],
                  width=0.5)
    ax.bar_label(bars, labels=[f"{state['top5_first']:.1f}%", f"{state['top5_now']:.1f}%"])
    ax.set_ylim(0, 70)
    ax.set_ylabel("Share of all money moved (%)")
    ax.set_title("Share of the five biggest states")
    ax.grid(False)
    save(fig, "fig10_concentration.png")


def fig_pareto(state):
    """Money moved by state with the running share of India."""
    data = state["now"].head(15).reset_index(drop=True)
    running = data["amount_share"].cumsum()
    fig, ax = plt.subplots(figsize=(8.5, 4))
    ax.bar(data["state"], data["amount"] / 1e12, color=BLUE)
    ax.set_ylabel("Money moved in 2022 (₹ lakh crore)")
    ax.tick_params(axis="x", rotation=60)
    ax2 = ax.twinx()
    ax2.plot(data["state"], running, color=SAFFRON, marker="o", lw=2.5)
    ax2.axhline(80, color=GREY, lw=0.8, ls="--")
    ax2.set_ylim(0, 105)
    ax2.set_ylabel("Running share of India (%)")
    ax2.grid(False)
    ax2.spines["right"].set_visible(True)
    ax.set_title("A few states carry most of the money")
    save(fig, "fig18_pareto.png")


def fig_spread(tables):
    """Spread of transactions per user across states in each year."""
    data = metrics.engagement_spread(tables)
    years = sorted(data["year"].unique())
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    box_plot = ax.boxplot([data[data["year"] == y]["trans_per_user"] for y in years], tick_labels=years,
                          patch_artist=True, showmeans=True, widths=0.5)
    for patch in box_plot["boxes"]:
        patch.set(facecolor=SAFFRON, alpha=0.6, edgecolor=INK)
    ax.set_ylabel("Transactions per registered user")
    ax.set_title("Engagement of the 36 states in each year")
    save(fig, "fig19_engagement_spread.png")


def fig_growth_states(state):
    """Compound growth of the bigger states."""
    big = state["growth_big"]
    picks = pd.concat([big.head(7), big.tail(5)]).drop_duplicates("states").iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 4.4))
    colors = [GREEN if v >= 120 else BLUE for v in picks["cagr_pct"]]
    bars = ax.barh(picks["state"], picks["cagr_pct"], color=colors)
    ax.bar_label(bars, labels=[f"{v:.0f}%" for v in picks["cagr_pct"]], padding=3, fontsize=8)
    ax.set_xlabel("Compound growth per year, 2019 to 2022 (%)")
    ax.set_title("Growth of the bigger states (money moved)")
    ax.grid(axis="y", visible=False)
    save(fig, "fig11_state_growth.png")


def fig_engagement(story, users):
    """Transactions per user over time and by state."""
    qt = story["quarterly"]
    now = users["users_now"]
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.8), gridspec_kw={"width_ratios": [1.1, 1], "wspace": 0.55})
    axes[0].plot(qt["period"], qt["trans_per_user"], color=SAFFRON, lw=2.5)
    axes[0].set_xticks(range(0, len(qt), 3))
    axes[0].set_xticklabels(qt["period"][::3], rotation=45, ha="right")
    axes[0].set_ylabel("Transactions per registered user")
    axes[0].set_title("Engagement over time")
    pick = now.sort_values("trans_per_user", ascending=False)
    pick = pd.concat([pick.head(5), pick.tail(5)]).iloc[::-1]
    axes[1].barh(pick["state"], pick["trans_per_user"],
                 color=[GREY] * 5 + [SAFFRON] * 5)
    axes[1].set_title("Highest and lowest states, 2022 Q4")
    axes[1].grid(axis="y", visible=False)
    save(fig, "fig13_engagement.png")


def fig_brands(users):
    """Phone brand share in 2018 Q1 and 2022 Q1."""
    first = users["brands_first"].head(8).set_index("brand")["share"]
    last = users["brands_last"].set_index("brand")["share"]
    names = list(first.index)
    x = np.arange(len(names))
    fig, ax = plt.subplots(figsize=(8, 3.8))
    ax.bar(x - 0.2, first.values, 0.4, color=GREY, label="2018 Q1")
    ax.bar(x + 0.2, [last.get(n, 0) for n in names], 0.4, color=BLUE, label="2022 Q1")
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=20)
    ax.set_ylabel("Share of registered users (%)")
    ax.set_title("Phone brands of PhonePe users")
    ax.legend(frameon=False)
    save(fig, "fig14_brands.png")


def fig_districts(dist):
    """Top ten districts by money and by users."""
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2))
    money = dist["money"].iloc[::-1]
    axes[0].barh(money["district_name"], money["amount"] / 1e12, color=BLUE)
    axes[0].set_xlabel("Money moved in 2022 (₹ lakh crore)")
    axes[0].set_title("Top districts by money")
    users = dist["users"].iloc[::-1]
    axes[1].barh(users["district_name"], users["users"] / 1e5, color=TEAL)
    axes[1].set_xlabel("Registered users, 2022 Q4 (lakh)")
    axes[1].set_title("Top districts by users")
    for ax in axes:
        ax.grid(axis="y", visible=False)
    fig.tight_layout()
    save(fig, "fig15_districts.png")


def fig_scatter(tables):
    """Users against money moved for every state."""
    df = metrics.state_table(tables, 2022, 4)
    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    ax.scatter(df["users"] / 1e5, df["amount"] / 1e7, color=BLUE, s=35, alpha=0.8)
    labelled = pd.concat([df.nlargest(4, "amount"), df[df["states"] == "uttar-pradesh"]])
    offsets = [(-8, 8), (8, -12), (-10, -14), (8, 6), (8, -4)]
    for (_, row), offset in zip(labelled.drop_duplicates("states").iterrows(), offsets):
        ax.annotate(row["state"], (row["users"] / 1e5, row["amount"] / 1e7), fontsize=7.5,
                    xytext=offset, textcoords="offset points",
                    arrowprops=dict(arrowstyle="-", color=GREY, lw=0.6))
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Registered users, 2022 Q4 (lakh, log scale)")
    ax.set_ylabel("Money moved in 2022 Q4 (₹ crore, log scale)")
    ax.set_title("More users usually means more money, but not always")
    save(fig, "fig16_users_vs_money.png")


def fig_heatmap(story):
    """Money moved by year and quarter."""
    qt = story["quarterly"]
    pivot = qt.pivot(index="year", columns="quarter", values="amount") / 1e12
    fig, ax = plt.subplots(figsize=(6, 3.4))
    image = ax.imshow(pivot.values, cmap="YlOrBr", aspect="auto")
    ax.set_xticks(range(4))
    ax.set_xticklabels(["Q1", "Q2", "Q3", "Q4"])
    ax.set_yticks(range(len(pivot)))
    ax.set_yticklabels(pivot.index)
    for i in range(pivot.shape[0]):
        for j in range(pivot.shape[1]):
            ax.text(j, i, f"{pivot.values[i, j]:.1f}", ha="center", va="center", fontsize=8)
    ax.grid(False)
    fig.colorbar(image, label="₹ lakh crore")
    ax.set_title("Money moved by year and quarter")
    save(fig, "fig17_heatmap.png")


def main():
    tables = load_tables()
    story = insights.national_story(tables)
    pay = insights.payment_story(tables)
    state = insights.state_story(tables)
    users = insights.user_story(tables)
    dist = insights.district_story(tables)

    fig_data_map(tables)
    fig_national(story)
    fig_yoy(story)
    fig_payment(pay)
    fig_avg_payment(story, pay)
    bubble_map(state["now"], "amount", "Money moved in 2022 (bigger and brighter is more)",
               "fig08_map_money.png", 1e12, "lakh crore")
    fig_top_states(state)
    fig_pareto(state)
    fig_growth_states(state)
    bubble_map(users["users_now"], "users", "Registered users in 2022 Q4",
               "fig12_map_users.png", 1e5, "lakh")
    fig_engagement(story, users)
    fig_brands(users)
    fig_districts(dist)
    fig_scatter(tables)
    fig_heatmap(story)
    fig_spread(tables)


if __name__ == "__main__":
    main()
