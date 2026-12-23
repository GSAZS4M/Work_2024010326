"""Week 4 Task 1: compute the camera heading and build the site/waypoint files.

The example uses the standard map-frame convention: x to the right, y upward,
0 degrees along +x, and positive angles measured counter-clockwise.  The camera
is aligned with the vehicle front, so the camera direction is the direction of
(device - parking point).

Run from the Week4 project root with Python 3 and the packages in README.md:
    python code/calculate_yaw.py

The valid original YAML files are written to doc/; the overview is written to
imgs/.  No other output directory is created.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")  # Deterministic file output; no interactive window needed.
import matplotlib.pyplot as plt
from matplotlib.patches import Arc, FancyArrowPatch, Rectangle
import yaml


ROOT = Path(__file__).resolve().parents[1]
MAP_ID = "map_a"
DOC_DIR = ROOT / "doc"
IMG_DIR = ROOT / "imgs"
SITE_FILE = DOC_DIR / "site.yaml"
WAYPOINTS_FILE = DOC_DIR / "waypoints.yaml"
OVERVIEW_FILE = IMG_DIR / "map_overview.png"

# Example parameters selected for this run (metres in the map frame).
BOUNDS = {"xmin": 2.0, "xmax": 12.0, "ymin": 1.5, "ymax": 9.5}
PARKING = {"name": "inspection_point_1", "x": 4.0, "y": 2.5}
DEVICE = {"x": 8.0, "y": 5.5}


def compute_yaw(
    parking_x: float, parking_y: float, device_x: float, device_y: float
) -> tuple[float, float, float, float]:
    """Return (dx, dy, yaw_rad, yaw_deg) with yaw = atan2(dy, dx)."""
    values = (parking_x, parking_y, device_x, device_y)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Coordinates must be finite numbers")
    dx = device_x - parking_x
    dy = device_y - parking_y
    if dx == 0 or dy == 0:
        raise ValueError("This example requires both dx and dy to be non-zero")
    if abs(dx) == abs(dy):
        raise ValueError("This example requires |dx| != |dy|")
    yaw_rad = math.atan2(dy, dx)
    yaw_deg = math.degrees(yaw_rad)
    return dx, dy, yaw_rad, yaw_deg


def write_configs(yaw_deg: float) -> tuple[dict[str, Any], dict[str, Any]]:
    """Write the two valid original YAML files to the prescribed doc folder."""
    DOC_DIR.mkdir(parents=True, exist_ok=True)

    # Insertion order is intentional and makes the generated YAML easy to read.
    site_data: dict[str, Any] = {
        "map_id": MAP_ID,
        "bounds": {
            "xmin": BOUNDS["xmin"],
            "xmax": BOUNDS["xmax"],
            "ymin": BOUNDS["ymin"],
            "ymax": BOUNDS["ymax"],
        },
        "device": {"x": DEVICE["x"], "y": DEVICE["y"]},
    }
    waypoints_data: dict[str, Any] = {
        "frame": "map",
        "points": [
            {
                "name": PARKING["name"],
                "x": PARKING["x"],
                "y": PARKING["y"],
                "yaw": yaw_deg,
            }
        ],
    }

    SITE_FILE.write_text(
        yaml.safe_dump(site_data, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    WAYPOINTS_FILE.write_text(
        yaml.safe_dump(waypoints_data, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    return site_data, waypoints_data


def draw_overview(dx: float, dy: float, yaw_deg: float) -> None:
    """Draw a dimensioned top view with the heading arrow P1 -> D1."""
    OVERVIEW_FILE.parent.mkdir(parents=True, exist_ok=True)

    xmin, xmax = BOUNDS["xmin"], BOUNDS["xmax"]
    ymin, ymax = BOUNDS["ymin"], BOUNDS["ymax"]
    width, height = xmax - xmin, ymax - ymin
    px, py = PARKING["x"], PARKING["y"]
    device_x, device_y = DEVICE["x"], DEVICE["y"]

    fig, ax = plt.subplots(figsize=(11.6, 8.8), dpi=160)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("#fbfdff")
    ax.set_xlim(-1.25, 13.95)
    ax.set_ylim(-1.15, 10.75)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xticks(range(-1, 14))
    ax.set_yticks(range(-1, 11))
    ax.tick_params(labelsize=9.5, colors="#334155")
    ax.grid(True, which="major", color="#cbd5e1", linestyle=":", linewidth=0.9, alpha=0.85)
    ax.set_axisbelow(True)
    for spine in ax.spines.values():
        spine.set_color("#94a3b8")

    fig.suptitle(
        f"Week 4 Task 1 | Site {MAP_ID}: parking area and inspection heading",
        fontsize=18,
        fontweight="bold",
        color="#0f172a",
        y=0.977,
    )
    ax.set_title(
        "Top view, dimensions in metres | map frame: 0 deg along +x, counter-clockwise positive",
        fontsize=10.8,
        color="#475569",
        pad=23,
    )
    ax.set_xlabel("x / m   (+x to the right)", fontsize=11, labelpad=8)
    ax.set_ylabel("y / m   (+y upward)", fontsize=11, labelpad=8)

    # Map-frame origin and positive coordinate directions.
    ax.annotate(
        "",
        xy=(1.58, 0.0),
        xytext=(0.0, 0.0),
        arrowprops={"arrowstyle": "-|>", "lw": 1.8, "color": "#111827", "shrinkA": 0, "shrinkB": 0},
        zorder=7,
    )
    ax.annotate(
        "",
        xy=(0.0, 1.42),
        xytext=(0.0, 0.0),
        arrowprops={"arrowstyle": "-|>", "lw": 1.8, "color": "#111827", "shrinkA": 0, "shrinkB": 0},
        zorder=7,
    )
    ax.scatter([0.0], [0.0], s=42, color="#111827", zorder=8)
    ax.text(1.68, 0.0, "+x", fontsize=11.5, fontweight="bold", va="center", color="#111827")
    ax.text(0.0, 1.53, "+y", fontsize=11.5, fontweight="bold", ha="center", color="#111827")
    ax.text(-0.17, -0.36, "origin O (0, 0)", fontsize=10, color="#111827", ha="right")

    # Rectangular parking boundary, read from the same BOUNDS used for site.yaml.
    ax.add_patch(
        Rectangle(
            (xmin, ymin),
            width,
            height,
            facecolor="#dbeafe",
            edgecolor="#1d4ed8",
            linewidth=2.4,
            alpha=0.55,
            zorder=1,
        )
    )
    ax.text(
        xmin + 0.20,
        ymax - 0.26,
        "Parking-area boundary (site.yaml bounds)\n"
        f"{xmin:.1f} <= x <= {xmax:.1f} m;  {ymin:.1f} <= y <= {ymax:.1f} m",
        ha="left",
        va="top",
        fontsize=10.3,
        linespacing=1.45,
        color="#1e3a8a",
        fontweight="bold",
        zorder=4,
    )

    # Dimension line above the rectangle: width.
    for x_value in (xmin, xmax):
        ax.plot([x_value, x_value], [ymax + 0.03, ymax + 0.59], color="#64748b", lw=1.0, zorder=3)
    ax.add_patch(
        FancyArrowPatch(
            (xmin, ymax + 0.45),
            (xmax, ymax + 0.45),
            arrowstyle="<->",
            mutation_scale=12,
            linewidth=1.3,
            color="#475569",
            shrinkA=0,
            shrinkB=0,
            zorder=4,
        )
    )
    ax.text(
        (xmin + xmax) / 2,
        ymax + 0.59,
        f"width = {width:.1f} m",
        ha="center",
        va="bottom",
        fontsize=11,
        color="#334155",
        fontweight="bold",
    )

    # Dimension line to the right of the rectangle: height.
    for y_value in (ymin, ymax):
        ax.plot([xmax + 0.03, xmax + 0.72], [y_value, y_value], color="#64748b", lw=1.0, zorder=3)
    ax.add_patch(
        FancyArrowPatch(
            (xmax + 0.55, ymin),
            (xmax + 0.55, ymax),
            arrowstyle="<->",
            mutation_scale=12,
            linewidth=1.3,
            color="#475569",
            shrinkA=0,
            shrinkB=0,
            zorder=4,
        )
    )
    ax.text(
        xmax + 0.83,
        (ymin + ymax) / 2,
        f"height = {height:.1f} m",
        ha="center",
        va="center",
        rotation=90,
        fontsize=11,
        color="#334155",
        fontweight="bold",
    )

    # +x reference ray from the parking point and the positive-yaw arc.
    reference_length = 2.10
    ax.plot(
        [px, px + reference_length],
        [py, py],
        linestyle="--",
        linewidth=1.5,
        color="#475569",
        zorder=4,
    )
    ax.text(
        px + reference_length / 2,
        py - 0.21,
        "+x reference at parking point",
        ha="center",
        va="top",
        fontsize=9.2,
        color="#475569",
    )
    arc_radius = 1.35
    ax.add_patch(
        Arc(
            (px, py),
            width=2 * arc_radius,
            height=2 * arc_radius,
            theta1=0.0,
            theta2=yaw_deg,
            color="#7c3aed",
            linewidth=2.3,
            zorder=5,
        )
    )
    middle_angle = math.radians(yaw_deg / 2)
    label_radius = arc_radius + 0.30
    ax.text(
        px + label_radius * math.cos(middle_angle),
        py + label_radius * math.sin(middle_angle),
        f"yaw = {yaw_deg:.6f} deg",
        ha="left",
        va="center",
        fontsize=11.5,
        fontweight="bold",
        color="#6d28d9",
        zorder=8,
    )

    # Parking point (green circle) and device (orange square) are both strictly inside the bounds.
    ax.scatter(
        [px],
        [py],
        s=150,
        marker="o",
        color="#16a34a",
        edgecolor="white",
        linewidth=1.5,
        zorder=9,
    )
    ax.text(
        px - 0.19,
        py + 0.16,
        f"P1: parking point\n({px:.1f}, {py:.1f}) m",
        ha="right",
        va="bottom",
        fontsize=10.3,
        fontweight="bold",
        color="#166534",
        zorder=9,
    )
    ax.scatter(
        [device_x],
        [device_y],
        s=165,
        marker="s",
        color="#f97316",
        edgecolor="#7c2d12",
        linewidth=1.2,
        zorder=9,
    )
    ax.text(
        device_x + 0.24,
        device_y,
        f"D1: device\n({device_x:.1f}, {device_y:.1f}) m",
        ha="left",
        va="center",
        fontsize=10.3,
        fontweight="bold",
        color="#9a3412",
        zorder=9,
    )

    # The arrow tail leaves P1 and the head lands at D1: camera forward = device - parking.
    ax.add_patch(
        FancyArrowPatch(
            (px, py),
            (device_x, device_y),
            arrowstyle="-|>",
            mutation_scale=24,
            linewidth=2.8,
            color="#dc2626",
            shrinkA=8,
            shrinkB=10,
            zorder=8,
        )
    )
    # Put a short caption along the upper part of the arrow, away from P1 and the yaw arc.
    caption_fraction = 0.67
    ax.text(
        px + caption_fraction * dx - 0.13,
        py + caption_fraction * dy + 0.17,
        "P1 -> D1: camera forward",
        rotation=yaw_deg,
        rotation_mode="anchor",
        ha="center",
        va="bottom",
        fontsize=10.0,
        fontweight="bold",
        color="#b91c1c",
        zorder=10,
    )

    # Compact calculation record in a banner below the map, so it covers no plotted labels.
    calculation = (
        "Direction = device - parking\n"
        f"dx = {device_x:.1f} - {px:.1f} = {dx:+.1f} m    "
        f"dy = {device_y:.1f} - {py:.1f} = {dy:+.1f} m    "
        f"yaw = atan2({dy:+.1f}, {dx:+.1f}) = {yaw_deg:.6f} deg"
    )

    ax.text(
        0.016,
        0.981,
        f"map_id: {MAP_ID}\nframe: map\nunits: metres",
        transform=ax.transAxes,
        ha="left",
        va="top",
        fontsize=10.2,
        family="DejaVu Sans Mono",
        linespacing=1.5,
        color="#0f172a",
        bbox={"boxstyle": "round,pad=0.52", "facecolor": "#f8fafc", "edgecolor": "#64748b", "linewidth": 1.0},
        zorder=12,
    )

    fig.tight_layout(rect=(0.004, 0.004, 0.996, 0.957))
    fig.subplots_adjust(bottom=0.155)
    fig.text(
        0.5,
        0.022,
        calculation,
        ha="center",
        va="bottom",
        fontsize=10.4,
        family="DejaVu Sans Mono",
        color="#1e293b",
        linespacing=1.55,
        bbox={"boxstyle": "round,pad=0.62", "facecolor": "#fffbeb", "edgecolor": "#d97706", "linewidth": 1.2},
    )
    fig.savefig(OVERVIEW_FILE, format="png", dpi=160, facecolor="white")
    plt.close(fig)


def load_yaml(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as stream:
        return yaml.safe_load(stream)


def main() -> None:
    dx, dy, yaw_rad, yaw_deg = compute_yaw(
        PARKING["x"], PARKING["y"], DEVICE["x"], DEVICE["y"]
    )

    print(f"map_id: {MAP_ID}")
    print(f"parking point: {PARKING['name']} ({PARKING['x']:.1f}, {PARKING['y']:.1f}) m")
    print(f"device: ({DEVICE['x']:.1f}, {DEVICE['y']:.1f}) m")
    print(f"dx = device.x - parking.x = {DEVICE['x']:.1f} - {PARKING['x']:.1f} = {dx:+.1f} m")
    print(f"dy = device.y - parking.y = {DEVICE['y']:.1f} - {PARKING['y']:.1f} = {dy:+.1f} m")
    print(f"yaw_rad = atan2({dy:.1f}, {dx:.1f}) = {yaw_rad:.15f} rad")
    print(f"yaw_deg = degrees(yaw_rad) = {yaw_deg:.15f} deg")

    write_configs(yaw_deg)
    draw_overview(dx, dy, yaw_deg)

    # Read the files back from disk: this is a round-trip check, not Task 2 validation.
    loaded_site = load_yaml(SITE_FILE)
    loaded_waypoints = load_yaml(WAYPOINTS_FILE)
    point = loaded_waypoints["points"][0]
    readback_dx = loaded_site["device"]["x"] - point["x"]
    readback_dy = loaded_site["device"]["y"] - point["y"]
    readback_rad = math.atan2(readback_dy, readback_dx)
    readback_deg = math.degrees(readback_rad)

    assert loaded_site["map_id"] == MAP_ID
    assert loaded_waypoints["frame"] == "map"
    assert len(loaded_waypoints["points"]) == 1
    assert point["name"] == PARKING["name"] and bool(point["name"])
    assert (readback_dx, readback_dy) == (dx, dy)
    assert math.isclose(readback_rad, yaw_rad, rel_tol=0.0, abs_tol=1e-15)
    assert math.isclose(readback_deg, yaw_deg, rel_tol=0.0, abs_tol=1e-12)
    assert math.isclose(readback_deg, float(point["yaw"]), rel_tol=0.0, abs_tol=1e-12)
    assert math.isclose(yaw_deg, math.degrees(math.asin(3.0 / 5.0)), rel_tol=0.0, abs_tol=1e-12)

    print("\n--- site.yaml (read back with yaml.safe_load) ---")
    print(SITE_FILE.read_text(encoding="utf-8").rstrip())
    print("\n--- waypoints.yaml (read back with yaml.safe_load) ---")
    print(WAYPOINTS_FILE.read_text(encoding="utf-8").rstrip())
    print("\n--- verification ---")
    print(f"loaded site type={type(loaded_site).__name__}, waypoints type={type(loaded_waypoints).__name__}")
    print(f"readback dx={readback_dx:+.1f} m, dy={readback_dy:+.1f} m")
    print(f"readback yaw={readback_deg:.15f} deg; difference from computed={abs(readback_deg - yaw_deg):.1e} deg")
    print(f"overview: {OVERVIEW_FILE} ({OVERVIEW_FILE.stat().st_size} bytes)")
    print("TASK1_OK")


if __name__ == "__main__":
    main()
