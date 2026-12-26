# COVID-19 Global Pandemic & Socioeconomic Analysis

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8%2B-blue?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Pandas-Analytics-150458?logo=pandas&logoColor=white" alt="Pandas">
  <img src="https://img.shields.io/badge/SciPy-Statistics-8CAAE6?logo=scipy&logoColor=white" alt="SciPy">
  <img src="https://img.shields.io/badge/GitHub%20Pages-Live%20Dashboard-38bdf8?logo=github&logoColor=white" alt="Live Dashboard">
  <img src="https://img.shields.io/badge/License-MIT-green" alt="License">
</p>

<p align="center">
  <strong>End-to-end COVID-19 data analytics pipeline, visualizations, and interactive web dashboard</strong><br>
  Combining JHU CSSE global time-series data (Jan 2020 – Mar 2023) with World Bank socioeconomic indicators across 198 countries/territories.
</p>

<p align="center">
  <a href="https://veeramallaakhilandeshwari-1109.github.io/covid-19/"><strong>Launch Interactive Dashboard →</strong></a>
</p>

---

## Key Metrics Snapshot

| Metric | Value |
|--------|-------|
| **Analysis Window** | January 22, 2020 → March 9, 2023 (1,143 days) |
| **Global Confirmed Cases** | **676,569,428** |
| **Global Deaths** | **6,881,787** |
| **Global Case Fatality Rate** | **1.02%** |
| **Peak Weekly Daily Average** | **3,314,748** cases/day (week of Jan 23, 2022) |
| **Countries / Territories Analyzed** | **198** (184 joined with World Bank indicators) |

> **Data Note:** Johns Hopkins CSSE stopped tracking global recoveries on August 4, 2021 and ended global time-series updates on March 9, 2023. Active case values after August 2021 reflect cumulative confirmed minus deaths, and `Recovered per mln` is excluded from final-date correlations due to zero variance.

---

## Visual Highlights

### Global Pandemic Overview
![Global COVID-19 Overview](img/world_cases.png)

### Wave Intensity Heatmap — Top 25 Countries
![COVID-19 Wave Intensity Heatmap](img/covid_tiles.png)

### Continental Breakdown
![Continental COVID-19 Cases](img/continental_cases.png)

### Top 10 Countries (Confirmed, Deaths, Case Fatality Rate)
![Top 10 Countries](img/top_countries.png)

### Early Growth Trajectory (Days Since 100th Case)
![Growth Plot](img/growth_plot.png)

### Socioeconomic Correlation Matrix & Regression Plots
![Socioeconomic Correlation Matrix](img/socioeconomic_correlation.png)
![Socioeconomic Scatter Plots](img/socioeconomic_scatter.png)

### Key Socioeconomic Findings (n = 184 countries, >5,000 cases, excl. Yemen outlier)

| Indicator Pair | Pearson `r` | `R²` | `p`-value | Interpretation |
|----------------|-------------|------|-----------|----------------|
| **GDP per capita (PPP) vs. Cases / million** | **+0.69** | 0.47 | 6.3e-27 | Higher testing & reporting capacity and global connectivity in wealthier economies |
| **Rural population % vs. Cases / million** | **−0.48** | 0.23 | 5.3e-12 | Lower reported incidence in predominantly rural countries |
| **Healthcare exp. (% GDP) vs. Deaths / million** | **+0.34** | 0.12 | 2.1e-06 | Confounded by older populations and more complete death attribution |
| **Life expectancy vs. Mortality %** | **−0.33** | 0.11 | 6.5e-06 | Stronger healthcare systems correlate with lower case fatality rates |

*Note: Ecological correlations do not imply individual-level causality.*

---

## Interactive Web Dashboard

An interactive single-page dashboard powered by Chart.js is deployed via GitHub Pages in [`docs/`](docs/):

