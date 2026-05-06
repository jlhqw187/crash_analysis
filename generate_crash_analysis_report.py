#!/usr/bin/env python3
"""Generate a high-level crash analysis report with maps, tables, and charts."""

from __future__ import annotations

import argparse
import html
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd

import create_crash_folium_viz as folium_viz


DEFAULT_INPUT = Path("Crash Data/Crash_2019_2024_point.shp")
DEFAULT_OUTPUT_DIR = Path("outputs")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument(
        "--bounds",
        type=float,
        nargs=4,
        metavar=("LAT1", "LON1", "LAT2", "LON2"),
        default=folium_viz.DEFAULT_BOUNDS_INPUT,
        help=(
            "Filter to the rectangle defined by two corner coordinates. "
            f"Default: {' '.join(str(value) for value in folium_viz.DEFAULT_BOUNDS_INPUT)}"
        ),
    )
    parser.add_argument(
        "--all-records",
        action="store_true",
        help="Disable bounds filtering and analyze the full dataset.",
    )
    return parser.parse_args()


def dataset_scope_text(bounds: tuple[float, float, float, float] | None) -> str:
    if bounds is None:
        return "Crash dataset: full point-based Shapefile, 2019-2024."
    return f"Crash dataset: filtered to {folium_viz.format_bounds(bounds)}, point-based Shapefile, 2019-2024."


def pct_table(series: pd.Series, label: str, total: int) -> pd.DataFrame:
    counts = series.fillna("Unknown").astype(str).replace({"nan": "Unknown"}).value_counts()
    table = counts.rename_axis(label).reset_index(name="Count")
    table["Percent"] = table["Count"] / total * 100 if total else 0.0
    return table


def format_table_for_html(df: pd.DataFrame) -> str:
    formatted = df.copy()
    for column in formatted.columns:
        if "Percent" in column or "Rate" in column:
            formatted[column] = formatted[column].map(lambda value: f"{float(value):.1f}%")
    return formatted.to_html(index=False, escape=True, classes="data-table")


