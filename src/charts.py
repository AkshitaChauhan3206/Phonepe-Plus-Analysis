"""All Plotly figures of the dashboard. Every function gets a dataframe and returns a figure."""

import numpy as np
import plotly.graph_objects as go

from . import formatting as fmt
from . import theme

# Dim amber to bright yellow, like city lights seen from space
GLOW_SCALE = [[0.0, "#5A3A00"], [0.45, "#F29A0E"], [1.0, "#FFF3C4"]]
LAND = "#16234A"
BORDER = "#7C94D6"


def style(fig, height=340, legend=False):
    """Common look for all normal charts."""
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=14, t=10, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=theme.FONT_STACK, color=theme.TEXT, size=13),
        showlegend=legend,
        legend=dict(orientation="h", y=-0.2, font=dict(color=theme.TEXT)),
        hoverlabel=dict(font_family=theme.FONT_STACK, bgcolor=theme.PANEL_2, font_color=theme.TEXT),
    )
    fig.update_xaxes(showgrid=False, linecolor=theme.LINE, zeroline=False,
                     tickfont=dict(color=theme.MUTED))
    fig.update_yaxes(gridcolor=theme.LINE, zeroline=False, tickfont=dict(color=theme.MUTED))
    return fig


def sparkline_svg(values, color=theme.SAFFRON, width=170, height=34):
    """Tiny line drawn as svg text, placed inside a KPI card."""
    values = [v for v in values if v == v]
    if len(values) < 2:
        return ""
    low, high = min(values), max(values)
    span = (high - low) or 1.0
    step = width / (len(values) - 1)
    points = " ".join(f"{i * step:.1f},{height - 3 - (v - low) / span * (height - 6):.1f}"
                      for i, v in enumerate(values))
    return (f'<svg width="100%" viewBox="0 0 {width} {height}" preserveAspectRatio="none">'
            f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="2"/></svg>')


def india_map(df, label_mode, focus_state, borders=None, value_text=None, height=600):
    """Map of India. df needs state, states, lat, lon, value and hover columns.
    With borders (from boundaries.load_states) the states are filled and outlined. Without them bubbles are drawn."""
    vmax = float(df["value"].max()) if len(df) else 0.0
    vmax = vmax if vmax > 0 else 1.0
    scaled = np.sqrt(df["value"].clip(lower=0) / vmax)

    if label_mode == "All states":
        names = df["state"]
    elif label_mode == "Top states only":
        top = df.nlargest(8, "value")["state"]
        names = df["state"].where(df["state"].isin(top), "")
    else:
        names = [""] * len(df)

    fig = go.Figure()
    if borders:
        ids, keys = borders["ids"], borders["keys"]
        by_key = {k: (v, h) for k, v, h in zip(df["states"], df["value"], df["hover"])}

        # Base layer: every region in a calm colour with a border line
        fig.add_trace(go.Choropleth(
            geojson=borders["geojson"], locations=ids, z=[0] * len(ids),
            colorscale=[[0, LAND], [1, LAND]], showscale=False,
            marker=dict(line=dict(color=BORDER, width=0.7)), hoverinfo="skip"))

        # Value layer: states filled by the chosen metric
        matched = [(i, k) for i, k in zip(ids, keys) if k in by_key]
        colors = [float(np.sqrt(max(by_key[k][0], 0) / vmax)) for _, k in matched]
        bar = None
        if value_text:
            bar = dict(thickness=10, len=0.55, x=0.97, outlinewidth=0, tickfont=dict(color=theme.MUTED, size=11),
                       tickvals=[0, 0.5, 1], ticktext=["0", value_text(vmax * 0.25), value_text(vmax)])
        fig.add_trace(go.Choropleth(
            geojson=borders["geojson"], locations=[i for i, _ in matched], z=colors, zmin=0, zmax=1,
            colorscale=GLOW_SCALE, showscale=bar is not None, colorbar=bar,
            text=[by_key[k][1] for _, k in matched], hovertemplate="%{text}<extra></extra>",
            marker=dict(line=dict(color=BORDER, width=0.7))))

        # White outline around the state picked in the sidebar
        if focus_state is not None:
            focus_key = df.loc[df["state"] == focus_state, "states"]
            focus_ids = [i for i, k in zip(ids, keys) if len(focus_key) and k == focus_key.iloc[0]]
            if focus_ids:
                fig.add_trace(go.Choropleth(
                    geojson=borders["geojson"], locations=focus_ids, z=[0] * len(focus_ids),
                    colorscale=[[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]], showscale=False,
                    marker=dict(line=dict(color="#FFFFFF", width=2.6)), hoverinfo="skip"))
        if label_mode != "No labels":
            fig.add_trace(go.Scattergeo(
                lon=df["lon"], lat=df["lat"], text=names, mode="text", hoverinfo="skip",
                textfont=dict(color="#FFFFFF", size=11, family=theme.FONT_STACK)))
        fig.update_geos(fitbounds="locations", visible=False, bgcolor=theme.NIGHT)
    else:
        sizes = 9 + 46 * scaled
        fig.add_trace(go.Scattergeo(
            lon=df["lon"], lat=df["lat"], text=names, hovertext=df["hover"], hoverinfo="text",
            mode="markers+text", textposition="top center",
            textfont=dict(color="#E7ECFA", size=11, family=theme.FONT_STACK),
            marker=dict(size=sizes, color=scaled, colorscale=GLOW_SCALE, cmin=0, cmax=1,
                        opacity=0.9, line=dict(width=0.6, color="rgba(255,255,255,0.55)"))))
        if focus_state is not None:
            row = df[df["state"] == focus_state]
            if len(row):
                ring_size = float(9 + 46 * scaled.loc[row.index[0]] + 16)
                fig.add_trace(go.Scattergeo(
                    lon=row["lon"], lat=row["lat"], hoverinfo="skip", mode="markers",
                    marker=dict(size=ring_size, color="rgba(0,0,0,0)",
                                line=dict(width=2.5, color="#FFFFFF"))))
        fig.update_geos(
            scope="asia", projection_type="mercator", lonaxis_range=[67, 98.5], lataxis_range=[6, 37.5],
            showland=True, landcolor=LAND, showocean=True, oceancolor=theme.NIGHT, showcountries=True,
            countrycolor=BORDER, showcoastlines=True, coastlinecolor=BORDER, showframe=False,
            bgcolor=theme.NIGHT, resolution=50)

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
        textfont=dict(color=theme.TEXT), cliponaxis=False, hoverinfo="skip"))
    style(fig, height or max(260, 30 * len(data) + 30))
    fig.update_yaxes(gridcolor="rgba(0,0,0,0)", tickfont=dict(color=theme.TEXT))
    fig.update_xaxes(visible=False)
    return fig


