"""All Plotly figures of the dashboard. Every function gets a dataframe and returns a figure."""

import numpy as np
import plotly.graph_objects as go

from . import formatting as fmt
from . import theme

# Dim amber to bright yellow, like city lights seen from space
GLOW_SCALE = [[0.0, "#7A4A00"], [0.45, "#F29A0E"], [1.0, "#FFF3C4"]]


def style(fig, height=340, legend=False):
    """Common look for all normal charts."""
    fig.update_layout(
        height=height,
        margin=dict(l=8, r=8, t=8, b=8),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=theme.FONT_STACK, color=theme.INK, size=12),
        showlegend=legend,
        legend=dict(orientation="h", y=-0.18),
        hoverlabel=dict(font_family=theme.FONT_STACK),
    )
    fig.update_xaxes(showgrid=False, linecolor=theme.HAIR, zeroline=False)
    fig.update_yaxes(gridcolor=theme.HAIR, zeroline=False)
    return fig


def india_map(df, label_mode, focus_state, height=560):
    """Bubble map of India. Needs columns state, lat, lon, value, hover."""
    vmax = float(df["value"].max()) if len(df) else 0.0
    vmax = vmax if vmax > 0 else 1.0
    scaled = np.sqrt(df["value"].clip(lower=0) / vmax)
    sizes = 9 + 46 * scaled

    # Decide which states get a text label
    if label_mode == "All states":
        names = df["state"]
    elif label_mode == "Top states only":
        top = df.nlargest(8, "value")["state"]
        names = df["state"].where(df["state"].isin(top), "")
    else:
        names = [""] * len(df)

    fig = go.Figure()
    fig.add_trace(go.Scattergeo(
        lon=df["lon"], lat=df["lat"], text=names, hovertext=df["hover"], hoverinfo="text",
        mode="markers+text", textposition="top center",
        textfont=dict(color="#E7ECFA", size=11, family=theme.FONT_STACK),
        marker=dict(size=sizes, color=scaled, colorscale=GLOW_SCALE, cmin=0, cmax=1,
                    opacity=0.9, line=dict(width=0.6, color="rgba(255,255,255,0.55)")),
    ))

    # White ring around the state picked in the sidebar
    if focus_state is not None:
        row = df[df["state"] == focus_state]
        if len(row):
            ring_size = float(9 + 46 * scaled.loc[row.index[0]] + 16)
            fig.add_trace(go.Scattergeo(
                lon=row["lon"], lat=row["lat"], hoverinfo="skip", mode="markers",
                marker=dict(size=ring_size, color="rgba(0,0,0,0)",
                            line=dict(width=2.5, color="#FFFFFF")),
            ))

    fig.update_geos(
        scope="asia", projection_type="mercator",
        lonaxis_range=[67, 98.5], lataxis_range=[6, 37.5],
        showland=True, landcolor="#18274F", showocean=True, oceancolor=theme.NIGHT,
        showcountries=True, countrycolor="#34467F", showcoastlines=True,
        coastlinecolor="#3C5290", showframe=False, bgcolor=theme.NIGHT, resolution=50,
    )
    fig.update_layout(height=height, margin=dict(l=0, r=0, t=0, b=0), showlegend=False,
                      paper_bgcolor=theme.NIGHT, plot_bgcolor=theme.NIGHT)
    return fig


def ranked_bars(df, label_col, value_col, kind, divisor=1, highlight=None, height=None):
    """Horizontal bars with the biggest on top. df must already be in the order wanted."""
    data = df.iloc[::-1]
    colors = [theme.SAFFRON if label == highlight else theme.BLUE for label in data[label_col]]
    fig = go.Figure(go.Bar(
        x=data[value_col] / divisor, y=data[label_col], orientation="h", marker_color=colors,
        text=[fmt.by_kind(kind, v) for v in data[value_col]], textposition="outside",
        cliponaxis=False, hoverinfo="skip",
    ))
    style(fig, height or max(260, 30 * len(data) + 30))
    fig.update_yaxes(gridcolor="rgba(0,0,0,0)")
    fig.update_xaxes(visible=False)
    return fig


def percent_bars(labels, values, horizontal=False, height=330):
    """Growth bars. Green for growth, red for a fall."""
    colors = [theme.GREEN if (v is not None and v >= 0) else theme.RED for v in values]
    text = [fmt.percent(v) for v in values]
    if horizontal:
        fig = go.Figure(go.Bar(x=values, y=labels, orientation="h", marker_color=colors,
                               text=text, textposition="outside", cliponaxis=False,
                               hoverinfo="skip"))
    else:
        fig = go.Figure(go.Bar(x=labels, y=values, marker_color=colors, text=text,
                               textposition="outside", cliponaxis=False, hoverinfo="skip"))
    style(fig, height)
    if horizontal:
        fig.update_xaxes(visible=False)
        fig.update_yaxes(autorange="reversed", gridcolor="rgba(0,0,0,0)")
    else:
        fig.update_yaxes(ticksuffix="%")
    return fig


