# Irish housing dashboard, for hosting online (Vercel).
# Same code as notebook 04, section 6, but it reads CSV exports of the processed tables
# (made by export_data.py) instead of PostgreSQL.
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import statsmodels.formula.api as smf
from dash import Dash, Input, Output, ctx, dcc, html
from plotly.subplots import make_subplots
from scipy import stats

DATA = Path(__file__).parent / "data"


class settings:
    COUNTIES = ["Carlow", "Cavan", "Clare", "Cork", "Donegal", "Dublin", "Galway", "Kerry",
                "Kildare", "Kilkenny", "Laois", "Leitrim", "Limerick", "Longford", "Louth",
                "Mayo", "Meath", "Monaghan", "Offaly", "Roscommon", "Sligo", "Tipperary",
                "Waterford", "Westmeath", "Wexford", "Wicklow"]
    COUNTY_TO_REGION = {
        "Dublin": "Dublin",
        "Cavan": "Border", "Donegal": "Border", "Leitrim": "Border", "Monaghan": "Border", "Sligo": "Border",
        "Laois": "Midland", "Longford": "Midland", "Offaly": "Midland", "Westmeath": "Midland",
        "Galway": "West", "Mayo": "West", "Roscommon": "West",
        "Kildare": "Mid-East", "Louth": "Mid-East", "Meath": "Mid-East", "Wicklow": "Mid-East",
        "Clare": "Mid-West", "Limerick": "Mid-West", "Tipperary": "Mid-West",
        "Carlow": "South-East", "Kilkenny": "South-East", "Waterford": "South-East", "Wexford": "South-East",
        "Cork": "South-West", "Kerry": "South-West"}
    NUTS3_REGIONS = ["Border", "Midland", "West", "Mid-East", "Mid-West",
                     "South-East", "South-West", "Dublin"]


class style:
    BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
    PRICES, RENTS, COMPLETIONS = "#6a4ce2", "#e24d8b", "#d28e05"
    TEXT, MUTED, GRID = "#191919", "#666666", "#e5e5e5"
    DIVERGING = ["#c43c3d", "#f2f2f2", "#1f6fc4"]  # fall / no change / rise


# data
team = pd.read_csv(DATA / "team_county_year.csv")
for c in ["avg_rent_eur", "region_house_rppi"]:
    team[c] = team[c].astype(float)
prices = pd.read_csv(DATA / "hpm09_monthly.csv", parse_dates=["month_date"])
rent_hy = pd.read_csv(DATA / "rih02_county_halfyear.csv")
rent_hy["date"] = pd.to_datetime(rent_hy.year.astype(str) + rent_hy.half.map({1: "-04-01", 2: "-10-01"}))
comp_q = pd.read_csv(DATA / "ndq09_county_quarter.csv")

COUNTIES = sorted(team.county.unique())
YEARS = (int(team.year.min()), int(team.year.max()))
PRICE_SERIES = sorted(prices[["region", "property_type"]].drop_duplicates().itertuples(index=False))
SERIES_COLORS = {"Prices": style.PRICES, "Rents": style.RENTS, "Completions": style.COMPLETIONS}
# 3 county colours; from the 4th county, dash and marker change too
COUNTY_COLORS = [style.BLUE, style.ORANGE, style.AQUA]
COUNTY_DASHES = ["solid", "dash", "dot", "dashdot", "longdash", "longdashdot"]
COUNTY_SYMBOLS = ["circle", "square", "diamond", "triangle-up", "x", "cross",
                  "star", "hexagon", "triangle-down"]
DEFAULT_COUNTIES = ["Dublin", "Cork", "Galway"]
UNSELECTED = "#c9c9c9"
# darker = more building
BUILD_SHADES = ["#e9c06a", style.COMPLETIONS, "#8a5a00"]


