# CHANGES

Changes made to `03_Code`. The research question, datasets and analysis are unchanged except
where stated (A3). Cell numbers are 0-based positions in the edited notebooks.

## Not run
PostgreSQL and MongoDB were **not reachable** in the environment where these edits were made, so
no notebook was run and no stored output was changed or added. These files are from the previous run
and will only reflect the changes after the notebooks are re-run 00 → 04:
- `outputs/team/fig_team_indexed_national.png` (new series colours)
- `outputs/team/dashboard_screenshot.png` (new layout and panels)
- `outputs/team/fig_dashboard_supply_vs_rent.html` and `fig_dashboard_main_finding_summary.html` (new files,
  created by the last cell of notebook 04)
- `rih02_county_halfyear`, `rih02_county_annual`, `team_county_year` and everything in notebook 04, if any
  county rows are flagged as outliers (see A3)

The dashboard code was checked for errors, and its layout checked in a browser, using **synthetic stand-in
tables** with 1, 3, 5 and 26 counties selected. Those test values were not saved anywhere.

## All five notebooks: "Settings and helpers" cell
Identical edit in `00_Setup.ipynb` (cell 5) and cell 2 of `01`, `02`, `03` and `04`. All five copies are
still identical.
- **A1:** comment `(2016 revision; verify against CSO RPPI notes)` replaced with
  `# County -> NUTS 3 region (2016 NUTS 3 revision; Louth is in the Mid-East)`.
- **A2:** the `USE_MONGOMOCK` branch was removed from `db.get_mongo()`. It now always returns
  `MongoClient(settings.MONGO_URI, serverSelectionTimeoutMS=5000)`.
- **A4.2:** the `style` class gained `PRICES, RENTS, COMPLETIONS = "#6a4ce2", "#e24d8b", "#d28e05"`
  (violet, magenta, gold). These colours are used only for the three team series and never for counties.
  As a set they pass a colour-vision-deficiency check (worst pair ΔE 14.6, deuteranopia). Gold is below
  3:1 contrast on white, so those marks always carry a direct label or a legend.

## A1: leftover notes and header lines
| Notebook | Cell | Change |
|---|---|---|
| 01 | 0 | `**Code:** written by Sahil (AI-assisted)` → `**Contributions:** [TEAM TO COMPLETE – …] (code AI-assisted)` |
| 02 | 0 | `**Code:**` and `**Exploration and interpretation:**` lines → the same single Contributions line |
| 02 | 27 | removed `*(Prathmesh: check these against the outputs …)*` |
| 03 | 0 | `**Code:**` and `**Exploration and interpretation:**` lines → the same single Contributions line |
| 03 | 24 | removed `*(Shivam: check these against the outputs …)*` |
| 04 | 0 | `**Code:**` line → the same single Contributions line |
| 04 | 19 | removed `*(Team: check these against the outputs …)*` |

The "AI-assisted" declaration is kept next to the new line as "(code AI-assisted)". Notebook 00 has
no header contributions line.

## A3: notebook 02, cell 15 (outlier exclusion)
- Before the filter, the cell now prints how many county-level, "All bedrooms", "All property types" rows
  are flagged as outliers, and lists them if there are any.