def area_line(x, y, kind, color=theme.BLUE, height=330, y_title="", divisor=1):
    """One line with a soft fill below it. y holds the real values, divisor only scales the axis."""
    fig = go.Figure(go.Scatter(
        x=x, y=y / divisor, mode="lines", line=dict(color=color, width=3), fill="tozeroy",
        fillcolor="rgba(47,91,234,0.10)" if color == theme.BLUE else "rgba(242,154,14,0.12)",
        hovertext=[fmt.by_kind(kind, v) if v == v else "n/a" for v in y], hoverinfo="text+x",
    ))
    fig.update_yaxes(title_text=y_title)
    fig.update_xaxes(tickangle=-45, nticks=10)
    return style(fig, height)


def multi_line(x, series, height=330, y_suffix=""):
    """Several lines. series is a list of (name, values, color)."""
    fig = go.Figure()
    for name, values, color in series:
        fig.add_trace(go.Scatter(x=x, y=values, name=name, mode="lines",
                                 line=dict(color=color, width=3)))
    fig.update_yaxes(ticksuffix=y_suffix)
    fig.update_xaxes(tickangle=-45, nticks=10)
    return style(fig, height, legend=True)


def season_heatmap(pivot, divisor, height=300):
    """Year by quarter grid. pivot has years as rows and quarters 1 to 4 as columns."""
    fig = go.Figure(go.Heatmap(
        z=(pivot.values / divisor), x=[f"Q{q}" for q in pivot.columns],
        y=[str(y) for y in pivot.index], colorscale=[[0, "#FFF3D6"], [1, theme.SAFFRON]],
        texttemplate="%{z:,.0f}", showscale=False, hoverongaps=False,
    ))
    fig.update_yaxes(autorange="reversed", type="category")
    return style(fig, height)


def stacked_share(df, x_col, group_col, value_col, height=330):
    """Stacked bars that show the share of each group in every year."""
    fig = go.Figure()
    groups = df[group_col].unique().tolist()
    for i, group in enumerate(groups):
        part = df[df[group_col] == group]
        fig.add_trace(go.Bar(x=part[x_col].astype(str), y=part[value_col], name=group,
                             marker_color=theme.CATEGORY_COLORS[i % len(theme.CATEGORY_COLORS)]))
    fig.update_layout(barmode="stack")
    fig.update_yaxes(ticksuffix="%", range=[0, 100])
    return style(fig, height, legend=True)


def donut(labels, values, height=320):
    """Donut chart of shares."""
    fig = go.Figure(go.Pie(
        labels=labels, values=values, hole=0.62, sort=False, textinfo="percent",
        marker=dict(colors=theme.CATEGORY_COLORS[:len(labels)],
                    line=dict(color="#FFFFFF", width=2)),
    ))
    return style(fig, height, legend=True)


def share_area(df, height=330):
    """Stacked area of brand share by quarter. df has period, brand, share."""
    fig = go.Figure()
    for i, brand in enumerate(df["brand"].unique()):
        part = df[df["brand"] == brand]
        fig.add_trace(go.Scatter(
            x=part["period"], y=part["share"], name=brand, mode="lines", stackgroup="one",
            line=dict(width=0.8, color="#FFFFFF"),
            fillcolor=theme.CATEGORY_COLORS[i % len(theme.CATEGORY_COLORS)],
        ))
    fig.update_yaxes(ticksuffix="%", range=[0, 100])
    fig.update_xaxes(tickangle=-45, nticks=9)
    return style(fig, height, legend=True)


def state_scatter(df, focus_state, height=380):
    """Registered users against money moved for every state, on log axes."""
    colors = [theme.SAFFRON if s == focus_state else theme.BLUE for s in df["state"]]
    sizes = [16 if s == focus_state else 9 for s in df["state"]]
    fig = go.Figure(go.Scatter(
        x=df["users"] / 1e5, y=df["amount"] / 1e7, mode="markers",
        marker=dict(color=colors, size=sizes, opacity=0.85),
        hovertext=[f"<b>{s}</b><br>{fmt.count(u)} users<br>{fmt.money(a)}"
                   for s, u, a in zip(df["state"], df["users"], df["amount"])],
        hoverinfo="text",
    ))
    fig.update_xaxes(type="log", title_text="Registered users (lakh)")
    fig.update_yaxes(type="log", title_text="Transaction amount (Rs crore)")
    return style(fig, height)
