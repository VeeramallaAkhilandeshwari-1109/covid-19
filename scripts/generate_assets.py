"""Generate publication-ready charts (img/) and interactive dashboard JSON (docs/data/)."""

import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import linregress

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(SCRIPT_DIR)
PROCESSED_DIR = os.path.join(ROOT_DIR, "data", "processed")
IMG_DIR = os.path.join(ROOT_DIR, "img")
DOCS_DATA_DIR = os.path.join(ROOT_DIR, "docs", "data")

os.makedirs(IMG_DIR, exist_ok=True)
os.makedirs(DOCS_DATA_DIR, exist_ok=True)

# Clean visual theme
plt.rcParams.update({
    "figure.facecolor": "#0f172a",
    "axes.facecolor": "#1e293b",
    "axes.edgecolor": "#334155",
    "axes.labelcolor": "#e2e8f0",
    "axes.titlecolor": "#f8fafc",
    "xtick.color": "#94a3b8",
    "ytick.color": "#94a3b8",
    "text.color": "#f8fafc",
    "grid.color": "#334155",
    "grid.alpha": 0.5,
    "legend.facecolor": "#1e293b",
    "legend.edgecolor": "#334155",
    "font.family": "DejaVu Sans",
})

PALETTE = {
    "confirmed": "#38bdf8",
    "recovered": "#34d399",
    "dead": "#f87171",
    "active": "#fbbf24",
    "accent": "#a78bfa",
    "muted": "#64748b",
}


def load_processed():
    data = {}
    files = {
        "confirmed": "confirmed_cases.csv",
        "daily": "confirmed_cases_daily_change.csv",
        "t0": "confirmed_cases_since_t0.csv",
        "recovered": "recovered_cases.csv",
        "dead": "dead_cases.csv",
        "active": "active_cases.csv",
        "mortality": "mortality_rate.csv",
        "continents": "continents.csv",
        "coords": "coordinates.csv",
        "c2c": "country_to_continent.csv",
        "stats": "country_stats.csv",
        "wb": "world_bank.csv",
    }
    for key, fname in files.items():
        path = os.path.join(PROCESSED_DIR, fname)
        df = pd.read_csv(path)
        if "Date" in df.columns:
            df["Date"] = pd.to_datetime(df["Date"])
            df = df.sort_values("Date").reset_index(drop=True)
        data[key] = df
    return data


def format_millions(val, _pos=None):
    if abs(val) >= 1e9:
        return f"{val / 1e9:.1f}B"
    if abs(val) >= 1e6:
        return f"{val / 1e6:.0f}M"
    if abs(val) >= 1e3:
        return f"{val / 1e3:.0f}K"
    return f"{val:.0f}"