def save_csv(table: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(path, index=False)


def top_value(series: pd.Series) -> str:
    series = series.fillna("Unknown").astype(str).replace({"nan": "Unknown"})
    if series.empty:
        return "Unknown"
    return str(series.value_counts().idxmax())


def prepare_analysis_frame(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["hour"] = df["map_dt"].dt.hour
    df["month"] = df["map_dt"].dt.month
    df["weekday"] = df["map_dt"].dt.day_name()
    df["is_pedestrian"] = df.get("PED_INVOLV", pd.Series("N", index=df.index)).eq("Y")
    df["is_bicycle"] = df.get("BIKE_INVOL", pd.Series("N", index=df.index)).eq("Y")
    df["is_motorcycle"] = df.get("MC_INVOLVE", pd.Series("N", index=df.index)).eq("Y")
    df["is_alcohol"] = df.get("ALCOHOL_IN", pd.Series("N", index=df.index)).eq("Y")
    df["is_drug"] = df.get("DRUG_INVOL", pd.Series("N", index=df.index)).eq("Y")
    df["lon_grid"] = df["map_lon"].round(3)
    df["lat_grid"] = df["map_lat"].round(3)
    return df


def build_tables(df: pd.DataFrame, tables_dir: Path) -> dict[str, pd.DataFrame]:
    total = len(df)

    crash_type = pct_table(df["map_crash_type"], "Crash Type", total)
    severity = pct_table(df["map_severity"], "Severity", total)

    ped_count = int(df["is_pedestrian"].sum())
    bike_count = int(df["is_bicycle"].sum())
    both_count = int((df["is_pedestrian"] & df["is_bicycle"]).sum())
    either_count = int((df["is_pedestrian"] | df["is_bicycle"]).sum())
    vru = pd.DataFrame(
        [
            ["Pedestrian involved", ped_count, ped_count / total * 100],
            ["Bicycle involved", bike_count, bike_count / total * 100],
            ["Pedestrian or bicycle involved", either_count, either_count / total * 100],
            ["Both pedestrian and bicycle flagged", both_count, both_count / total * 100],
        ],
        columns=["Category", "Count", "Percent"],
    )
    vru_crash_type = pct_table(
        df.loc[df["is_pedestrian"] | df["is_bicycle"], "map_crash_type"],
        "Crash Type",
        either_count,
    )

    grouped = (
        df.groupby(["lon_grid", "lat_grid"], as_index=False)
        .agg(
            Count=("map_severity", "size"),
            Injury_Fatal_Count=("map_is_severe", "sum"),
            Pedestrian_Count=("is_pedestrian", "sum"),
            Bicycle_Count=("is_bicycle", "sum"),
        )
        .sort_values("Count", ascending=False)
    )
    hotspot_rows = []
    for _, row in grouped.head(12).iterrows():
        cell = df[(df["lon_grid"] == row["lon_grid"]) & (df["lat_grid"] == row["lat_grid"])]
        hotspot_rows.append(
            {
                "Rank": len(hotspot_rows) + 1,
                "Center Latitude": float(row["lat_grid"]),
                "Center Longitude": float(row["lon_grid"]),
                "Count": int(row["Count"]),
                "Injury/Fatal Count": int(row["Injury_Fatal_Count"]),
                "Injury/Fatal Rate": float(row["Injury_Fatal_Count"]) / float(row["Count"]) * 100,
                "Pedestrian Count": int(row["Pedestrian_Count"]),
                "Bicycle Count": int(row["Bicycle_Count"]),
                "Dominant Crash Type": top_value(cell.get("IMPACT_DES", pd.Series(index=cell.index))),
                "Dominant Primary Factor": top_value(cell.get("PRI_CONT00", pd.Series(index=cell.index))),
            }
        )
    hotspots = pd.DataFrame(hotspot_rows)

    tables = {
        "crash_type": crash_type,
        "severity": severity,
        "vulnerable_users": vru,
        "vulnerable_user_crash_type": vru_crash_type,
        "hotspots": hotspots,
    }
    save_csv(crash_type, tables_dir / "table1_crash_type_distribution.csv")
    save_csv(severity, tables_dir / "table2_severity_distribution.csv")
    save_csv(vru, tables_dir / "table3_pedestrian_bicycle_counts.csv")
    save_csv(vru_crash_type, tables_dir / "table3b_pedestrian_bicycle_crash_type_distribution.csv")
    save_csv(hotspots, tables_dir / "table4_top_hotspot_cells.csv")
    return tables


def apply_chart_style(ax: plt.Axes, title: str, xlabel: str = "", ylabel: str = "") -> None:
    ax.set_title(title, fontsize=13, fontweight="bold", pad=10)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.grid(axis="x", color="#d1d5db", linewidth=0.7, alpha=0.8)
    ax.set_axisbelow(True)
    for spine in ["top", "right"]:
        ax.spines[spine].set_visible(False)


def plot_barh(table: pd.DataFrame, label_col: str, value_col: str, title: str, output: Path) -> None:
    data = table.sort_values(value_col, ascending=True)
    fig, ax = plt.subplots(figsize=(9, 5.8))
    bars = ax.barh(data[label_col], data[value_col], color="#2563eb")
    apply_chart_style(ax, title, "Crash count", "")
    for bar in bars:
        width = bar.get_width()
        ax.text(width + max(data[value_col]) * 0.01, bar.get_y() + bar.get_height() / 2, f"{int(width):,}", va="center")
    fig.tight_layout()
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=180)
    plt.close(fig)


def build_charts(df: pd.DataFrame, tables: dict[str, pd.DataFrame], charts_dir: Path) -> dict[str, Path]:
    charts_dir.mkdir(parents=True, exist_ok=True)
    chart_paths = {
        "crash_type": charts_dir / "crash_type_distribution.png",
        "severity": charts_dir / "severity_distribution.png",
        "hour": charts_dir / "time_of_day_distribution.png",
        "year": charts_dir / "annual_crash_trend.png",
    }

    plot_barh(
        tables["crash_type"].head(10),
        "Crash Type",
        "Count",
        "Crash Type Distribution",
        chart_paths["crash_type"],
    )

    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    severity = tables["severity"].sort_values("Count", ascending=False)
    colors = ["#38bdf8", "#f97316", "#ef4444", "#94a3b8"][: len(severity)]
    bars = ax.bar(severity["Severity"], severity["Count"], color=colors)
    apply_chart_style(ax, "Severity Distribution", "Severity", "Crash count")
    ax.grid(axis="y", color="#d1d5db", linewidth=0.7, alpha=0.8)
    ax.grid(axis="x", visible=False)
    ax.tick_params(axis="x", rotation=12)
    for bar in bars:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, height + max(severity["Count"]) * 0.02, f"{int(height):,}", ha="center")
    fig.tight_layout()
    fig.savefig(chart_paths["severity"], dpi=180)
    plt.close(fig)

    hourly = df["hour"].value_counts().sort_index().reindex(range(24), fill_value=0)
    fig, ax = plt.subplots(figsize=(9, 4.8))
    ax.bar(hourly.index, hourly.values, color="#059669")
    apply_chart_style(ax, "Crash Distribution by Time of Day", "Hour of day", "Crash count")
    ax.set_xticks(range(0, 24, 2))
    ax.grid(axis="y", color="#d1d5db", linewidth=0.7, alpha=0.8)
    ax.grid(axis="x", visible=False)
    fig.tight_layout()
    fig.savefig(chart_paths["hour"], dpi=180)
    plt.close(fig)

    yearly = df["map_year"].value_counts().sort_index()
    severe = df[df["map_is_severe"]]["map_year"].value_counts().sort_index().reindex(yearly.index, fill_value=0)
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    ax.plot(yearly.index.astype(int), yearly.values, marker="o", linewidth=2.2, color="#2563eb", label="All crashes")
    ax.plot(severe.index.astype(int), severe.values, marker="o", linewidth=2.2, color="#dc2626", label="Injury/fatal")
    apply_chart_style(ax, "Annual Crash Trend", "Year", "Crash count")
    ax.grid(axis="y", color="#d1d5db", linewidth=0.7, alpha=0.8)
    ax.grid(axis="x", visible=False)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(chart_paths["year"], dpi=180)
    plt.close(fig)

    return chart_paths