def compare_bars(labels, now_values, then_values, now_name, then_name, kind, divisor=1, height=None):
    """Two bars for every label: the chosen year and the year it is compared with."""
    fig = go.Figure()
    fig.add_trace(go.Bar(y=labels, x=np.array(then_values) / divisor, name=then_name, orientation="h",
                         marker_color=theme.SLATE, hovertext=[fmt.by_kind(kind, v) for v in then_values],
                         hoverinfo="text+y"))
    fig.add_trace(go.Bar(y=labels, x=np.array(now_values) / divisor, name=now_name, orientation="h",
                         marker_color=theme.SAFFRON, hovertext=[fmt.by_kind(kind, v) for v in now_values],
                         hoverinfo="text+y"))
    fig.update_layout(barmode="group")
    style(fig, height or max(300, 40 * len(labels) + 60), legend=True)
    fig.update_yaxes(autorange="reversed", gridcolor="rgba(0,0,0,0)", tickfont=dict(color=theme.TEXT))
    return fig


def percent_bars(labels, values, horizontal=False, height=330):
    """Growth bars. Green for growth, red for a fall."""
    colors = [theme.GREEN if (v is not None and v >= 0) else theme.RED for v in values]
    text = [fmt.percent(v) for v in values]
    if horizontal:
        fig = go.Figure(go.Bar(x=values, y=labels, orientation="h", marker_color=colors, text=text,
                               textposition="outside", textfont=dict(color=theme.TEXT),
                               cliponaxis=False, hoverinfo="skip"))
    else:
        fig = go.Figure(go.Bar(x=labels, y=values, marker_color=colors, text=text,
                               textposition="outside", textfont=dict(color=theme.TEXT, size=11),
                               cliponaxis=False, hoverinfo="skip"))
    style(fig, height)
    if horizontal:
        fig.update_xaxes(visible=False)
        fig.update_yaxes(autorange="reversed", gridcolor="rgba(0,0,0,0)", tickfont=dict(color=theme.TEXT))
    else:
        fig.update_yaxes(ticksuffix="%")
        fig.update_xaxes(tickangle=-45)
    return fig