def plot_world_cases(data):
    dates = data["confirmed"]["Date"]
    world_conf = data["confirmed"].drop(columns=["Date"]).sum(axis=1)
    world_dead = data["dead"].drop(columns=["Date"]).sum(axis=1)
    world_daily = data["daily"].drop(columns=["Date"]).sum(axis=1).clip(lower=0)
    world_ma7 = world_daily.rolling(7).mean()

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8), gridspec_kw={"height_ratios": [1.2, 1]})

    ax1.plot(dates, world_conf, color=PALETTE["confirmed"], linewidth=2.4, label="Confirmed Cases")
    ax1.fill_between(dates, 0, world_conf, color=PALETTE["confirmed"], alpha=0.12)
    ax1.set_title("Global Cumulative COVID-19 Confirmed Cases", fontsize=14, fontweight="bold", pad=12)
    ax1.set_ylabel("Cumulative Cases")
    ax1.yaxis.set_major_formatter(plt.FuncFormatter(format_millions))
    ax1.grid(True, linestyle="--")

    ax1_r = ax1.twinx()
    ax1_r.plot(dates, world_dead, color=PALETTE["dead"], linewidth=2.0, linestyle="--", label="Deaths (right axis)")
    ax1_r.set_ylabel("Cumulative Deaths", color=PALETTE["dead"])
    ax1_r.tick_params(axis="y", colors=PALETTE["dead"])
    ax1_r.yaxis.set_major_formatter(plt.FuncFormatter(format_millions))
    ax1_r.spines["right"].set_color(PALETTE["dead"])

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax1_r.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left", frameon=True)

    ax2.bar(dates, world_daily, color=PALETTE["confirmed"], alpha=0.35, width=1.0, label="Daily New Cases")
    ax2.plot(dates, world_ma7, color=PALETTE["active"], linewidth=2.0, label="7-Day Moving Average")
    ax2.set_title("Global Daily New Confirmed Cases", fontsize=13, fontweight="bold", pad=10)
    ax2.set_ylabel("Daily New Cases")
    ax2.yaxis.set_major_formatter(plt.FuncFormatter(format_millions))
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%b '%y"))
    ax2.xaxis.set_major_locator(mdates.MonthLocator(interval=4))
    ax2.grid(True, linestyle="--")
    ax2.legend(loc="upper left", frameon=True)

    fig.suptitle("JHU CSSE Global COVID-19 Pandemic Overview", fontsize=16, fontweight="bold", y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(os.path.join(IMG_DIR, "world_cases.png"), dpi=160)
    plt.close(fig)


def plot_continental_cases(data):
    c2c = data["c2c"]
    dates = data["confirmed"]["Date"]
    continents = sorted([c for c in c2c["Continent"].dropna().unique() if c != "Antarctica"])
    colors = ["#38bdf8", "#34d399", "#fbbf24", "#f87171", "#a78bfa", "#2dd4bf"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.5), gridspec_kw={"width_ratios": [1.5, 1]})
    totals = {}
    for idx, cont in enumerate(continents):
        members = [c for c in c2c.loc[c2c["Continent"] == cont, "Country"].unique() if c in data["confirmed"].columns]
        if not members:
            continue
        ts = data["confirmed"][members].sum(axis=1)
        totals[cont] = int(ts.iloc[-1])
        ax1.plot(dates, ts, linewidth=2.2, color=colors[idx % len(colors)], label=cont)

    ax1.set_title("Cumulative Confirmed Cases by Continent", fontsize=13, fontweight="bold", pad=10)
    ax1.set_ylabel("Cumulative Cases")
    ax1.yaxis.set_major_formatter(plt.FuncFormatter(format_millions))
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%b '%y"))
    ax1.xaxis.set_major_locator(mdates.MonthLocator(interval=6))
    ax1.grid(True, linestyle="--")
    ax1.legend(loc="upper left", frameon=True)

    sorted_totals = sorted(totals.items(), key=lambda x: x[1], reverse=False)
    labels = [x[0] for x in sorted_totals]
    vals = [x[1] for x in sorted_totals]
    bars = ax2.barh(labels, vals, color=[colors[continents.index(l) % len(colors)] for l in labels])
    ax2.set_title("Total Confirmed Cases (Latest)", fontsize=13, fontweight="bold", pad=10)
    ax2.xaxis.set_major_formatter(plt.FuncFormatter(format_millions))
    ax2.grid(True, axis="x", linestyle="--")
    for bar, v in zip(bars, vals):
        ax2.text(v * 1.01, bar.get_y() + bar.get_height() / 2, format_millions(v),
                 va="center", fontsize=9.5, color="#e2e8f0")
    ax2.set_xlim(0, max(vals) * 1.18)

    plt.tight_layout()
    fig.savefig(os.path.join(IMG_DIR, "continental_cases.png"), dpi=160)
    plt.close(fig)
    return totals


def plot_top_countries(data):
    stats = data["stats"].copy()
    stats = stats[stats["Confirmed"] > 5000]

    fig, axes = plt.subplots(1, 3, figsize=(17, 6))
    specs = [
        ("Confirmed", "Top 10 Countries: Confirmed Cases", PALETTE["confirmed"], format_millions),
        ("Dead", "Top 10 Countries: Total Deaths", PALETTE["dead"], format_millions),
        ("Mortality", "Top 10 Countries: Case Fatality Rate (%)", PALETTE["active"], lambda v, _p=None: f"{v:.1f}%"),
    ]
    for ax, (col, title, color, fmt) in zip(axes, specs):
        sub = stats.dropna(subset=[col]).sort_values(col, ascending=False).head(10).iloc[::-1]
        bars = ax.barh(sub["Country"], sub[col], color=color, alpha=0.88)
        ax.set_title(title, fontsize=11.5, fontweight="bold", pad=10)
        ax.xaxis.set_major_formatter(plt.FuncFormatter(fmt))
        ax.grid(True, axis="x", linestyle="--")
        max_v = sub[col].max()
        for bar, val in zip(bars, sub[col]):
            ax.text(val + max_v * 0.015, bar.get_y() + bar.get_height() / 2, fmt(val),
                    va="center", fontsize=8.5, color="#e2e8f0")
        ax.set_xlim(0, max_v * 1.24)

    plt.tight_layout()
    fig.savefig(os.path.join(IMG_DIR, "top_countries.png"), dpi=160)
    plt.close(fig)


