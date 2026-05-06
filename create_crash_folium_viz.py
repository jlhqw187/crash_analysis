#!/usr/bin/env python3
"""Build an interactive Folium map for the crash point shapefile."""

from __future__ import annotations

import argparse
import html
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd

try:
    import folium
    from folium import plugins
except ModuleNotFoundError as exc:
    raise SystemExit(
        "Missing Python package: folium. Install dependencies with "
        "`python3 -m pip install -r requirements.txt`."
    ) from exc


DEFAULT_INPUT = Path("Crash Data/Crash_2019_2024_point.shp")
DEFAULT_OUTPUT = Path("crash_folium_map.html")
DEFAULT_BOUNDS_INPUT = (39.67475, -75.75439, 39.66652, -75.75240)

SEVERITY_STYLE = {
    "Fatality Crash": {"color": "#111827", "fill": "#ef4444", "radius": 8, "weight": 2.2},
    "Personal Injury Crash": {"color": "#b91c1c", "fill": "#f97316", "radius": 5, "weight": 1.2},
    "Property Damage Only": {"color": "#1d4ed8", "fill": "#38bdf8", "radius": 4, "weight": 0.9},
}
DEFAULT_STYLE = {"color": "#334155", "fill": "#94a3b8", "radius": 4, "weight": 0.8}
VULNERABLE_USER_STYLE = {
    "pedestrian": {"color": "#7f1d1d", "fill": "#facc15", "radius": 7, "weight": 2.0},
    "bicycle": {"color": "#064e3b", "fill": "#34d399", "radius": 7, "weight": 2.0},
}
CRASH_TYPE_PALETTE = [
    "#dc2626",
    "#2563eb",
    "#059669",
    "#d97706",
    "#7c3aed",
    "#0891b2",
    "#be123c",
    "#65a30d",
    "#9333ea",
    "#0f766e",
    "#ea580c",
    "#475569",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        default=DEFAULT_INPUT,
        help=f"Input Shapefile path. Default: {DEFAULT_INPUT}",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"Output HTML path. Default: {DEFAULT_OUTPUT}",
    )
    parser.add_argument(
        "--bounds",
        type=float,
        nargs=4,
        metavar=("LAT1", "LON1", "LAT2", "LON2"),
        default=DEFAULT_BOUNDS_INPUT,
        help=(
            "Filter to the rectangle defined by two corner coordinates. "
            f"Default: {' '.join(str(value) for value in DEFAULT_BOUNDS_INPUT)}"
        ),
    )
    parser.add_argument(
        "--all-records",
        action="store_true",
        help="Disable bounds filtering and map the full dataset.",
    )
    return parser.parse_args()


def normalize_bounds(lat1: float, lon1: float, lat2: float, lon2: float) -> tuple[float, float, float, float]:
    return min(lat1, lat2), min(lon1, lon2), max(lat1, lat2), max(lon1, lon2)


def format_bounds(bounds: tuple[float, float, float, float]) -> str:
    min_lat, min_lon, max_lat, max_lon = bounds
    return f"{min_lat:.5f} to {max_lat:.5f} lat, {min_lon:.5f} to {max_lon:.5f} lon"


def filter_to_bounds(df: pd.DataFrame, bounds: tuple[float, float, float, float] | None) -> pd.DataFrame:
    if bounds is None:
        return df.copy()

    min_lat, min_lon, max_lat, max_lon = bounds
    mask = df["map_lat"].between(min_lat, max_lat) & df["map_lon"].between(min_lon, max_lon)
    return df.loc[mask].copy()


def require_ogr2ogr() -> str:
    ogr2ogr = shutil.which("ogr2ogr")
    if not ogr2ogr:
        raise SystemExit("Missing `ogr2ogr`. Install GDAL or export the Shapefile to CSV first.")
    return ogr2ogr