def html_escape(value: object) -> str:
    return html.escape(str(value))


def percent(value: float) -> str:
    return f"{value:.1f}%"


def markdown_table(df: pd.DataFrame) -> str:
    formatted = df.copy()
    for column in formatted.columns:
        if "Percent" in column or "Rate" in column:
            formatted[column] = formatted[column].map(lambda value: f"{float(value):.1f}%")
    formatted = formatted.astype(str)
    headers = list(formatted.columns)
    rows = formatted.values.tolist()
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(cell.replace("|", "\\|") for cell in row) + " |")
    return "\n".join(lines)


def build_written_analysis(df: pd.DataFrame, tables: dict[str, pd.DataFrame]) -> dict[str, str]:
    total = len(df)
    severe_count = int(df["map_is_severe"].sum())
    fatal_count = int(df["map_severity"].eq("Fatality Crash").sum())
    injury_count = int(df["map_severity"].eq("Personal Injury Crash").sum())
    pdo_count = int(df["map_severity"].eq("Property Damage Only").sum())

    date_min = df["map_dt"].min()
    date_max = df["map_dt"].max()
    date_range = f"{date_min:%Y-%m-%d} to {date_max:%Y-%m-%d}" if pd.notna(date_min) and pd.notna(date_max) else "Unknown"

    top_types = tables["crash_type"].head(3)
    type_text = "; ".join(
        f"{row['Crash Type']} ({int(row['Count']):,}, {row['Percent']:.1f}%)" for _, row in top_types.iterrows()
    )

    top_hours = df["hour"].value_counts().head(5)
    hour_text = ", ".join(f"{int(hour):02d}:00 ({int(count):,})" for hour, count in top_hours.items())

    ped_count = int(df["is_pedestrian"].sum())
    bike_count = int(df["is_bicycle"].sum())
    ped_severe = int(df[df["is_pedestrian"]]["map_is_severe"].sum())
    bike_severe = int(df[df["is_bicycle"]]["map_is_severe"].sum())
    ped_rate = ped_severe / ped_count * 100 if ped_count else 0
    bike_rate = bike_severe / bike_count * 100 if bike_count else 0

    hotspots = tables["hotspots"].head(3)
    hotspot_text = []
    for _, row in hotspots.iterrows():
        hotspot_text.append(
            f"Hotspot {int(row['Rank'])}: near {row['Center Latitude']:.3f}, "
            f"{row['Center Longitude']:.3f}, with {int(row['Count']):,} crashes "
            f"and {row['Injury/Fatal Rate']:.1f}% injury/fatal crashes. "
            f"The dominant pattern is {row['Dominant Crash Type'].lower()}, "
            f"with primary factor '{row['Dominant Primary Factor']}'."
        )

    road_surface = tables_from_series(df.get("ROAD_SUR00", pd.Series(index=df.index))).head(3)
    light = tables_from_series(df.get("LIGHT_CO00", pd.Series(index=df.index))).head(3)
    weather = tables_from_series(df.get("WEATHER_1_", pd.Series(index=df.index))).head(3)

    context = {
        "summary": (
            f"The dataset contains {total:,} crash records over {date_range}. "
            f"Crashes are predominantly property-damage-only ({pdo_count:,}), with "
            f"{injury_count:,} injury crashes and {fatal_count:,} fatal crash. "
            f"Because exposure data such as AADT and pedestrian/bicycle volumes were not provided, "
            f"this report is a frequency-based network screening rather than a crash-rate or risk model."
        ),
        "hotspots": " ".join(hotspot_text),
        "patterns": (
            f"The dominant crash types are {type_text}. The peak hours are {hour_text}, "
            f"which points to recurring conflicts during afternoon traffic demand and queue formation. "
            f"Most crashes occurred under routine conditions: roadway surface was commonly "
            f"{road_surface.iloc[0]['Value'].lower()} and lighting was commonly {light.iloc[0]['Value'].lower()}, "
            f"while the leading weather condition was {weather.iloc[0]['Value'].lower()}."
        ),
        "vru": (
            f"Pedestrian crashes total {ped_count:,}, with {ped_severe:,} injury/fatal outcomes "
            f"({ped_rate:.1f}%). Bicycle crashes total {bike_count:,}, with {bike_severe:,} injury/fatal outcomes "
            f"({bike_rate:.1f}%). These vulnerable-road-user crashes are a small share of total crashes, "
            f"but their severity profile is much higher than the corridor average of {severe_count / total * 100:.1f}%."
        ),
        "factors": (
            "The pattern is consistent with a corridor where operational conflicts are concentrated at "
            "intersection or access-point areas. Rear-end crashes typically indicate queuing, abrupt stops, "
            "short reaction time, following-too-close behavior, or signal progression issues. Angle crashes "
            "suggest turning and crossing conflicts, decision complexity, possible sight-distance limits, "
            "or traffic-control compliance issues. The elevated severity of pedestrian and bicycle crashes "
            "points to exposure at crossings or driveway conflict points, visibility limitations, speed choice, "
            "and limited physical separation from motor vehicles."
        ),
        "countermeasures": (
            "High-level countermeasure candidates include improved lighting and retroreflective signing, "
            "high-visibility crosswalks, pedestrian leading intervals where signals are present, protected or "
            "separated bicycle space, access-management review, lane-use and pavement-marking clarification, "
            "turn-lane storage review, signal timing/progression adjustments, protected turn phasing where angle "
            "crashes are concentrated, and speed-management treatments near pedestrian and bicycle conflict zones."
        ),
    }
    return context