def plot_growth_since_t0(data):
    t0 = data["t0"]
    steps = min(80, len(t0))
    candidates = ["US", "India", "Brazil", "United Kingdom", "Italy", "Germany", "Japan", "Russia"]
    countries = [c for c in candidates if c in t0.columns]
    colors = ["#38bdf8", "#34d399", "#fbbf24", "#f87171", "#a78bfa", "#fb7185", "#2dd4bf", "#f97316"]

    fig, ax = plt.subplots(figsize=(11, 6.5))
    start = t0[countries].iloc[0].mean()
    x = np.arange(steps)
    for tau, label in [(3, "Doubles every 3d"), (7, "Doubles every 7d"), (14, "Doubles every 14d"), (30, "Doubles every 30d")]:
        y = np.log10(start * np.power(2.0, x / tau))
        if y[-1] < 8.5:
            ax.plot(x, y, color="#94a3b8", linestyle="--", linewidth=1.0, alpha=0.6)
            ax.text(steps - 1, y[-1], f" {label}", fontsize=8.5, color="#94a3b8", va="center")

    for idx, c in enumerate(countries):
        series = t0[c].iloc[:steps].replace(0, np.nan)
        ax.plot(x[:len(series)], np.log10(series), linewidth=2.2, label=c, color=colors[idx % len(colors)])

    ax.set_title("Early Pandemic Growth Trajectory (Days Since 100th Case)", fontsize=14, fontweight="bold", pad=12)
    ax.set_xlabel("Days Since 100th Confirmed Case")
    ax.set_ylabel("Confirmed Cases (log10 scale)")
    ax.set_xlim(0, steps + 15)
    ax.set_ylim(1.8, 7.2)
    yticks = [2, 3, 4, 5, 6, 7]
    ax.set_yticks(yticks)
    ax.set_yticklabels(["100", "1K", "10K", "100K", "1M", "10M"])
    ax.grid(True, linestyle="--")
    ax.legend(loc="upper left", ncol=2, frameon=True)
    plt.tight_layout()
    fig.savefig(os.path.join(IMG_DIR, "growth_plot.png"), dpi=160)
    plt.close(fig)