- **Global Trajectory:** Toggle between cumulative cases, cumulative deaths, and weekly daily average with linear/log scale
- **Continental Breakdown:** Time-series comparison and global share donut chart
- **Country Comparator:** Compare up to 6 countries simultaneously across confirmed, deaths, or daily average
- **Socioeconomic Explorer:** Interactive scatter plot with live Pearson `r`, `R²`, regression line, and color-coded correlation matrix
- **Searchable Leaderboard:** Sort and filter all countries (>5,000 cases) by continent and metric

---

## Improvements & Fixes Applied

Compared with the original upstream project, this repository fixes several pipeline and compatibility issues:

- **Direct HTTPS data ingestion (`data/download_data.py`):** Downloads JHU CSSE CSVs, country-continent mappings (with mirror fallback since Datahub URL returns 404), World Bank country codes (`world_bank_codes.csv`), and World Bank v2 API indicators — no `git` binary or `wbdata` needed.
- **Fixed per-million math bug (`features/make_world_bank.py`):** Corrected `(Confirmed / Population) / 10**6` → `(Confirmed / Population) * 10**6`.
- **Fixed mortality merge (`features/make_mortality.py`):** Switched from inner join (which truncated dates) to outer join sorted by date.
- **Python 3.14 & pandas 3.0 compatibility:** Replaced deprecated `fillna(method='bfill')`, `Styler.set_precision()`, and untyped `.corr()` calls; ensured output directories are created automatically.
- **Automated chart & dashboard generation (`scripts/generate_assets.py`):** Produces all 7 PNG figures in `img/` and compact JSON data in `docs/data/dashboard_data.json`.

---

## Project Structure

```text
covid-19/
├── data/
│   ├── download_data.py          # Automated JHU CSSE + World Bank data downloader
│   └── processed/                # Cleaned & engineered CSV datasets (13 files)
├── features/                     # Modular data processing pipeline
│   ├── make_all.py               # Master pipeline runner
│   ├── make_cases.py             # Confirmed, recovered, dead, active cases
│   ├── make_cases_daily_change.py
│   ├── make_cases_since_t0.py
│   ├── make_continents.py        # Continent & ISO-3 country code mapping
│   ├── make_coordinates.py
│   ├── make_country_stats.py
│   ├── make_country_to_continent.py
│   ├── make_mortality.py         # Full-timeline mortality rate (outer join)
│   ├── make_world_bank.py        # World Bank merge & per-million metrics
│   └── utils.py
├── visualizations/
│   └── covid_data_viz.py         # Reusable CovidDataViz class
├── notebooks/                    # Original exploratory Jupyter notebooks
├── scripts/
│   └── generate_assets.py        # Generates img/*.png & docs/data/dashboard_data.json
├── docs/                         # GitHub Pages interactive dashboard
│   ├── index.html
│   └── data/dashboard_data.json
├── img/                          # Publication-ready PNG charts
├── tests/
│   └── test.py                   # Unit tests verifying boat/cruise exclusion
├── requirements.txt
└── LICENSE
```

---

## How to Reproduce

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Download raw datasets (JHU CSSE + World Bank API v2)
python data/download_data.py

# 3. Run the feature engineering pipeline
python features/make_all.py

# 4. Run unit tests
python tests/test.py

# 5. Regenerate charts (img/) and dashboard JSON (docs/data/)
python scripts/generate_assets.py
```

To preview the dashboard locally:

```bash
cd docs
python -m http.server 8000
# Open http://localhost:8000
```

---

## Data Sources & Attribution

- **COVID-19 Time Series:** [CSSEGISandData/COVID-19](https://github.com/CSSEGISandData/COVID-19) (Johns Hopkins University CSSE)
- **Socioeconomic Indicators:** [World Bank Open Data API v2](https://data.worldbank.org/)
- **Project Inspiration & Base Code:** Adapted from [shsarv/Data-Analytics-Projects-in-python](https://github.com/shsarv/Data-Analytics-Projects-in-python) (`covid19-pandemic-analysis/`) under the MIT License. See [LICENSE](LICENSE).