def tables_from_series(series: pd.Series) -> pd.DataFrame:
    counts = series.fillna("Unknown").astype(str).replace({"nan": "Unknown"}).value_counts()
    return counts.rename_axis("Value").reset_index(name="Count")


def build_html_report(
    df: pd.DataFrame,
    tables: dict[str, pd.DataFrame],
    chart_paths: dict[str, Path],
    map_path: Path,
    output_html: Path,
    bounds: tuple[float, float, float, float] | None = None,
) -> None:
    analysis = build_written_analysis(df, tables)
    scope_text = dataset_scope_text(bounds)
    rel_map = map_path.relative_to(output_html.parent)
    rel_charts = {name: path.relative_to(output_html.parent) for name, path in chart_paths.items()}

    html_doc = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Crash Analysis Report</title>
  <style>
    body {{
      margin: 0;
      color: #111827;
      background: #f8fafc;
      font-family: Arial, Helvetica, sans-serif;
      line-height: 1.5;
    }}
    header {{
      background: #ffffff;
      border-bottom: 1px solid #d1d5db;
      padding: 28px max(24px, calc((100vw - 1120px) / 2));
    }}
    main {{
      max-width: 1120px;
      margin: 0 auto;
      padding: 24px;
    }}
    section {{
      background: #ffffff;
      border: 1px solid #d1d5db;
      border-radius: 8px;
      padding: 20px;
      margin-bottom: 20px;
    }}
    h1, h2, h3 {{
      margin-top: 0;
      line-height: 1.2;
    }}
    h1 {{
      margin-bottom: 8px;
      font-size: 30px;
    }}
    h2 {{
      font-size: 21px;
      border-bottom: 1px solid #e5e7eb;
      padding-bottom: 8px;
    }}
    p {{
      max-width: 920px;
    }}
    .meta {{
      color: #4b5563;
      margin: 0;
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
      gap: 16px;
    }}
    .metric {{
      border: 1px solid #d1d5db;
      border-radius: 8px;
      padding: 14px;
      background: #f9fafb;
    }}
    .metric b {{
      display: block;
      font-size: 24px;
      margin-bottom: 4px;
    }}
    .map-frame {{
      width: 100%;
      height: 660px;
      border: 1px solid #9ca3af;
      border-radius: 8px;
    }}
    .chart {{
      width: 100%;
      max-width: 980px;
      border: 1px solid #e5e7eb;
      border-radius: 8px;
      background: #ffffff;
    }}
    .data-table {{
      border-collapse: collapse;
      width: 100%;
      margin: 10px 0 18px;
      font-size: 14px;
    }}
    .data-table th,
    .data-table td {{
      border: 1px solid #d1d5db;
      padding: 7px 9px;
      text-align: left;
      vertical-align: top;
    }}
    .data-table th {{
      background: #f3f4f6;
      font-weight: 700;
    }}
    .note {{
      color: #4b5563;
      font-size: 13px;
    }}
  </style>