- `county_hy` now uses `& ~clean.is_outlier`, so it matches the section 3.3 text ("excluded from the
  analysis").
- `hoh_change_pct` and `yoy_change_pct` are now matched on the period (previous half-year and same
  half-year one year earlier) instead of the previous *row*. Without this, a dropped half-year would make
  the next change compare non-adjacent periods. With no gaps the result is identical to the old
  `pct_change()` (this was checked).
- Downstream: a county-year with an excluded half-year has `halves = 1` in `rih02_county_annual`, and
  notebook 04's join keeps only `halves = 2`. If the printed count is 0, nothing downstream changes. If it
  is not 0, re-check the findings text in notebook 02 section 6 and notebook 04 section 5 after re-running.

## A4 and team requests: notebook 04, dashboard
Team requests, on top of A4: show every selected county (not just 3), make the main finding easier
to understand, and add more chart types (bars, a donut, others).

- **Cell 9:** `fig_team_indexed_national.png` uses `style.PRICES / RENTS / COMPLETIONS`.
- **Cell 20 (section 6 intro):** describes the filters and the five layers of panels.
- **Cell 21 (new markdown):** dashboard design. Covers Shneiderman's "overview first, zoom and filter,
  details on demand", why each chart type was chosen, one colour meaning per series, no dual axes, and
  log scales for growth.
- **Cell 22 (data and helpers):**
  - Series colours come from `style`.
  - **No 3-county limit.** The first three counties get blue, orange and aqua (the slots that stay distinct
    for colour-blind readers). From the 4th county on, each county also gets its own dash and marker
    (`county_styles()`), so all 26 counties can be shown and each has a unique style.
  - Main-finding data comes from `team_county_year` with the same logic as section 4: supply multiple
    (2023–25 vs 2013–15 completions), rent growth 2015–25, 2015 rent, Spearman ρ and p, and the same OLS
    control regression as cell 18.
  - Counties are split into three groups of similar size by supply multiple (`pd.qcut`: built least, in
    between, built most).
  - `finding_sentences()` writes the plain-English summary from these numbers. Each sentence's wording
    depends on the computed values (for example, it only says "cheaper counties have been catching up" when
    the 2015-rent coefficient is negative and significant), so it can't contradict the data.
  - `finding_summary_figure()` draws two simple bar charts: rent growth and 2015 rent for the three groups.
  - `supply_rent_figure()` is the A4 scatter: all counties in grey, selected counties highlighted and
    labelled, log x-axis.
- **Cell 23 (layout),** from top to bottom:
  1. Filters (Counties with **All counties** / **Reset** buttons, Years, Price series).
  2. KPI cards.
  3. The existing 2×2 grid.
  4. **Main finding** (full width):
     - the question and the three-sentence summary;
     - which group each selected county is in;
     - a switch between *Simple summary* (bar charts) and *Every county as a dot* (the scatter, with Spearman
       ρ and p in the note);
     - a note that this panel uses fixed periods and ignores the Years slider.
  5. **Comparisons:**
     - rent growth ranked by county (horizontal bars, selected counties in their colour);
     - "Where were the new homes built?" (donut: Dublin / Mid-East / rest of Ireland, in shades of the
       completions colour);
     - house price growth by NUTS 3 region (bars in the prices colour).
  6. **Heatmap** of year-on-year rent change, county × year, using the team's diverging scale. Selected
     counties are in bold.
- **Cell 24 (callbacks):**
  - One callback handles the county buttons.
  - One drives the main-finding panel (view switch and selected counties).
  - The main callback drives the other eight figures and three KPIs from the Counties, Years and Price
    filters.
  - Completions are grouped bars for up to 3 counties and lines with the county styles for more.
  - With more than 3 counties, the legend moves to the side.
- **Cell 25:** `jupyter_height` raised from 1250 to 3300 to fit the new rows. Its stored output is the old
  inline display and will refresh on the next run.
- **Cell 26 (new):** saves `outputs/team/fig_dashboard_supply_vs_rent.html` (A4.4) and
  `outputs/team/fig_dashboard_main_finding_summary.html` with `fig.write_html`. plotly.js is embedded, so
  the files open offline.

## A5: README.md and requirements.txt
- **README:**
  - "How to run" step 1 says PostgreSQL is expected on port 5433, not the default 5432, and explains
    `PG_PORT` and the settings cell.
  - New "Order of execution" and "Tested with" sections (Python 3.14, PostgreSQL 19, MongoDB 9.0, from
    notebook 00's outputs).
  - The contents table mentions the HTML outputs.
  - The header sentence now refers to the Contributions line.
- **requirements.txt:**
  - The team's own Python environment was not available, so versions were not pinned from `pip freeze`.
    Minimums were set: `pandas>=2.2`, `matplotlib>=3.9` (`boxplot(tick_labels=…)`), `SQLAlchemy>=2.0` and
    `dash>=2.11` (`jupyter_mode`).
  - The other packages are listed unpinned. No mongomock.