def county_styles(counties):
    return {c: dict(color=COUNTY_COLORS[i % 3], dash=COUNTY_DASHES[(i // 3) % len(COUNTY_DASHES)],
                    symbol=COUNTY_SYMBOLS[(i // 3) % len(COUNTY_SYMBOLS)])
            for i, c in enumerate(counties)}


# main finding (same as section 4)
def _growth(df, col, a, b):
    return (df.loc[b, col] / df.loc[a, col] - 1) * 100


_rows = []
for county, d in team.groupby("county"):
    y = d.set_index("year")
    _rows.append({"county": county,
                  "rent_growth_%": _growth(y, "avg_rent_eur", 2015, 2025),
                  "rent_2015_eur": y.loc[2015, "avg_rent_eur"],
                  "supply_multiple": y.loc[2023:2025, "completions"].mean()
                                     / y.loc[2013:2015, "completions"].mean()})
supply_rent = pd.DataFrame(_rows).set_index("county")
SR_RHO, SR_P = stats.spearmanr(supply_rent.supply_multiple, supply_rent["rent_growth_%"])
_ols = smf.ols("Q('rent_growth_%') ~ np.log(supply_multiple) + np.log(rent_2015_eur)", data=supply_rent).fit()
SUPPLY_P = _ols.pvalues["np.log(supply_multiple)"]
START_COEF, START_P = _ols.params["np.log(rent_2015_eur)"], _ols.pvalues["np.log(rent_2015_eur)"]

# three groups by building growth
GROUPS = ["Built least", "In between", "Built most"]
supply_rent["group"] = pd.qcut(supply_rent.supply_multiple, 3, labels=GROUPS)
groups = (supply_rent.groupby("group", observed=True)
          .agg(rent_growth=("rent_growth_%", "mean"), rent_2015=("rent_2015_eur", "mean"),
               supply=("supply_multiple", "median"), n=("rent_growth_%", "size"))
          .reindex(GROUPS))


def finding_sentences():
    lo, hi = groups.loc["Built least"], groups.loc["Built most"]
    s1 = (f"In the third of counties where building grew most, rents rose {hi.rent_growth:.0f}% on average "
          f"from 2015 to 2025, compared with {lo.rent_growth:.0f}% in the third where building grew least.")
    if hi.rent_2015 > lo.rent_2015:
        s2 = (f"But the high-building counties already had higher rents in 2015 "
              f"(€{hi.rent_2015:,.0f} a month on average, against €{lo.rent_2015:,.0f}).")
    else:
        s2 = (f"The high-building counties did not start from higher rents: €{hi.rent_2015:,.0f} a month on "
              f"average in 2015, against €{lo.rent_2015:,.0f}.")
    if SUPPLY_P >= 0.05:
        s3 = ("Once the 2015 rent level is taken into account, building more shows no clear link with "
              f"rent growth (p = {SUPPLY_P:.2f})")
        s3 += (": cheaper counties have been catching up." if START_COEF < 0 and START_P < 0.05 else ".")
    else:
        s3 = ("Even after taking the 2015 rent level into account, building more is still linked with "
              f"slower rent growth (p = {SUPPLY_P:.3f}).")
    return [s1, s2, s3]


def finding_summary_figure():
    x = [f"{g}<br><sup>{int(r.n)} counties · building ×{r.supply:.1f}</sup>" for g, r in groups.iterrows()]
    fig = make_subplots(1, 2, horizontal_spacing=0.12,
                        subplot_titles=("Rent growth 2015–25 (%)", "Average rent in 2015 (€ per month)"))
    fig.add_trace(go.Bar(x=x, y=groups.rent_growth, marker_color=BUILD_SHADES,
                         text=[f"+{v:.0f}%" for v in groups.rent_growth], textposition="outside",
                         hovertemplate="%{x}<br>rent growth %{y:.0f}%<extra></extra>"), 1, 1)
    fig.add_trace(go.Bar(x=x, y=groups.rent_2015, marker_color=BUILD_SHADES,
                         text=[f"€{v:,.0f}" for v in groups.rent_2015], textposition="outside",
                         hovertemplate="%{x}<br>2015 rent €%{y:,.0f}<extra></extra>"), 1, 2)
    fig.update_traces(textfont=dict(color=style.TEXT, size=13), cliponaxis=False, width=0.6)
    fig.update_layout(**{**LAYOUT, "hovermode": "closest", "showlegend": False, "margin": dict(l=40, r=20, t=50, b=60)})
    fig.update_yaxes(showticklabels=False, showgrid=False, rangemode="tozero")
    fig.update_annotations(font=dict(size=13, color=style.TEXT))
    return fig


def supply_rent_figure(counties):
    sty = county_styles([c for c in counties if c in supply_rent.index])
    rest = supply_rent.drop(index=list(sty))
    fig = go.Figure(go.Scatter(
        x=rest.supply_multiple, y=rest["rent_growth_%"], mode="markers", name="Other counties",
        text=rest.index, marker=dict(size=9, color=UNSELECTED, line=dict(color="white", width=1)),
        hovertemplate="%{text}<br>building ×%{x:.1f}<br>rent %{y:+.0f}%<extra></extra>"))
    for c, s in sty.items():
        r = supply_rent.loc[c]
        fig.add_trace(go.Scatter(
            x=[r.supply_multiple], y=[r["rent_growth_%"]], mode="markers+text", name=c,
            text=[c], textposition="top center", textfont=dict(size=11, color=style.TEXT),
            marker=dict(size=12, color=s["color"], symbol=s["symbol"], line=dict(color="white", width=1.5)),
            hovertemplate=f"{c}<br>building ×%{{x:.1f}}<br>rent %{{y:+.0f}}%<extra></extra>"))
    fig.update_layout(**{**LAYOUT, "hovermode": "closest", "showlegend": False},
                      xaxis=dict(type="log", title="Building growth: 2023–25 vs 2013–15 completions (×, log scale)",
                                 tickvals=[0.5, 1, 2, 3, 5, 10, 20, 50],
                                 ticktext=["×0.5", "×1", "×2", "×3", "×5", "×10", "×20", "×50"]),
                      yaxis=dict(title="Rent growth 2015–25 (%)"))
    return fig


# layout helpers
LAYOUT = dict(template="plotly_white", margin=dict(l=50, r=20, t=40, b=40),
              font=dict(family="Arial", size=12, color=style.TEXT), hovermode="x unified",
              legend=dict(orientation="h", y=1.1, x=0))
LEGEND_SIDE = dict(orientation="v", x=1.02, y=1, font=dict(size=10))
# Dublin / Mid-East / rest, for the donut
AREA_OF = {c: "Dublin" if c == "Dublin" else
              "Mid-East (Kildare, Louth, Meath, Wicklow)" if settings.COUNTY_TO_REGION[c] == "Mid-East" else
              "Rest of Ireland" for c in settings.COUNTIES}
AREAS = ["Dublin", "Mid-East (Kildare, Louth, Meath, Wicklow)", "Rest of Ireland"]


def card(title, graph_id, note=None, height="340px", extra=None):
    return html.Div([html.H4(title, style={"margin": "0 0 4px 0", "fontSize": "15px"}),
                     html.P(note, id=f"{graph_id}_note",
                            style={"margin": 0, "color": style.MUTED, "fontSize": "12px"}) if note else None,
                     *(extra or []),
                     dcc.Graph(id=graph_id, config={"displaylogo": False}, style={"height": height})],
                    style={"background": "white", "padding": "12px", "borderRadius": "8px",
                           "boxShadow": "0 1px 3px rgba(0,0,0,.08)"})


def kpi(id_, label):
    return html.Div([html.Div(id=id_, style={"fontSize": "26px", "fontWeight": 600}),
                     html.Div(label, style={"color": style.MUTED, "fontSize": "12px"})],
                    style={"background": "white", "padding": "12px 16px", "borderRadius": "8px",
                           "boxShadow": "0 1px 3px rgba(0,0,0,.08)", "flex": 1})


# layout
BUTTON = {"fontSize": "12px", "padding": "2px 8px", "marginLeft": "6px", "cursor": "pointer",
          "border": f"1px solid {style.GRID}", "borderRadius": "4px", "background": "white"}
GRID2 = {"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "12px", "marginTop": "12px"}
app = Dash(__name__, title="Irish Housing Dashboard")
app.layout = html.Div(style={"fontFamily": "Arial", "background": "#f6f6f6", "padding": "20px",
                             "maxWidth": "1300px", "margin": "auto"}, children=[
    html.H2("Irish housing: prices, rents and new supply", style={"marginBottom": "2px"}),
    html.P("CSO HPM09 (property price index), RIH02 (RTB rents), NDQ09 (new dwelling completions)",
           style={"color": style.MUTED, "marginTop": 0}),

    # filters
    html.Div(style={"display": "flex", "gap": "16px", "alignItems": "end", "marginBottom": "14px"}, children=[
        html.Div([html.Div([html.Label("Counties", style={"fontSize": "12px"}),
                            html.Button("All counties", id="all_counties", n_clicks=0, style=BUTTON),
                            html.Button("Reset", id="reset_counties", n_clicks=0, style=BUTTON)],
                           style={"marginBottom": "2px"}),
                  dcc.Dropdown(COUNTIES, DEFAULT_COUNTIES, multi=True, id="counties",
                               maxHeight=300, optionHeight=28)],
                 style={"flex": 2}),
        html.Div([html.Label("Years", style={"fontSize": "12px"}),
                  dcc.RangeSlider(*YEARS, 1, value=[2015, YEARS[1]], id="years",
                                  marks={y: str(y) for y in range(YEARS[0], YEARS[1] + 1, 2)})],
                 style={"flex": 3}),
        html.Div([html.Label("Price index series", style={"fontSize": "12px"}),
                  dcc.Dropdown([{"label": f"{r} – {p}", "value": f"{r}|{p}"} for r, p in PRICE_SERIES],
                               "National|all residential properties", id="price_series", clearable=False)],
                 style={"flex": 2}),
    ]),

    # 1. overview
    html.Div(style={"display": "flex", "gap": "12px", "marginBottom": "12px"}, children=[
        kpi("kpi_comp", "new homes completed (selected counties, years)"),
        kpi("kpi_rent", "rent change over selected years (avg of selected counties)"),
        kpi("kpi_price", "price index change over selected years (selected series)"),
    ]),

    # 2. trends
    html.Div(style={**GRID2, "marginTop": 0}, children=[
        card("National trends, indexed to the first selected year", "g_index",
             "Same index base for all three, so there is no second axis (log scale)"),
        card("Average monthly rent by county (€)", "g_rent"),
        card("New dwellings completed per year", "g_comp",
             "Bars for up to 3 counties; lines with the same county styles for more"),
        card("Residential Property Price Index (2015 = 100)", "g_price"),
    ]),

    # 3. main finding
    html.Div(style={"marginTop": "12px", "background": "white", "padding": "16px", "borderRadius": "8px",
                    "boxShadow": "0 1px 3px rgba(0,0,0,.08)", "borderLeft": f"4px solid {style.COMPLETIONS}"},
             children=[
        html.H3("Main finding: did counties that built more see slower rent growth?",
                style={"margin": "0 0 8px 0", "fontSize": "17px"}),
        html.Ol([html.Li(s, style={"marginBottom": "4px"}) for s in finding_sentences()],
                style={"margin": "0 0 6px 0", "paddingLeft": "20px", "fontSize": "14px", "lineHeight": 1.45}),
        html.P(id="finding_counties", style={"margin": "0 0 8px 0", "fontSize": "13px", "color": style.TEXT}),
        dcc.RadioItems(id="finding_view", value="summary", inline=True,
                       options=[{"label": " Simple summary (3 groups of counties)", "value": "summary"},
                                {"label": " Every county as a dot", "value": "dots"}],
                       inputStyle={"marginLeft": "12px"}, style={"fontSize": "13px"}),
        html.P(id="finding_view_note", style={"margin": "4px 0 0 0", "color": style.MUTED, "fontSize": "12px"}),
        dcc.Graph(id="g_finding", config={"displaylogo": False}, style={"height": "380px"}),
    ]),

    # 4. comparisons
    html.Div(style=GRID2, children=[
        card("Rent growth by county over the selected years", "g_rank",
             "Counties ranked; selected counties in colour", height="640px"),
        html.Div(style={"display": "flex", "flexDirection": "column", "gap": "12px"}, children=[
            card("Where were the new homes built?", "g_donut",
                 "Share of completions in the selected years", height="270px"),
            card("House price growth by region over the selected years", "g_region",
                 "HPM09 houses, NUTS 3 regions, annual averages", height="270px"),
        ]),
    ]),

    # 5. heatmap
    html.Div(style={"marginTop": "12px"}, children=[
        card("Year-on-year rent change by county (%)", "g_heat",
             "Blue = rents rose, red = rents fell, grey = no change. Selected counties in bold.", height="640px"),
    ]),
    
])


# callbacks
@app.callback(Output("counties", "value"),
              Input("all_counties", "n_clicks"), Input("reset_counties", "n_clicks"),
              prevent_initial_call=True)
def set_counties(_all, _reset):
    return COUNTIES if ctx.triggered_id == "all_counties" else DEFAULT_COUNTIES


@app.callback(Output("g_finding", "figure"), Output("finding_view_note", "children"),
              Output("finding_counties", "children"),
              Input("finding_view", "value"), Input("counties", "value"))
def update_finding(view, counties):
    counties = [c for c in (counties or ["Dublin"]) if c in supply_rent.index]
    if len(counties) <= 6:
        where = "; ".join(f"{c}: {supply_rent.loc[c, 'group'].lower()}" for c in counties)
    else:
        n = supply_rent.loc[counties, "group"].value_counts()
        where = "; ".join(f"{int(n.get(g, 0))} {g.lower()}" for g in GROUPS)
    who = f"Your selected counties – {where}."
    if view == "summary":
        note = ("The 26 counties are split into three groups of similar size (9, 8, 9) by how much their yearly completions grew "
                "(2023–25 vs 2013–15). Darker = more building. Fixed periods: the Years slider does not apply.")
        return finding_summary_figure(), note, who
    note = (f"Each dot is one county (Spearman ρ = {SR_RHO:.2f}, p = {SR_P:.3f}). Further right = building grew more; "
            "higher = rents grew more. Fixed periods: the Years slider does not apply.")
    return supply_rent_figure(counties), note, who


@app.callback(
    Output("g_index", "figure"), Output("g_rent", "figure"), Output("g_comp", "figure"),
    Output("g_price", "figure"), Output("g_rank", "figure"), Output("g_donut", "figure"),
    Output("g_region", "figure"), Output("g_heat", "figure"),
    Output("kpi_comp", "children"), Output("kpi_rent", "children"), Output("kpi_price", "children"),
    Input("counties", "value"), Input("years", "value"), Input("price_series", "value"))
def update(counties, years, price_series):
    counties = counties or ["Dublin"]
    y0, y1 = years
    sty = county_styles(counties)
    many = len(counties) > 3
    county_legend = LEGEND_SIDE if many else LAYOUT["legend"]

    # 1. national index
    t = team[team.year.between(y0, y1)]
    nat_price = (prices[(prices.region == "National") & (prices.property_type == "all residential properties")]
                 .assign(year=lambda d: d.month_date.dt.year).groupby("year").rppi.mean())
    idx = pd.DataFrame({"Prices": nat_price, "Rents": t.groupby("year").avg_rent_eur.mean(),
                        "Completions": t.groupby("year").completions.sum()}).dropna()
    idx = idx / idx.iloc[0] * 100
    f1 = go.Figure([go.Scatter(x=idx.index, y=idx[c], name=c, mode="lines+markers",
                               line=dict(color=col, width=2), marker=dict(size=7),
                               hovertemplate="%{y:.0f}")
                    for c, col in SERIES_COLORS.items()])
    f1.update_layout(**LAYOUT, yaxis=dict(type="log", title=f"Index ({y0} = 100)"))

    # 2. rents
    r = rent_hy[rent_hy.county.isin(counties) & rent_hy.year.between(y0, y1)]
    f2 = go.Figure([go.Scatter(x=d.date, y=d.rent, name=c, mode="lines+markers" if many else "lines",
                               line=dict(color=sty[c]["color"], dash=sty[c]["dash"], width=2),
                               marker=dict(symbol=sty[c]["symbol"], size=6),
                               hovertemplate="€%{y:,.0f}")
                    for c in counties for d in [r[r.county == c]] if len(d)])
    f2.update_layout(**{**LAYOUT, "legend": county_legend}, yaxis_title="€ per month")

    # 3. completions (bars up to 3 counties, lines after that)
    cq = comp_q[comp_q.county.isin(counties) & comp_q.year.between(y0, y1)]
    cy = cq.groupby(["county", "year"]).completions.sum().reset_index()
    if many:
        f3 = go.Figure([go.Scatter(x=d.year, y=d.completions, name=c, mode="lines+markers",
                                   line=dict(color=sty[c]["color"], dash=sty[c]["dash"], width=2),
                                   marker=dict(symbol=sty[c]["symbol"], size=6),
                                   hovertemplate="%{y:,}")
                        for c in counties for d in [cy[cy.county == c]] if len(d)])
        f3.update_layout(**{**LAYOUT, "legend": county_legend}, yaxis_title="Dwellings")
    else:
        f3 = go.Figure([go.Bar(x=d.year, y=d.completions, name=c, marker_color=sty[c]["color"],
                               hovertemplate="%{y:,}")
                        for c in counties for d in [cy[cy.county == c]] if len(d)])
        f3.update_layout(**LAYOUT, barmode="group", bargap=0.25, bargroupgap=0.08,
                         yaxis_title="Dwellings")
        f3.update_layout(hovermode="closest")

    # 4. prices
    region, ptype = price_series.split("|")
    p = prices[(prices.region == region) & (prices.property_type == ptype)
               & prices.month_date.dt.year.between(y0, y1)]
    f4 = go.Figure(go.Scatter(x=p.month_date, y=p.rppi, mode="lines", name=f"{region} – {ptype}",
                              line=dict(color=style.PRICES, width=2), hovertemplate="%{y:.1f}"))
    f4.add_hline(y=100, line_dash="dash", line_color=style.MUTED)
    f4.update_layout(**LAYOUT, yaxis_title="RPPI", showlegend=False)

    # 5. rent growth by county
    ann = team[team.year.isin([y0, y1])].pivot(index="county", columns="year", values="avg_rent_eur")
    rank = ((ann[y1] / ann[y0] - 1) * 100).dropna().sort_values() if y1 > y0 else pd.Series(dtype=float)
    f5 = go.Figure(go.Bar(x=rank.values, y=rank.index, orientation="h",
                          marker_color=[sty[c]["color"] if c in sty else UNSELECTED for c in rank.index],
                          text=[f"{v:+.0f}%" for v in rank.values], textposition="outside", cliponaxis=False,
                          textfont=dict(color=style.TEXT, size=11),
                          hovertemplate="%{y}: %{x:+.1f}%<extra></extra>"))
    f5.update_layout(**{**LAYOUT, "hovermode": "closest", "showlegend": False},
                     xaxis=dict(title=f"Change in average rent, {y0} to {y1} (%)", showgrid=False),
                     yaxis=dict(tickfont=dict(size=11), automargin=True), bargap=0.25)
    f5.update_layout(margin=dict(l=10, r=50, t=10, b=40))

    # 6. where homes were built
    area = (comp_q[comp_q.year.between(y0, y1)].assign(area=lambda d: d.county.map(AREA_OF))
            .groupby("area").completions.sum().reindex(AREAS).fillna(0))
    f6 = go.Figure(go.Pie(labels=area.index, values=area.values, hole=0.58, sort=False, direction="clockwise",
                          marker=dict(colors=[BUILD_SHADES[2], BUILD_SHADES[1], BUILD_SHADES[0]],
                                      line=dict(color="white", width=2)),
                          texttemplate="%{percent:.0%}", textposition="outside", textfont=dict(size=13, color=style.TEXT),
                          hovertemplate="%{label}<br>%{value:,} homes (%{percent})<extra></extra>"))
    f6.update_layout(**{**LAYOUT, "hovermode": "closest", "margin": dict(l=10, r=10, t=10, b=10),
                        "legend": dict(orientation="v", x=1.0, y=0.5, font=dict(size=11))},
                     annotations=[dict(text=f"<b>{int(area.sum()):,}</b><br>homes<br>{y0}–{y1}",
                                       showarrow=False, font=dict(size=12, color=style.TEXT))])

    # 7. price growth by region
    reg = (prices[prices.region.isin(settings.NUTS3_REGIONS) & (prices.property_type == "houses")]
           .assign(year=lambda d: d.month_date.dt.year).groupby(["region", "year"]).rppi.mean().unstack())
    pg = ((reg[y1] / reg[y0] - 1) * 100).dropna().sort_values() if y1 > y0 and {y0, y1} <= set(reg.columns) \
        else pd.Series(dtype=float)
    f7 = go.Figure(go.Bar(x=pg.values, y=pg.index, orientation="h", marker_color=style.PRICES,
                          text=[f"{v:+.0f}%" for v in pg.values], textposition="outside", cliponaxis=False,
                          textfont=dict(color=style.TEXT, size=11),
                          hovertemplate="%{y}: %{x:+.1f}%<extra></extra>"))
    f7.update_layout(**{**LAYOUT, "hovermode": "closest", "showlegend": False},
                     xaxis=dict(title=f"Change in house price index, {y0} to {y1} (%)", showgrid=False),
                     yaxis=dict(automargin=True), bargap=0.3)
    f7.update_layout(margin=dict(l=10, r=50, t=10, b=40))

    # 8. heatmap
    full = team.pivot(index="county", columns="year", values="avg_rent_eur").sort_index()
    yoy = (full.pct_change(axis=1) * 100).loc[:, [y for y in full.columns if y0 < y <= y1 or (y == y0 == y1)]]
    yoy = yoy.iloc[::-1]
    lim = float(np.nanmax(np.abs(yoy.values))) if yoy.size and np.isfinite(yoy.values).any() else 1
    labels = [f"<b>{c}</b>" if c in sty else c for c in yoy.index]
    f8 = go.Figure(go.Heatmap(z=yoy.values, x=[str(y) for y in yoy.columns], y=labels,
                              colorscale=[[0, style.DIVERGING[0]], [0.5, style.DIVERGING[1]], [1, style.DIVERGING[2]]],
                              zmid=0, zmin=-lim, zmax=lim, xgap=2, ygap=2,
                              text=np.round(yoy.values).astype("float"), texttemplate="%{text:.0f}",
                              textfont=dict(size=9), colorbar=dict(title="%", thickness=12),
                              hovertemplate="%{y}, %{x}: %{z:+.1f}%<extra></extra>"))
    f8.update_layout(**{**LAYOUT, "hovermode": "closest", "margin": dict(l=10, r=10, t=10, b=30)},
                     xaxis=dict(showgrid=False, side="top"), yaxis=dict(showgrid=False, automargin=True))

    # KPIs
    kc = f"{int(cq.completions.sum()):,}"
    rr = r.groupby("county").apply(lambda d: d.sort_values("date").rent.iloc[[0, -1]].values, include_groups=False)
    kr = f"{(sum(v[1] for v in rr) / sum(v[0] for v in rr) - 1) * 100:+.0f}%" if len(rr) else "–"
    kp = f"{(p.rppi.iloc[-1] / p.rppi.iloc[0] - 1) * 100:+.0f}%" if len(p) else "–"
    return f1, f2, f3, f4, f5, f6, f7, f8, kc, kr, kp


# Vercel looks for a WSGI app called "app": that is the Flask server inside Dash
dash_app = app
app = dash_app.server

if __name__ == "__main__":
    dash_app.run(debug=True)