</head>
<body>
  <header>
    <h1>High-Level Corridor Crash Analysis</h1>
    <p class="meta">{html_escape(scope_text)} Network screening uses frequency-based heatmap and 0.001-degree hotspot cells.</p>
  </header>
  <main>
    <section>
      <h2>Executive Summary</h2>
      <div class="grid">
        <div class="metric"><b>{len(df):,}</b>Total crashes</div>
        <div class="metric"><b>{int(df["map_is_severe"].sum()):,}</b>Injury or fatal crashes</div>
        <div class="metric"><b>{int(df["is_pedestrian"].sum()):,}</b>Pedestrian crashes</div>
        <div class="metric"><b>{int(df["is_bicycle"].sum()):,}</b>Bicycle crashes</div>
      </div>
      <p>{html_escape(analysis["summary"])}</p>
    </section>

    <section>
      <h2>Maps</h2>
      <p>The interactive map includes crash points colored by severity, crash type layers, weighted crash heatmap, hotspot grid, and separate pedestrian and bicycle layers. Use the layer control in the upper right to toggle map products.</p>
      <iframe class="map-frame" src="{html_escape(rel_map)}"></iframe>
      <p class="note">Map layers: Weighted heatmap, all crashes clustered, injury/fatal crashes, pedestrian crashes, bicycle crashes, pedestrian/bicycle heatmap, severity layers, year layers, crash type layers, and hotspot grid.</p>
    </section>

    <section>
      <h2>Network Screening</h2>
      <p>{html_escape(analysis["hotspots"])}</p>
      <h3>Table 4. Top Crash Hotspot Cells</h3>
      {format_table_for_html(tables["hotspots"])}
    </section>

    <section>
      <h2>Crash Pattern Diagnosis</h2>
      <p>{html_escape(analysis["patterns"])}</p>
      <h3>Table 1. Crash Type Distribution</h3>
      {format_table_for_html(tables["crash_type"])}
      <img class="chart" src="{html_escape(rel_charts["crash_type"])}" alt="Crash type distribution chart">
    </section>

    <section>
      <h2>Severity and Temporal Patterns</h2>
      <h3>Table 2. Severity Distribution</h3>
      {format_table_for_html(tables["severity"])}
      <div class="grid">
        <img class="chart" src="{html_escape(rel_charts["severity"])}" alt="Severity distribution chart">
        <img class="chart" src="{html_escape(rel_charts["hour"])}" alt="Time-of-day distribution chart">
      </div>
      <p><img class="chart" src="{html_escape(rel_charts["year"])}" alt="Annual crash trend chart"></p>
    </section>

    <section>
      <h2>Pedestrian and Bicycle Safety</h2>
      <p>{html_escape(analysis["vru"])}</p>
      <h3>Table 3. Pedestrian and Bicycle Crash Counts</h3>
      {format_table_for_html(tables["vulnerable_users"])}
      <h3>Table 3B. Pedestrian or Bicycle Crash Type Distribution</h3>
      {format_table_for_html(tables["vulnerable_user_crash_type"])}
    </section>

    <section>
      <h2>Contributing Factors</h2>
      <p>{html_escape(analysis["factors"])}</p>
    </section>

    <section>
      <h2>Countermeasure Insight</h2>
      <p>{html_escape(analysis["countermeasures"])}</p>
      <p class="note">These are high-level planning-level treatments. Selection should be refined with roadway inventory, traffic volumes, speeds, signal timing, field observations, and crash diagrams.</p>
    </section>
  </main>