def plot_socioeconomic(data):
    wb = data["wb"].copy()
    numeric_cols = [
        c for c in wb.select_dtypes(include=[np.number]).columns
        if wb[c].nunique(dropna=True) > 1
    ]
    corr = wb[numeric_cols].corr()

    # Correlation Heatmap
    fig, ax = plt.subplots(figsize=(9, 7))
    im = ax.imshow(corr.values, cmap="coolwarm", vmin=-1, vmax=1)
    ax.set_xticks(range(len(numeric_cols)))
    ax.set_yticks(range(len(numeric_cols)))
    ax.set_xticklabels(numeric_cols, rotation=35, ha="right", fontsize=9.5)
    ax.set_yticklabels(numeric_cols, fontsize=9.5)
    for i in range(len(numeric_cols)):
        for j in range(len(numeric_cols)):
            val = corr.values[i, j]
            text_color = "#0f172a" if abs(val) < 0.55 else "#f8fafc"
            ax.text(j, i, f"{val:.2f}", ha="center", va="center", fontsize=9, fontweight="bold", color=text_color)
    cbar = fig.colorbar(im, ax=ax, shrink=0.82)
    cbar.ax.tick_params(colors="#e2e8f0")
    ax.set_title("Correlation Matrix: COVID-19 Metrics vs World Bank Indicators", fontsize=13, fontweight="bold", pad=12)
    plt.tight_layout()
    fig.savefig(os.path.join(IMG_DIR, "socioeconomic_correlation.png"), dpi=160)
    plt.close(fig)

    # Regression Scatter Grid
    pairs = [
        ("Rural population %", "Cases per mln"),
        ("GDP Healthcare %", "Dead per mln"),
        ("GDP per capita", "Cases per mln"),
        ("Life expectancy", "Mortality %"),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(12, 9.5))
    scatter_stats = []
    for ax, (xcol, ycol) in zip(axes.flat, pairs):
        sub = wb[[xcol, ycol, "Country"]].dropna()
        x = sub[xcol].values
        y = sub[ycol].values
        res = linregress(x, y)
        xr = np.linspace(x.min(), x.max(), 200)
        yr = res.slope * xr + res.intercept
        ax.scatter(x, y, s=34, color=PALETTE["confirmed"], alpha=0.72, edgecolors="#0f172a", linewidth=0.4)
        ax.plot(xr, yr, color=PALETTE["active"], linewidth=2.0, linestyle="--")
        ax.set_title(f"{xcol} vs {ycol}  (r = {res.rvalue:.2f}, R² = {res.rvalue**2:.2f})", fontsize=11, fontweight="bold")
        ax.set_xlabel(xcol)
        ax.set_ylabel(ycol)
        ax.grid(True, linestyle="--")
        scatter_stats.append({
            "x": xcol,
            "y": ycol,
            "r": round(float(res.rvalue), 4),
            "r2": round(float(res.rvalue ** 2), 4),
            "p": float(res.pvalue),
            "slope": round(float(res.slope), 6),
            "intercept": round(float(res.intercept), 4),
        })
    fig.suptitle("Socioeconomic Indicators vs Pandemic Outcomes (Per Country)", fontsize=14, fontweight="bold", y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(os.path.join(IMG_DIR, "socioeconomic_scatter.png"), dpi=160)
    plt.close(fig)

    return corr, scatter_stats


def plot_covid_tiles(data):
    """Publication-ready heatmap tile plot of normalized monthly new cases for top 25 countries."""
    daily = data["daily"].copy().set_index("Date")
    top25 = data["stats"].sort_values("Confirmed", ascending=False).head(25)["Country"].tolist()
    top25 = [c for c in top25 if c in daily.columns]

    monthly = daily[top25].clip(lower=0).resample("ME").sum()
    norm = monthly.div(monthly.max(axis=0).replace(0, np.nan), axis=1).fillna(0)

    fig, ax = plt.subplots(figsize=(14, 7.5))
    im = ax.imshow(norm.T.values, aspect="auto", cmap="magma", interpolation="nearest")
    ax.set_yticks(range(len(top25)))
    ax.set_yticklabels(top25, fontsize=9)
    step = max(1, len(norm.index) // 12)
    xticks = list(range(0, len(norm.index), step))
    ax.set_xticks(xticks)
    ax.set_xticklabels([norm.index[i].strftime("%b '%y") for i in xticks], rotation=30, ha="right", fontsize=9)
    cbar = fig.colorbar(im, ax=ax, shrink=0.85, pad=0.02)
    cbar.set_label("Relative Intensity (Share of Country Peak Month)", color="#e2e8f0")
    cbar.ax.tick_params(colors="#e2e8f0")
    ax.set_title("COVID-19 Wave Intensity Heatmap — Top 25 Countries (Normalized Monthly New Cases)",
                 fontsize=13, fontweight="bold", pad=12)
    plt.tight_layout()
    fig.savefig(os.path.join(IMG_DIR, "covid_tiles.png"), dpi=160)
    plt.close(fig)


def plot_daily_comparison(data):
    """Daily new cases (7-day MA) comparison for 6 major countries."""
    daily = data["daily"]
    dates = daily["Date"]
    countries = ["US", "India", "Brazil", "United Kingdom", "Germany", "Japan"]
    countries = [c for c in countries if c in daily.columns]
    colors = ["#38bdf8", "#34d399", "#fbbf24", "#f87171", "#a78bfa", "#2dd4bf"]

    fig, axes = plt.subplots(2, 3, figsize=(15, 8), sharex=True)
    for ax, country, color in zip(axes.flat, countries, colors):
        vals = daily[country].clip(lower=0)
        ma7 = vals.rolling(7).mean()
        ax.fill_between(dates, 0, vals, color=color, alpha=0.22)
        ax.plot(dates, ma7, color=color, linewidth=1.8)
        ax.set_title(country, fontsize=12, fontweight="bold")
        ax.yaxis.set_major_formatter(plt.FuncFormatter(format_millions))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b '%y"))
        ax.xaxis.set_major_locator(mdates.MonthLocator(interval=9))
        ax.grid(True, linestyle="--")

    fig.suptitle("Daily New Confirmed Cases & 7-Day Moving Average", fontsize=14, fontweight="bold", y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(os.path.join(IMG_DIR, "daily_new_cases_comparison.png"), dpi=160)
    plt.close(fig)


def build_dashboard_json(data, continent_totals, corr, scatter_stats):
    """Build compact JSON payload for GitHub Pages interactive dashboard."""
    conf = data["confirmed"]
    dead = data["dead"]
    daily = data["daily"]
    stats = data["stats"]
    c2c = data["c2c"]
    wb = data["wb"]

    # Weekly sampled world series to keep JSON fast & crisp (~165 points)
    w_df = pd.DataFrame({
        "Date": conf["Date"],
        "confirmed": conf.drop(columns=["Date"]).sum(axis=1),
        "dead": dead.drop(columns=["Date"]).sum(axis=1),
        "daily": daily.drop(columns=["Date"]).sum(axis=1).clip(lower=0),
    })
    w_df["ma7"] = w_df["daily"].rolling(7).mean().fillna(0)
    w_weekly = w_df.set_index("Date").resample("W").agg({
        "confirmed": "last",
        "dead": "last",
        "daily": "mean",
        "ma7": "last",
    }).reset_index()

    # Weekly continent series
    continents = sorted(continent_totals.keys())
    cont_series = {}
    for cont in continents:
        members = [c for c in c2c.loc[c2c["Continent"] == cont, "Country"].unique() if c in conf.columns]
        ts = pd.DataFrame({"Date": conf["Date"], "val": conf[members].sum(axis=1)})
        ts_w = ts.set_index("Date").resample("W").last().reset_index()
        cont_series[cont] = [int(v) for v in ts_w["val"].tolist()]

    # Top 40 countries weekly confirmed & daily avg for interactive country comparison
    top_countries = stats.sort_values("Confirmed", ascending=False).head(40)["Country"].tolist()
    top_countries = [c for c in top_countries if c in conf.columns]
    country_ts = {}
    for c in top_countries:
        ts = pd.DataFrame({
            "Date": conf["Date"],
            "conf": conf[c],
            "dead": dead[c],
            "daily": daily[c].clip(lower=0),
        })
        ts_w = ts.set_index("Date").resample("W").agg({
            "conf": "last",
            "dead": "last",
            "daily": "mean",
        }).reset_index()
        country_ts[c] = {
            "confirmed": [int(v) for v in ts_w["conf"].tolist()],
            "dead": [int(v) for v in ts_w["dead"].tolist()],
            "daily": [round(float(v), 1) for v in ts_w["daily"].tolist()],
        }

    # Leaderboard table (top 30 countries with > 5000 cases)
    wb_lookup = wb.set_index("Country").to_dict(orient="index")
    c2c_lookup = c2c.set_index("Country")["Continent"].to_dict()
    leaderboard = []
    for _, row in stats.sort_values("Confirmed", ascending=False).iterrows():
        cname = row["Country"]
        if row["Confirmed"] <= 5000:
            continue
        wb_row = wb_lookup.get(cname, {})
        leaderboard.append({
            "country": cname,
            "continent": c2c_lookup.get(cname, "Other"),
            "confirmed": int(row["Confirmed"]),
            "dead": int(row["Dead"]),
            "mortality": round(float(row["Mortality"]), 2) if pd.notna(row["Mortality"]) else None,
            "cases_per_mln": round(float(wb_row["Cases per mln"]), 1) if pd.notna(wb_row.get("Cases per mln")) else None,
            "dead_per_mln": round(float(wb_row["Dead per mln"]), 1) if pd.notna(wb_row.get("Dead per mln")) else None,
        })

    # Socioeconomic scatter points
    wb_points = []
    for _, row in wb.iterrows():
        wb_points.append({
            "country": row["Country"],
            "continent": row.get("Continent", "Other"),
            "cases_per_mln": round(float(row["Cases per mln"]), 1) if pd.notna(row.get("Cases per mln")) else None,
            "dead_per_mln": round(float(row["Dead per mln"]), 1) if pd.notna(row.get("Dead per mln")) else None,
            "mortality": round(float(row["Mortality %"]), 2) if pd.notna(row.get("Mortality %")) else None,
            "gdp": round(float(row["GDP per capita"]), 0) if pd.notna(row.get("GDP per capita")) else None,
            "healthcare": round(float(row["GDP Healthcare %"]), 2) if pd.notna(row.get("GDP Healthcare %")) else None,
            "life_exp": round(float(row["Life expectancy"]), 1) if pd.notna(row.get("Life expectancy")) else None,
            "rural": round(float(row["Rural population %"]), 2) if pd.notna(row.get("Rural population %")) else None,
        })

    total_conf = int(w_df["confirmed"].iloc[-1])
    total_dead = int(w_df["dead"].iloc[-1])
    global_cfr = round((total_dead / total_conf) * 100, 2) if total_conf else 0.0

    # Peak global weekly daily average
    peak_idx = int(w_weekly["daily"].idxmax())
    peak_date = w_weekly["Date"].iloc[peak_idx].strftime("%Y-%m-%d")
    peak_daily = round(float(w_weekly["daily"].iloc[peak_idx]))

    payload = {
        "meta": {
            "source": "JHU CSSE COVID-19 Data Repository & World Bank Open Data API v2",
            "date_start": conf["Date"].min().strftime("%Y-%m-%d"),
            "date_end": conf["Date"].max().strftime("%Y-%m-%d"),
            "total_days": int(len(conf)),
            "countries_count": int(len(conf.columns) - 1),
            "wb_countries_count": int(len(wb)),
            "total_confirmed": total_conf,
            "total_deaths": total_dead,
            "global_cfr": global_cfr,
            "peak_date": peak_date,
            "peak_daily_avg": peak_daily,
            "note": (
                "JHU CSSE stopped tracking global recoveries on August 4, 2021 and ended "
                "global time-series updates on March 9, 2023. Active case values after Aug 2021 "
                "therefore reflect cumulative confirmed minus deaths."
            ),
        },
        "dates": [d.strftime("%Y-%m-%d") for d in w_weekly["Date"]],
        "world": {
            "confirmed": [int(v) for v in w_weekly["confirmed"].tolist()],
            "dead": [int(v) for v in w_weekly["dead"].tolist()],
            "daily": [round(float(v), 1) for v in w_weekly["daily"].tolist()],
            "ma7": [round(float(v), 1) for v in w_weekly["ma7"].tolist()],
        },
        "continents": {
            "totals": continent_totals,
            "series": cont_series,
        },
        "countries": {
            "list": top_countries,
            "series": country_ts,
        },
        "leaderboard": leaderboard,
        "socioeconomic": {
            "columns": list(corr.columns),
            "matrix": [[round(float(v), 2) for v in row] for row in corr.values],
            "regressions": scatter_stats,
            "points": wb_points,
        },
    }

    out_file = os.path.join(DOCS_DATA_DIR, "dashboard_data.json")
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(payload, f, separators=(",", ":"))
    size_kb = os.path.getsize(out_file) / 1024
    print(f"Saved {out_file} ({size_kb:.1f} KB)")
    print("KEY SUMMARY:", json.dumps(payload["meta"], indent=2))
    print("CORRELATION HIGHLIGHTS:")
    for s in scatter_stats:
        print(f"  {s['x']} vs {s['y']}: r={s['r']}, R2={s['r2']}, p={s['p']:.4g}")


def main():
    print("Loading processed CSV datasets...")
    data = load_processed()
    print("Generating charts in img/...")
    plot_world_cases(data)
    continent_totals = plot_continental_cases(data)
    plot_top_countries(data)
    plot_growth_since_t0(data)
    corr, scatter_stats = plot_socioeconomic(data)
    plot_covid_tiles(data)
    plot_daily_comparison(data)
    print("Building interactive dashboard data JSON...")
    build_dashboard_json(data, continent_totals, corr, scatter_stats)
    print("All assets generated successfully.")


if __name__ == "__main__":
    main()