def shapefile_to_frame(shapefile: Path) -> pd.DataFrame:
    if not shapefile.exists():
        raise SystemExit(f"Input file not found: {shapefile}")

    ogr2ogr = require_ogr2ogr()
    with tempfile.TemporaryDirectory(prefix="crash_folium_") as tmp:
        out_dir = Path(tmp) / "csv"
        subprocess.run(
            [
                ogr2ogr,
                "-f",
                "CSV",
                str(out_dir),
                str(shapefile),
                "-lco",
                "GEOMETRY=AS_XY",
            ],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        csv_files = sorted(out_dir.glob("*.csv"))
        if not csv_files:
            raise SystemExit("GDAL conversion succeeded but no CSV was produced.")
        return pd.read_csv(csv_files[0])


def clean_text(value: object, fallback: str = "NA") -> str:
    if value is None:
        return fallback
    if isinstance(value, float) and math.isnan(value):
        return fallback
    text = str(value).strip()
    if not text or text.lower() == "nan":
        return fallback
    return text


def format_hhmm(value: object) -> str:
    if value is None:
        return "00:00"
    try:
        if isinstance(value, float) and math.isnan(value):
            return "00:00"
        number = int(float(value))
    except (TypeError, ValueError):
        return "00:00"
    hour = max(0, min(23, number // 100))
    minute = max(0, min(59, number % 100))
    return f"{hour:02d}:{minute:02d}"


def prepare_frame(df: pd.DataFrame) -> pd.DataFrame:
    lat_source = "LATITUDE" if "LATITUDE" in df.columns else "Y"
    lon_source = "LONGITUDE" if "LONGITUDE" in df.columns else "X"

    df = df.copy()
    df["map_lat"] = pd.to_numeric(df[lat_source], errors="coerce")
    df["map_lon"] = pd.to_numeric(df[lon_source], errors="coerce")
    df = df.dropna(subset=["map_lat", "map_lon"])

    time_source = df["CRASH_TIME"] if "CRASH_TIME" in df.columns else pd.Series("0", index=df.index)
    date_source = df["Date"] if "Date" in df.columns else pd.Series("", index=df.index)
    time_text = time_source.apply(format_hhmm)
    date_text = date_source.astype(str).str.strip()
    df["map_dt"] = pd.to_datetime(date_text + " " + time_text, errors="coerce")
    df["map_time"] = time_text

    year_source = df["Year"] if "Year" in df.columns else pd.Series(pd.NA, index=df.index)
    year = pd.to_numeric(year_source, errors="coerce")
    year = year.fillna(df["map_dt"].dt.year)
    df["map_year"] = year.astype("Int64")

    severity_source = df["CRASH_CL00"] if "CRASH_CL00" in df.columns else pd.Series("Unknown", index=df.index)
    severity = severity_source.apply(clean_text)
    df["map_severity"] = severity
    df["map_is_severe"] = severity.ne("Property Damage Only")
    crash_type_source = df["IMPACT_DES"] if "IMPACT_DES" in df.columns else pd.Series("Unknown", index=df.index)
    df["map_crash_type"] = crash_type_source.apply(
        clean_text,
        fallback="Unknown",
    )

    return df


def style_for(severity: str) -> dict[str, object]:
    return SEVERITY_STYLE.get(severity, DEFAULT_STYLE)


def style_for_crash_type(crash_type: str, crash_type_order: list[str]) -> dict[str, object]:
    try:
        index = crash_type_order.index(crash_type)
    except ValueError:
        index = 0
    color = CRASH_TYPE_PALETTE[index % len(CRASH_TYPE_PALETTE)]
    return {"color": color, "fill": color, "radius": 4.8, "weight": 1.1}


def severity_weight(severity: str) -> float:
    if severity == "Fatality Crash":
        return 8.0
    if severity == "Personal Injury Crash":
        return 3.0
    return 1.0


def popup_html(row: pd.Series) -> str:
    def field(label: str, column: str) -> str:
        return (
            f"<tr><th>{html.escape(label)}</th>"
            f"<td>{html.escape(clean_text(row.get(column)))}</td></tr>"
        )

    date_value = clean_text(row.get("Date"))
    time_value = clean_text(row.get("map_time"))
    lat = float(row["map_lat"])
    lon = float(row["map_lon"])
    flags = []
    for label, column in [
        ("Pedestrian", "PED_INVOLV"),
        ("Bike", "BIKE_INVOL"),
        ("Motorcycle", "MC_INVOLVE"),
        ("Alcohol", "ALCOHOL_IN"),
        ("Drug", "DRUG_INVOL"),
        ("Work zone", "WORK_ZONE"),
    ]:
        if clean_text(row.get(column), "N") == "Y":
            flags.append(label)
    flag_text = ", ".join(flags) if flags else "None flagged"

    rows = [
        f"<tr><th>Date / time</th><td>{html.escape(date_value)} {html.escape(time_value)}</td></tr>",
        field("Severity", "map_severity"),
        field("Impact", "IMPACT_DES"),
        field("Primary factor", "PRI_CONT00"),
        field("Road", "ROAD_SUR00"),
        field("Light", "LIGHT_CO00"),
        field("Weather", "WEATHER_1_"),
        f"<tr><th>Flags</th><td>{html.escape(flag_text)}</td></tr>",
        f"<tr><th>Coordinates</th><td>{lat:.5f}, {lon:.5f}</td></tr>",
    ]
    return (
        "<div style='font-family: Arial, sans-serif; font-size: 12px; width: 320px;'>"
        "<h4 style='margin: 0 0 8px 0;'>Crash record</h4>"
        "<table style='border-collapse: collapse; width: 100%;'>"
        + "".join(rows)
        + "</table></div>"
    )


def add_circle_marker(group: folium.Map, row: pd.Series, radius_scale: float = 1.0) -> None:
    severity = clean_text(row.get("map_severity"))
    style = style_for(severity)
    popup = folium.Popup(popup_html(row), max_width=360)
    tooltip = (
        f"{clean_text(row.get('Date'))} {clean_text(row.get('map_time'))} | "
        f"{severity} | {clean_text(row.get('map_crash_type'), 'Unknown')}"
    )
    folium.CircleMarker(
        location=[float(row["map_lat"]), float(row["map_lon"])],
        radius=float(style["radius"]) * radius_scale,
        color=str(style["color"]),
        fill=True,
        fill_color=str(style["fill"]),
        fill_opacity=0.72,
        weight=float(style["weight"]),
        popup=popup,
        tooltip=tooltip,
    ).add_to(group)


def add_crash_type_marker(group: folium.Map, row: pd.Series, crash_type_order: list[str]) -> None:
    crash_type = clean_text(row.get("map_crash_type"), "Unknown")
    style = style_for_crash_type(crash_type, crash_type_order)
    popup = folium.Popup(popup_html(row), max_width=360)
    tooltip = (
        f"{crash_type} | {clean_text(row.get('Date'))} {clean_text(row.get('map_time'))} | "
        f"{clean_text(row.get('map_severity'))}"
    )
    folium.CircleMarker(
        location=[float(row["map_lat"]), float(row["map_lon"])],
        radius=float(style["radius"]),
        color=str(style["color"]),
        fill=True,
        fill_color=str(style["fill"]),
        fill_opacity=0.76,
        weight=float(style["weight"]),
        popup=popup,
        tooltip=tooltip,
    ).add_to(group)


def add_vulnerable_user_marker(group: folium.Map, row: pd.Series, user_type: str) -> None:
    style = VULNERABLE_USER_STYLE[user_type]
    label = "Pedestrian" if user_type == "pedestrian" else "Bicycle"
    popup = folium.Popup(popup_html(row), max_width=360)
    tooltip = (
        f"{label} crash | {clean_text(row.get('Date'))} {clean_text(row.get('map_time'))} | "
        f"{clean_text(row.get('map_severity'))}"
    )
    folium.CircleMarker(
        location=[float(row["map_lat"]), float(row["map_lon"])],
        radius=float(style["radius"]),
        color=str(style["color"]),
        fill=True,
        fill_color=str(style["fill"]),
        fill_opacity=0.86,
        weight=float(style["weight"]),
        popup=popup,
        tooltip=tooltip,
    ).add_to(group)


def add_summary_panel(
    map_obj: folium.Map,
    df: pd.DataFrame,
    bounds: tuple[float, float, float, float] | None = None,
) -> None:
    total = len(df)
    severe = int(df["map_is_severe"].sum())
    fatal = int(df["map_severity"].eq("Fatality Crash").sum())
    date_min = df["map_dt"].min()
    date_max = df["map_dt"].max()
    date_range = "NA"
    if pd.notna(date_min) and pd.notna(date_max):
        date_range = f"{date_min:%Y-%m-%d} to {date_max:%Y-%m-%d}"
    year_counts = df["map_year"].dropna().value_counts()
    top_year = int(year_counts.idxmax()) if not year_counts.empty else "NA"
    top_year_count = int(year_counts.max()) if not year_counts.empty else 0
    extent_text = format_bounds(bounds) if bounds else "Full dataset"

    panel = f"""
    <div style="
        position: fixed;
        top: 18px;
        left: 52px;
        z-index: 9999;
        background: rgba(255, 255, 255, 0.94);
        border: 1px solid #cbd5e1;
        border-radius: 8px;
        box-shadow: 0 2px 10px rgba(15, 23, 42, 0.18);
        padding: 12px 14px;
        font-family: Arial, sans-serif;
        font-size: 13px;
        line-height: 1.35;
        max-width: 290px;">
      <div style="font-weight: 700; font-size: 15px; margin-bottom: 6px;">Crash Data 2019-2024</div>
      <div><b>Records:</b> {total:,}</div>
      <div><b>Extent:</b> {html.escape(extent_text)}</div>
      <div><b>Date range:</b> {html.escape(date_range)}</div>
      <div><b>Injury or fatal:</b> {severe:,} ({severe / total:.1%})</div>
      <div><b>Fatal crashes:</b> {fatal:,}</div>
      <div><b>Pedestrian crashes:</b> {int(df.get("PED_INVOLV", pd.Series(dtype=str)).eq("Y").sum()):,}</div>
      <div><b>Bicycle crashes:</b> {int(df.get("BIKE_INVOL", pd.Series(dtype=str)).eq("Y").sum()):,}</div>
      <div><b>Highest year:</b> {top_year} ({top_year_count:,})</div>
    </div>
    """
    map_obj.get_root().html.add_child(folium.Element(panel))


def add_legend(map_obj: folium.Map, crash_type_order: list[str]) -> None:
    rows = []
    labels = [
        ("Fatality Crash", SEVERITY_STYLE["Fatality Crash"]["fill"]),
        ("Personal Injury Crash", SEVERITY_STYLE["Personal Injury Crash"]["fill"]),
        ("Property Damage Only", SEVERITY_STYLE["Property Damage Only"]["fill"]),
    ]
    for label, color in labels:
        rows.append(
            "<div style='display: flex; align-items: center; gap: 7px; margin: 4px 0;'>"
            f"<span style='width: 11px; height: 11px; border-radius: 50%; background: {color}; "
            "border: 1px solid #334155; display: inline-block;'></span>"
            f"<span>{html.escape(label)}</span></div>"
        )
    type_rows = []
    for crash_type, color in zip(crash_type_order[:8], CRASH_TYPE_PALETTE):
        type_rows.append(
            "<div style='display: flex; align-items: center; gap: 7px; margin: 4px 0;'>"
            f"<span style='width: 11px; height: 11px; border-radius: 50%; background: {color}; "
            "border: 1px solid #334155; display: inline-block;'></span>"
            f"<span>{html.escape(crash_type)}</span></div>"
        )
    if len(crash_type_order) > 8:
        type_rows.append(f"<div style='color: #64748b;'>+{len(crash_type_order) - 8} more in layer control</div>")

    crash_type_section = ""
    if type_rows:
        crash_type_section = (
            "<div style='border-top: 1px solid #e2e8f0; margin-top: 8px; padding-top: 7px;'>"
            "<div style='font-weight: 700; margin-bottom: 5px;'>Crash type layers</div>"
            + "".join(type_rows)
            + "</div>"
        )

    legend = f"""
    <div style="
        position: fixed;
        bottom: 28px;
        right: 18px;
        z-index: 9999;
        background: rgba(255, 255, 255, 0.94);
        border: 1px solid #cbd5e1;
        border-radius: 8px;
        box-shadow: 0 2px 10px rgba(15, 23, 42, 0.18);
        padding: 10px 12px;
        font-family: Arial, sans-serif;
        font-size: 12px;">
      <div style="font-weight: 700; margin-bottom: 5px;">Severity</div>
      {''.join(rows)}
      <div style="border-top: 1px solid #e2e8f0; margin-top: 8px; padding-top: 7px;">
        Heatmap weight: PDO 1, injury 3, fatal 8
      </div>
      {crash_type_section}
    </div>
    """
    map_obj.get_root().html.add_child(folium.Element(legend))


def add_hotspot_grid(map_obj: folium.Map, df: pd.DataFrame) -> None:
    grid = (
        df.assign(lon_grid=df["map_lon"].round(3), lat_grid=df["map_lat"].round(3))
        .groupby(["lon_grid", "lat_grid"], as_index=False)
        .agg(total=("OBJECTID", "size"), severe=("map_is_severe", "sum"))
        .sort_values("total", ascending=False)
    )
    grid = grid[grid["total"] >= 10].copy()
    if grid.empty:
        return

    max_total = int(grid["total"].max())
    grid_group = folium.FeatureGroup(name="Hotspot grid, 0.001 degree cells", show=True)
    rank_group = folium.FeatureGroup(name="Top 10 hotspot labels", show=True)

    for rank, (_, row) in enumerate(grid.iterrows(), start=1):
        lon = float(row["lon_grid"])
        lat = float(row["lat_grid"])
        total = int(row["total"])
        severe = int(row["severe"])
        severe_rate = severe / total if total else 0
        intensity = total / max_total
        color = "#ef4444" if severe_rate >= 0.30 else "#f59e0b" if severe_rate >= 0.22 else "#22c55e"
        opacity = 0.12 + 0.32 * intensity
        bounds = [[lat - 0.0005, lon - 0.0005], [lat + 0.0005, lon + 0.0005]]
        folium.Rectangle(
            bounds=bounds,
            color=color,
            weight=1,
            fill=True,
            fill_color=color,
            fill_opacity=opacity,
            popup=folium.Popup(
                f"<b>Hotspot cell</b><br>Total: {total:,}<br>"
                f"Injury/fatal: {severe:,} ({severe_rate:.1%})<br>"
                f"Center: {lat:.3f}, {lon:.3f}",
                max_width=260,
            ),
            tooltip=f"{total:,} crashes | {severe_rate:.1%} injury/fatal",
        ).add_to(grid_group)

        if rank <= 10:
            folium.Marker(
                location=[lat, lon],
                icon=folium.DivIcon(
                    html=(
                        "<div style='background: #111827; color: white; border-radius: 8px; "
                        "border: 1px solid white; width: 24px; height: 24px; line-height: 24px; "
                        "text-align: center; font-size: 12px; font-weight: 700;'>"
                        f"{rank}</div>"
                    )
                ),
                tooltip=f"Rank {rank}: {total:,} crashes",
            ).add_to(rank_group)

    grid_group.add_to(map_obj)
    rank_group.add_to(map_obj)


def yes_mask(df: pd.DataFrame, column: str) -> pd.Series:
    if column not in df.columns:
        return pd.Series(False, index=df.index)
    return df[column].eq("Y")


def add_vulnerable_user_layers(map_obj: folium.Map, df: pd.DataFrame) -> None:
    ped_mask = yes_mask(df, "PED_INVOLV")
    bike_mask = yes_mask(df, "BIKE_INVOL")
    ped = df[ped_mask]
    bike = df[bike_mask]

    if not ped.empty:
        ped_group = folium.FeatureGroup(name=f"Pedestrian crashes ({len(ped)})", show=True)
        for _, row in ped.iterrows():
            add_vulnerable_user_marker(ped_group, row, "pedestrian")
        ped_group.add_to(map_obj)

    if not bike.empty:
        bike_group = folium.FeatureGroup(name=f"Bicycle crashes ({len(bike)})", show=True)
        for _, row in bike.iterrows():
            add_vulnerable_user_marker(bike_group, row, "bicycle")
        bike_group.add_to(map_obj)

    active = df[ped_mask | bike_mask]
    if not active.empty:
        active_heat = [
            [float(row["map_lat"]), float(row["map_lon"]), severity_weight(clean_text(row["map_severity"]))]
            for _, row in active.iterrows()
        ]
        plugins.HeatMap(
            active_heat,
            name="Pedestrian and bicycle heatmap",
            min_opacity=0.35,
            max_zoom=17,
            radius=22,
            blur=20,
            show=False,
        ).add_to(map_obj)


def add_crash_type_layers(map_obj: folium.Map, df: pd.DataFrame) -> list[str]:
    crash_type_counts = df["map_crash_type"].fillna("Unknown").astype(str).value_counts()
    crash_type_order = crash_type_counts.index.tolist()

    for crash_type in crash_type_order:
        type_df = df[df["map_crash_type"].eq(crash_type)]
        group = folium.FeatureGroup(name=f"Crash type: {crash_type} ({len(type_df)})", show=False)
        for _, row in type_df.iterrows():
            add_crash_type_marker(group, row, crash_type_order)
        group.add_to(map_obj)

    return crash_type_order


def build_map(
    df: pd.DataFrame,
    output: Path,
    bounds: tuple[float, float, float, float] | None = None,
) -> None:
    center = [float(df["map_lat"].mean()), float(df["map_lon"].mean())]
    map_obj = folium.Map(location=center, zoom_start=14, tiles=None, control_scale=True)

    folium.TileLayer("CartoDB Voyager", name="Bright street basemap", control=True).add_to(map_obj)
    folium.TileLayer("CartoDB positron", name="Light gray basemap", control=True).add_to(map_obj)
    folium.TileLayer("OpenStreetMap", name="OpenStreetMap", control=True).add_to(map_obj)

    heat_data = [
        [float(row["map_lat"]), float(row["map_lon"]), severity_weight(clean_text(row["map_severity"]))]
        for _, row in df.iterrows()
    ]
    plugins.HeatMap(
        heat_data,
        name="Weighted heatmap",
        min_opacity=0.16,
        max_zoom=17,
        radius=18,
        blur=20,
        show=True,
    ).add_to(map_obj)

    cluster = plugins.MarkerCluster(name="All crashes, clustered", show=True)
    for _, row in df.iterrows():
        add_circle_marker(cluster, row)
    cluster.add_to(map_obj)

    severe_group = folium.FeatureGroup(name="Injury and fatal crashes", show=False)
    for _, row in df[df["map_is_severe"]].iterrows():
        add_circle_marker(severe_group, row, radius_scale=1.15)
    severe_group.add_to(map_obj)

    add_vulnerable_user_layers(map_obj, df)

    for severity in sorted(df["map_severity"].dropna().unique()):
        group = folium.FeatureGroup(name=f"Severity: {severity}", show=False)
        for _, row in df[df["map_severity"].eq(severity)].iterrows():
            add_circle_marker(group, row)
        group.add_to(map_obj)

    for year in sorted(int(y) for y in df["map_year"].dropna().unique()):
        group = folium.FeatureGroup(name=f"Year: {year}", show=False)
        for _, row in df[df["map_year"].eq(year)].iterrows():
            add_circle_marker(group, row)
        group.add_to(map_obj)

    crash_type_order = add_crash_type_layers(map_obj, df)

    add_hotspot_grid(map_obj, df)
    add_summary_panel(map_obj, df, bounds)
    add_legend(map_obj, crash_type_order)

    plugins.Fullscreen(position="topright").add_to(map_obj)
    plugins.MeasureControl(position="topleft", primary_length_unit="meters").add_to(map_obj)
    plugins.MiniMap(toggle_display=True, position="bottomleft").add_to(map_obj)
    plugins.MousePosition(
        position="bottomright",
        separator=", ",
        prefix="Lat, Lon:",
        num_digits=5,
    ).add_to(map_obj)

    fit_bounds = [
        [float(df["map_lat"].min()), float(df["map_lon"].min())],
        [float(df["map_lat"].max()), float(df["map_lon"].max())],
    ]
    map_obj.fit_bounds(fit_bounds, padding=(24, 24))
    folium.LayerControl(collapsed=False).add_to(map_obj)

    output.parent.mkdir(parents=True, exist_ok=True)
    map_obj.save(str(output))


def main() -> int:
    args = parse_args()
    bounds = None if args.all_records else normalize_bounds(*args.bounds)
    df = prepare_frame(shapefile_to_frame(args.input))
    df = filter_to_bounds(df, bounds)
    if df.empty:
        extent = f" within bounds ({format_bounds(bounds)})" if bounds else ""
        raise SystemExit(f"No usable point records found{extent}.")
    build_map(df, args.output, bounds)
    print(f"Wrote {args.output.resolve()}")
    print(f"Records: {len(df):,}")
    if bounds:
        print(f"Bounds: {format_bounds(bounds)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