def grouped_bars(x, series, height=330, y_suffix=""):
    """Bars side by side. series is a list of (name, values, color)."""
    fig = go.Figure()
    for name, values, color in series:
        fig.add_trace(go.Bar(x=x, y=values, name=name, marker_color=color))
    fig.update_layout(barmode="group")
    fig.update_yaxes(ticksuffix=y_suffix)
    return style(fig, height, legend=True)


def area_line(x, y, kind, color=theme.BLUE, height=330, y_title="", divisor=1):
    """One line with a soft fill. y holds the real values, divisor only scales the axis."""
    fill = {theme.BLUE: "rgba(91,140,255,0.16)", theme.SAFFRON: "rgba(255,176,46,0.16)"}.get(
        color, "rgba(46,196,201,0.16)")
    fig = go.Figure(go.Scatter(
        x=x, y=y / divisor, mode="lines", line=dict(color=color, width=3), fill="tozeroy", fillcolor=fill,
        hovertext=[fmt.by_kind(kind, v) if v == v else "n/a" for v in y], hoverinfo="text+x"))
    fig.update_yaxes(title_text=y_title)
    fig.update_xaxes(tickangle=-45, nticks=10)
    return style(fig, height)


def multi_line(x, series, height=330, y_suffix=""):
    """Several lines. series is a list of (name, values, color)."""
    fig = go.Figure()
    for name, values, color in series:
        fig.add_trace(go.Scatter(x=x, y=values, name=name, mode="lines", line=dict(color=color, width=3)))
    fig.update_yaxes(ticksuffix=y_suffix)
    fig.update_xaxes(tickangle=-45, nticks=10)
    return style(fig, height, legend=True)


def dual_axis(x, bar_values, line_values, bar_name, line_name, bar_color=theme.BLUE,
              line_color=theme.SAFFRON, line_suffix="", height=340):
    """Bars on the left axis and a line on the right axis."""
    fig = go.Figure()
    fig.add_trace(go.Bar(x=x, y=bar_values, name=bar_name, marker_color=bar_color, opacity=0.85))
    fig.add_trace(go.Scatter(x=x, y=line_values, name=line_name, yaxis="y2", mode="lines+markers",
                             line=dict(color=line_color, width=3)))
    fig.update_layout(yaxis2=dict(overlaying="y", side="right", showgrid=False, ticksuffix=line_suffix,
                                  tickfont=dict(color=theme.MUTED)))
    style(fig, height, legend=True)
    fig.update_xaxes(tickangle=-45, nticks=10)
    return fig


def season_heatmap(pivot, divisor, height=300):
    """Year by quarter grid. pivot has years as rows and quarters 1 to 4 as columns."""
    fig = go.Figure(go.Heatmap(
        z=(pivot.values / divisor), x=[f"Q{q}" for q in pivot.columns], y=[str(y) for y in pivot.index],
        colorscale=[[0, "#1A2A55"], [1, theme.SAFFRON]], texttemplate="%{z:,.0f}",
        textfont=dict(color="#FFFFFF"), showscale=False, hoverongaps=False))
    fig.update_yaxes(autorange="reversed", type="category")
    return style(fig, height)


def stacked_share(df, x_col, group_col, value_col, height=330):
    """Stacked bars that show the share of each group in every year."""
    fig = go.Figure()
    for i, group in enumerate(df[group_col].unique().tolist()):
        part = df[df[group_col] == group]
        fig.add_trace(go.Bar(x=part[x_col].astype(str), y=part[value_col], name=group,
                             marker_color=theme.CATEGORY_COLORS[i % len(theme.CATEGORY_COLORS)]))
    fig.update_layout(barmode="stack")
    fig.update_yaxes(ticksuffix="%", range=[0, 100])
    return style(fig, height, legend=True)