</body>
</html>
"""
    output_html.parent.mkdir(parents=True, exist_ok=True)
    output_html.write_text(html_doc, encoding="utf-8")


def build_markdown_report(
    df: pd.DataFrame,
    tables: dict[str, pd.DataFrame],
    chart_paths: dict[str, Path],
    map_path: Path,
    output_md: Path,
    bounds: tuple[float, float, float, float] | None = None,
) -> None:
    analysis = build_written_analysis(df, tables)
    scope_text = dataset_scope_text(bounds)
    rel_map = map_path.relative_to(output_md.parent)
    rel_charts = {name: path.relative_to(output_md.parent) for name, path in chart_paths.items()}
    content = f"""# High-Level Corridor Crash Analysis

{scope_text}

## Executive Summary

{analysis["summary"]}

## Maps

Interactive map: [{rel_map}]({rel_map})

The map includes crash points colored by severity, crash type layers, weighted heatmap, hotspot grid, and separate pedestrian and bicycle layers.

## Network Screening

{analysis["hotspots"]}

## Crash Pattern Diagnosis

{analysis["patterns"]}

![Crash type distribution]({rel_charts["crash_type"]})

## Severity and Temporal Patterns

![Severity distribution]({rel_charts["severity"]})

![Time-of-day distribution]({rel_charts["hour"]})

![Annual crash trend]({rel_charts["year"]})

## Pedestrian and Bicycle Safety

{analysis["vru"]}

## Contributing Factors

{analysis["factors"]}

## Countermeasure Insight

{analysis["countermeasures"]}

## Tables

### Table 1. Crash Type Distribution

{markdown_table(tables["crash_type"])}

### Table 2. Severity Distribution

{markdown_table(tables["severity"])}

### Table 3. Pedestrian and Bicycle Crash Counts

{markdown_table(tables["vulnerable_users"])}

### Table 3B. Pedestrian or Bicycle Crash Type Distribution

{markdown_table(tables["vulnerable_user_crash_type"])}

### Table 4. Top Crash Hotspot Cells

{markdown_table(tables["hotspots"])}
"""
    output_md.parent.mkdir(parents=True, exist_ok=True)
    output_md.write_text(content, encoding="utf-8")


def main() -> int:
    args = parse_args()
    bounds = None if args.all_records else folium_viz.normalize_bounds(*args.bounds)
    output_dir = args.output_dir
    charts_dir = output_dir / "charts"
    tables_dir = output_dir / "tables"
    maps_dir = output_dir / "maps"

    raw = folium_viz.shapefile_to_frame(args.input)
    df = folium_viz.prepare_frame(raw)
    df = folium_viz.filter_to_bounds(df, bounds)
    df = prepare_analysis_frame(df)
    if df.empty:
        extent = f" within bounds ({folium_viz.format_bounds(bounds)})" if bounds else ""
        raise SystemExit(f"No usable crash records found{extent}.")

    tables = build_tables(df, tables_dir)
    chart_paths = build_charts(df, tables, charts_dir)

    map_path = maps_dir / "crash_interactive_map.html"
    folium_viz.build_map(df, map_path, bounds)

    output_html = output_dir / "crash_corridor_safety_report.html"
    output_md = output_dir / "crash_corridor_safety_report.md"
    build_html_report(df, tables, chart_paths, map_path, output_html, bounds)
    build_markdown_report(df, tables, chart_paths, map_path, output_md, bounds)

    print(f"Wrote {output_html.resolve()}")
    print(f"Wrote {output_md.resolve()}")
    print(f"Wrote {map_path.resolve()}")
    print(f"Records analyzed: {len(df):,}")
    if bounds:
        print(f"Bounds: {folium_viz.format_bounds(bounds)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