def stacked_area(df, x_col, group_col, value_col, percent=False, height=330, divisor=1):
    """Stacked area of groups over time. With percent the total is always 100."""
    fig = go.Figure()
    for i, group in enumerate(df[group_col].unique().tolist()):
        part = df[df[group_col] == group]
        fig.add_trace(go.Scatter(
            x=part[x_col], y=part[value_col] / divisor, name=group, mode="lines", stackgroup="one",
            line=dict(width=0.8, color=theme.BG),
            fillcolor=theme.CATEGORY_COLORS[i % len(theme.CATEGORY_COLORS)]))
    if percent:
        fig.update_yaxes(ticksuffix="%", range=[0, 100])
    fig.update_xaxes(tickangle=-45, nticks=9)
    return style(fig, height, legend=True)


def donut(labels, values, height=320):
    """Donut chart of shares."""
    fig = go.Figure(go.Pie(
        labels=labels, values=values, hole=0.62, sort=False, textinfo="percent",
        textfont=dict(color="#0A1226"),
        marker=dict(colors=theme.CATEGORY_COLORS[:len(labels)], line=dict(color=theme.PANEL, width=2))))
    return style(fig, height, legend=True)


def treemap(df, label_col, value_col, kind, height=420):
    """Rectangles sized by value. Good for seeing how a total is shared."""
    fig = go.Figure(go.Treemap(
        labels=df[label_col], parents=[""] * len(df), values=df[value_col],
        text=[fmt.by_kind(kind, v) for v in df[value_col]], textinfo="label+text+percent root",
        marker=dict(colors=df[value_col], colorscale=GLOW_SCALE, line=dict(color=theme.BG, width=2)),
        textfont=dict(family=theme.FONT_STACK, color="#0A1226"), hoverinfo="label+text+percent root"))
    return style(fig, height)


def pareto(df, label_col, value_col, kind, divisor, top=15, height=360):
    """Bars for the biggest states and a line for the running share of the total."""
    data = df.head(top)
    fig = go.Figure()
    fig.add_trace(go.Bar(x=data[label_col], y=data[value_col] / divisor, name="Value", marker_color=theme.BLUE,
                         hovertext=[fmt.by_kind(kind, v) for v in data[value_col]], hoverinfo="text+x"))
    fig.add_trace(go.Scatter(x=data[label_col], y=data["cumulative_share"], name="Running share of India",
                             yaxis="y2", mode="lines+markers", line=dict(color=theme.SAFFRON, width=3)))
    fig.update_layout(yaxis2=dict(overlaying="y", side="right", range=[0, 100], ticksuffix="%",
                                  showgrid=False, tickfont=dict(color=theme.MUTED)))
    style(fig, height, legend=True)
    fig.update_xaxes(tickangle=-45)
    return fig


def box_by_year(df, x_col, y_col, height=340):
    """Spread of a value across states for every year."""
    fig = go.Figure()
    for i, year in enumerate(sorted(df[x_col].unique())):
        part = df[df[x_col] == year]
        fig.add_trace(go.Box(y=part[y_col], name=str(year), marker_color=theme.SAFFRON,
                             line=dict(color=theme.SAFFRON), boxmean=True))
    return style(fig, height)


def state_scatter(df, focus_state, height=400):
    """Registered users against money moved for every state, on log axes."""
    colors = [theme.SAFFRON if s == focus_state else theme.BLUE for s in df["state"]]
    sizes = [18 if s == focus_state else 10 for s in df["state"]]
    fig = go.Figure(go.Scatter(
        x=df["users"] / 1e5, y=df["amount"] / 1e7, mode="markers",
        marker=dict(color=colors, size=sizes, opacity=0.9, line=dict(color=theme.BG, width=1)),
        hovertext=[f"<b>{s}</b><br>{fmt.count(u)} users<br>{fmt.money(a)}"
                   for s, u, a in zip(df["state"], df["users"], df["amount"])], hoverinfo="text"))
    fig.update_xaxes(type="log", title_text="Registered users (lakh)")
    fig.update_yaxes(type="log", title_text="Transaction amount (Rs crore)")
    return style(fig, height)
