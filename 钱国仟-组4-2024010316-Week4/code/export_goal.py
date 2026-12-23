"""Week 4 Task 3: export pure-yaw goals and draw the direction comparison.

The ONLY input pose is the validated legal original under doc/ (map_a).
Export is refused if Task 2 validation fails or a protected original changes.
Both goals are written separately so the deliberately wrong orientation can
never overwrite the correct one.

Run from the Week4 root:
    python code/export_goal.py

Outputs:
    doc/goal_preview.json               correct goal for the next step
    doc/goal_wrong_orientation.json     legal-position wrong-orientation negative
    imgs/direction_comparison.png       same-scale two-panel direction figure

Independent disk readback and goal_readback.png are provided by readback.py.
Detailed process notes live in doc/实验过程记录.md, not in a generated extra file.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import sys
from dataclasses import dataclass, field
from datetime import datetime
from importlib.metadata import version as package_version
from pathlib import Path
from typing import Any

import yaml

from validate_config import ValidationResult, is_real_number, validate_pair


ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = ROOT / "doc"
DEFAULT_GOAL_PATH = ROOT / "doc" / "goal_preview.json"
DEFAULT_WRONG_GOAL_PATH = ROOT / "doc" / "goal_wrong_orientation.json"
DEFAULT_FIGURE_PATH = ROOT / "imgs" / "direction_comparison.png"

# Baseline from the start of Task 2; used to prove we still use the legal originals.
EXPECTED_SOURCE_SHA256 = {
    "site.yaml": "a31f7689c8e39665f1b7ee34f6ab2868375179a7e308c7e1453e969fc47788ca",
    "waypoints.yaml": "80411c0f525818bca3406107370a3ebbd831b75439b60068f260436bc3ddc548",
}

WRONG_YAW_OFFSET_DEG = 70.0
QUATERNION_NORM_TOLERANCE = 1e-9
HEADING_TOLERANCE_DEG = 1.0
TOP_LEVEL_FIELDS = ("name", "frame_id", "position", "orientation")
POSITION_FIELDS = ("x", "y", "z")
ORIENTATION_FIELDS = ("x", "y", "z", "w")


@dataclass(frozen=True)
class SourcePose:
    map_id: str
    frame_id: str
    name: str
    x: float
    y: float
    z: float
    yaw_deg: float
    bounds: dict[str, float]
    device_x: float
    device_y: float
    device_bearing_deg: float


@dataclass(frozen=True)
class ReadbackCheck:
    code: str
    item: str
    passed: bool
    detail: str

    @property
    def status(self) -> str:
        return "PASS" if self.passed else "FAIL"


@dataclass
class GoalAnalysis:
    label: str
    path: Path
    goal: dict[str, Any]
    checks: list[ReadbackCheck] = field(default_factory=list)
    norm: float | None = None
    norm_error: float | None = None
    recovered_rad: float | None = None
    recovered_deg: float | None = None
    heading_error_deg: float | None = None
    design_yaw_deg: float = 0.0
    device_bearing_deg: float = 0.0
    verdict: str = "NOT_EVALUATED"
    tolerance_deg: float = HEADING_TOLERANCE_DEG

    @property
    def all_checks_passed(self) -> bool:
        return all(check.passed for check in self.checks)

    @property
    def normalized(self) -> bool:
        return self.norm_error is not None and self.norm_error <= QUATERNION_NORM_TOLERANCE

    @property
    def abs_heading_error_deg(self) -> float | None:
        return None if self.heading_error_deg is None else abs(self.heading_error_deg)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def display_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def wrap_degrees(angle_deg: float) -> float:
    """Fold an angle difference into [-180, 180) using whole turns (360 deg)."""
    return (angle_deg + 180.0) % 360.0 - 180.0


def pure_yaw_quaternion(yaw_deg: float) -> tuple[float, float, float, float]:
    """Return (x, y, z, w) for a rotation around +z by yaw_deg degrees."""
    theta = math.radians(yaw_deg)
    return (0.0, 0.0, math.sin(theta / 2.0), math.cos(theta / 2.0))


def load_validated_source() -> tuple[ValidationResult, SourcePose]:
    """Re-run Task 2 validation on the original pair and read the legal pose."""
    site_file = SOURCE_DIR / "site.yaml"
    waypoints_file = SOURCE_DIR / "waypoints.yaml"

    validation = validate_pair(site_file, waypoints_file, expected_map_id="map_a")
    if not validation.passed:
        details = "; ".join(f"[{check.code}] {check.detail}" for check in validation.errors)
        raise RuntimeError(f"Task 2 validation failed for the original configuration: {details}")
    if not (validation.file_passed("S") and validation.file_passed("W")):
        raise RuntimeError("Task 2 validation did not pass for both original files")
    if not (validation.count("SKIP") == 0 and validation.count("PASS") == 24):
        raise RuntimeError("Original validation record is not the expected complete PASS result")

    # Guard against accidentally using one of the deliberately invalid copies.
    for name, expected_hash in EXPECTED_SOURCE_SHA256.items():
        actual_hash = sha256_file(SOURCE_DIR / name)
        if actual_hash != expected_hash:
            raise RuntimeError(
                f"Protected original {display_path(SOURCE_DIR / name)} hash changed: "
                f"expected {expected_hash}, got {actual_hash}"
            )

    site = yaml.safe_load(site_file.read_text(encoding="utf-8"))
    waypoints = yaml.safe_load(waypoints_file.read_text(encoding="utf-8"))
    point = waypoints["points"][0]
    bounds = {key: float(site["bounds"][key]) for key in ("xmin", "xmax", "ymin", "ymax")}
    device_x = float(site["device"]["x"])
    device_y = float(site["device"]["y"])
    px = float(point["x"])
    py = float(point["y"])
    bearing = math.degrees(math.atan2(device_y - py, device_x - px))

    return validation, SourcePose(
        map_id=str(site["map_id"]),
        frame_id=str(waypoints["frame"]),
        name=str(point["name"]),
        x=px,
        y=py,
        z=0.0,
        yaw_deg=float(point["yaw"]),
        bounds=bounds,
        device_x=device_x,
        device_y=device_y,
        device_bearing_deg=bearing,
    )


def build_goal(source: SourcePose, yaw_deg: float) -> dict[str, Any]:
    """Build the goal mapping and compute its orientation from the given yaw."""
    qx, qy, qz, qw = pure_yaw_quaternion(yaw_deg)
    return {
        "name": source.name,
        "frame_id": source.frame_id,
        "position": {"x": source.x, "y": source.y, "z": 0.0},
        "orientation": {"x": qx, "y": qy, "z": qz, "w": qw},
    }


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")


def read_goal_from_disk(
    path: Path,
    label: str,
    source: SourcePose,
    design_yaw_deg: float,
    tolerance_deg: float = HEADING_TOLERANCE_DEG,
) -> GoalAnalysis:
    """Reopen the JSON file and recover yaw ONLY from its stored quaternion."""
    goal = json.loads(path.read_text(encoding="utf-8"))
    checks: list[ReadbackCheck] = []

    def record(code: str, item: str, passed: bool, detail: str) -> bool:
        checks.append(ReadbackCheck(code, item, passed, detail))
        return passed

    analysis = GoalAnalysis(
        label=label,
        path=path,
        goal=goal,
        design_yaw_deg=design_yaw_deg,
        device_bearing_deg=source.device_bearing_deg,
        tolerance_deg=tolerance_deg,
    )

    is_object = record("R01", "JSON 可重新读取且顶层为对象（object）", isinstance(goal, dict), f"json.loads 返回 {type(goal).__name__}")
    if not is_object:
        analysis.checks = checks
        return analysis

    actual_keys = list(goal.keys())
    record(
        "R02",
        "顶层字段为 name、frame_id、position、orientation",
        tuple(actual_keys) == TOP_LEVEL_FIELDS,
        f"实际顺序/字段: {actual_keys}",
    )

    name = goal.get("name")
    record(
        "R03",
        "name 为非空字符串且与合法源点位一致",
        isinstance(name, str) and bool(name.strip()) and name == source.name,
        f"name={name!r}；源点位 {source.name!r}",
    )

    frame_id = goal.get("frame_id")
    record(
        "R04",
        "frame_id 为非空字符串且等于源 frame",
        isinstance(frame_id, str) and bool(frame_id.strip()) and frame_id == source.frame_id,
        f"frame_id={frame_id!r}；源 frame={source.frame_id!r}",
    )

    position = goal.get("position")
    position_is_mapping = isinstance(position, dict)
    record(
        "R05",
        "position 为对象且字段为 x、y、z",
        position_is_mapping and tuple(position.keys()) == POSITION_FIELDS,
        f"position={position!r}",
    )
    position_numeric = False
    if position_is_mapping:
        position_numeric = record(
            "R06",
            "position.x、y、z 为有限实数",
            all(is_real_number(position.get(key)) for key in POSITION_FIELDS),
            ", ".join(f"{key}={position.get(key)!r}" for key in POSITION_FIELDS),
        )
    else:
        record("R06", "position.x、y、z 为有限实数", False, "position 不是对象")

    if position_numeric and isinstance(position, dict):
        px = float(position["x"])
        py = float(position["y"])
        pz = float(position["z"])
        record("R07", "position.z 等于 0", pz == 0.0, f"z={pz!r}")
        record(
            "R08",
            "position.x、y 与合法原始停车点一致",
            px == source.x and py == source.y,
            f"goal=({px!r}, {py!r}) m；源点位=({source.x!r}, {source.y!r}) m",
        )
        b = source.bounds
        inside = b["xmin"] <= px <= b["xmax"] and b["ymin"] <= py <= b["ymax"]
        record(
            "R09",
            "位置 (x, y) 位于停车区闭区间内（位置合法）",
            inside,
            f"({px!r}, {py!r}) 在 x∈[{b['xmin']!r}, {b['xmax']!r}]、y∈[{b['ymin']!r}, {b['ymax']!r}] 内"
            if inside
            else f"({px!r}, {py!r}) 越界",
        )
    else:
        record("R07", "position.z 等于 0", False, "position 数值字段不可用")
        record("R08", "position.x、y 与合法原始停车点一致", False, "position 数值字段不可用")
        record("R09", "位置 (x, y) 位于停车区闭区间内（位置合法）", False, "position 数值字段不可用")

    orientation = goal.get("orientation")
    orientation_is_mapping = isinstance(orientation, dict)
    record(
        "R10",
        "orientation 为对象且字段为 x、y、z、w",
        orientation_is_mapping and tuple(orientation.keys()) == ORIENTATION_FIELDS,
        f"orientation={orientation!r}",
    )
    orientation_numeric = False
    if orientation_is_mapping:
        orientation_numeric = record(
            "R11",
            "orientation.x、y、z、w 为有限实数",
            all(is_real_number(orientation.get(key)) for key in ORIENTATION_FIELDS),
            ", ".join(f"{key}={orientation.get(key)!r}" for key in ORIENTATION_FIELDS),
        )
    else:
        record("R11", "orientation.x、y、z、w 为有限实数", False, "orientation 不是对象")

    if orientation_numeric and isinstance(orientation, dict):
        qx = float(orientation["x"])
        qy = float(orientation["y"])
        qz = float(orientation["z"])
        qw = float(orientation["w"])
        record(
            "R12",
            "纯偏航四元数：x=0 且 y=0",
            qx == 0.0 and qy == 0.0,
            f"x={qx!r}, y={qy!r}",
        )
        norm = math.sqrt(qx * qx + qy * qy + qz * qz + qw * qw)
        norm_error = abs(norm - 1.0)
        analysis.norm = norm
        analysis.norm_error = norm_error
        record(
            "R13",
            "四元数已归一化：| ||q|| - 1 | <= 1e-9",
            norm_error <= QUATERNION_NORM_TOLERANCE,
            f"||q||={norm!r}；|norm-1|={norm_error:.6e} ≤ {QUATERNION_NORM_TOLERANCE:.0e}",
        )

        # Crucial: recover heading from the numeric quaternion read back from disk.
        recovered_rad = 2.0 * math.atan2(qz, qw)
        recovered_deg = math.degrees(recovered_rad)
        analysis.recovered_rad = recovered_rad
        analysis.recovered_deg = recovered_deg
        # Signed shortest whole-turn difference between recovered heading and the
        # direction from P1 to D1, computed from site/waypoint coordinates.
        heading_error = wrap_degrees(recovered_deg - source.device_bearing_deg)
        analysis.heading_error_deg = heading_error
        analysis.verdict = "MATCH" if abs(heading_error) <= tolerance_deg else "DEVIATION_DETECTED"
    else:
        record("R12", "纯偏航四元数：x=0 且 y=0", False, "orientation 数值字段不可用")
        record("R13", "四元数已归一化：| ||q|| - 1 | <= 1e-9", False, "orientation 数值字段不可用")

    analysis.checks = checks
    return analysis


def plot_direction_comparison(
    source: SourcePose,
    correct: GoalAnalysis,
    wrong: GoalAnalysis,
    figure_path: Path,
) -> None:
    """Draw device direction and recovered heading together for both goals."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import Arc, FancyArrowPatch, Rectangle

    if correct.recovered_rad is None or wrong.recovered_rad is None:
        raise RuntimeError("Cannot draw heading arrows without quaternion-recovered angles")

    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "axes.edgecolor": "#64748b",
            "axes.linewidth": 1.0,
        }
    )
    fig, axes = plt.subplots(1, 2, figsize=(18.8, 11.2), dpi=160)
    fig.subplots_adjust(left=0.045, right=0.985, bottom=0.235, top=0.86, wspace=0.105)
    fig.patch.set_facecolor("white")

    fig.suptitle(
        "Week 4 Task 3  |  Recover vehicle heading from the goal quaternion",
        x=0.5,
        y=0.975,
        fontsize=21,
        fontweight="bold",
        color="#0f172a",
    )
    fig.text(
        0.5,
        0.931,
        "Blue = device direction (P1 → D1)     Red = vehicle heading recovered from JSON via θ = 2·atan2(z, w)     Δ = wrapped(recovered − device)",
        ha="center",
        va="center",
        fontsize=11.6,
        color="#334155",
    )

    px, py = source.x, source.y
    dx_device = source.device_x - px
    dy_device = source.device_y - py
    b = source.bounds
    width = b["xmax"] - b["xmin"]
    height = b["ymax"] - b["ymin"]
    heading_length = 4.35
    radius_arc = 2.25

    panels = [
        (
            axes[0],
            correct,
            "A  |  Correct goal  ·  goal_preview.json",
            "#047857",
            "#ecfdf5",
            "#a7f3d0",
        ),
        (
            axes[1],
            wrong,
            "B  |  Wrong-orientation copy  ·  goal_wrong_orientation.json",
            "#b91c1c",
            "#fef2f2",
            "#fca5a5",
        ),
    ]

    for ax, analysis, title, accent, card_face, card_edge in panels:
        ax.set_facecolor("#f8fafc")
        ax.set_axisbelow(True)
        ax.grid(True, linestyle=":", linewidth=0.9, color="#94a3b8", alpha=0.55, zorder=0)

        boundary = Rectangle(
            (b["xmin"], b["ymin"]),
            width,
            height,
            facecolor="#dbeafe",
            edgecolor="#2563eb",
            linewidth=2.1,
            zorder=1,
        )
        ax.add_patch(boundary)
        ax.text(
            b["xmin"] + 0.24,
            b["ymax"] - 0.30,
            "Parking boundary:   "
            f"x ∈ [{b['xmin']:.1f}, {b['xmax']:.1f}] m   |   y ∈ [{b['ymin']:.1f}, {b['ymax']:.1f}] m",
            ha="left",
            va="top",
            fontsize=10.4,
            fontweight="bold",
            color="#1e40af",
            zorder=11,
        )

        # Fixed map reference axis at P1, so the angle is visibly measured from +x.
        ref_length = 3.75
        ax.add_patch(
            FancyArrowPatch(
                (px, py),
                (px + ref_length, py),
                arrowstyle="->",
                mutation_scale=15,
                linewidth=1.35,
                linestyle=(0, (5, 3)),
                color="#475569",
                shrinkA=10,
                shrinkB=0,
                zorder=4,
            )
        )
        ax.text(
            px + 1.78,
            py - 0.24,
            "+x reference at P1",
            ha="left",
            va="top",
            fontsize=9.5,
            color="#475569",
            zorder=11,
        )

        # Device direction: direct vector from parking point P1 to device D1.
        ax.add_patch(
            FancyArrowPatch(
                (px, py),
                (source.device_x, source.device_y),
                arrowstyle="-|>",
                mutation_scale=36,
                linewidth=7.2,
                color="#2563eb",
                alpha=0.46,
                shrinkA=12,
                shrinkB=13,
                zorder=5,
                joinstyle="miter",
            )
        )

        # Vehicle heading: unit direction recovered from the stored quaternion.
        heading_rad = analysis.recovered_rad
        assert heading_rad is not None
        hx = px + heading_length * math.cos(heading_rad)
        hy = py + heading_length * math.sin(heading_rad)
        ax.add_patch(
            FancyArrowPatch(
                (px, py),
                (hx, hy),
                arrowstyle="-|>",
                mutation_scale=25,
                linewidth=3.0,
                color="#dc2626",
                shrinkA=13,
                shrinkB=2,
                zorder=7,
                joinstyle="miter",
            )
        )

        # Markers and point labels.
        ax.scatter([px], [py], s=255, marker="o", color="#22c55e", edgecolors="#14532d", linewidths=1.8, zorder=13)
        ax.scatter(
            [source.device_x],
            [source.device_y],
            s=250,
            marker="s",
            color="#f97316",
            edgecolors="#7c2d12",
            linewidths=1.8,
            zorder=13,
        )
        ax.text(
            px,
            py - 0.29,
            f"P1 parking\n({px:.1f}, {py:.1f}) m",
            ha="center",
            va="top",
            fontsize=10.4,
            fontweight="bold",
            color="#166534",
            zorder=14,
            linespacing=1.22,
        )
        ax.text(
            source.device_x + 0.28,
            source.device_y,
            f"D1 device\n({source.device_x:.1f}, {source.device_y:.1f}) m",
            ha="left",
            va="center",
            fontsize=10.4,
            fontweight="bold",
            color="#9a3412",
            zorder=14,
            linespacing=1.22,
        )

        # Wrong-heading panel: show the short signed rotation from device to heading.
        if analysis.label == "wrong":
            recovery_deg = analysis.recovered_deg
            assert recovery_deg is not None
            # Shortest-turn arc. Here device=36.87 deg, wrong=106.87 deg, so the
            # counter-clockwise arc from device to wrong is exactly the +70 deg error.
            arc_low = source.device_bearing_deg
            arc_high = recovery_deg
            if arc_high < arc_low:
                arc_low, arc_high = arc_high, arc_low
            ax.add_patch(
                Arc(
                    (px, py),
                    2.0 * radius_arc,
                    2.0 * radius_arc,
                    theta1=arc_low,
                    theta2=arc_high,
                    color="#991b1b",
                    linewidth=2.1,
                    zorder=8,
                )
            )
            mid_rad = math.radians((arc_low + arc_high) / 2.0)
            label_radius = 3.08
            lx = px + label_radius * math.cos(mid_rad)
            ly = py + label_radius * math.sin(mid_rad)
            error_value = analysis.heading_error_deg
            assert error_value is not None
            ax.text(
                lx,
                ly,
                f"wrapped error\n{error_value:+.6f}°\n|Δ| = {abs(error_value):.6f}° > {analysis.tolerance_deg:.1f}°",
                ha="center",
                va="center",
                fontsize=10.6,
                fontweight="bold",
                color="#991b1b",
                zorder=12,
                linespacing=1.25,
                bbox={"boxstyle": "round,pad=0.38", "facecolor": "#fff1f2", "edgecolor": "#fca5a5", "linewidth": 1.0},
            )

        legend_handles = [
            Line2D([0], [0], color="#2563eb", lw=7.0, alpha=0.52, label="Device direction: P1 → D1"),
            Line2D([0], [0], color="#dc2626", lw=3.0, label="Vehicle heading recovered from quaternion"),
        ]
        ax.legend(
            handles=legend_handles,
            loc="lower right",
            bbox_to_anchor=(0.992, 0.012),
            frameon=True,
            facecolor="white",
            edgecolor="#cbd5e1",
            framealpha=0.98,
            fontsize=10.0,
            labelspacing=0.65,
            borderpad=0.62,
            handlelength=2.3,
        )

        ax.set_title(title, fontsize=14.6, fontweight="bold", color="#0f172a", pad=14)
        ax.set_xlim(-1.0, 13.6)
        ax.set_ylim(-1.2, 11.0)
        ax.set_aspect("equal", adjustable="box")
        ax.set_xlabel("x / m   (+x to the right)", fontsize=11.4, labelpad=7)
        ax.set_ylabel("y / m   (+y upward)", fontsize=11.4, labelpad=7)
        ax.tick_params(axis="both", labelsize=10.0, colors="#334155", length=4.5, width=1.0)

        # Actual readback values shown beneath each panel.
        assert analysis.recovered_deg is not None
        assert analysis.norm is not None
        assert analysis.norm_error is not None
        assert analysis.heading_error_deg is not None
        assert isinstance(analysis.goal["orientation"], dict)
        q = analysis.goal["orientation"]
        if analysis.verdict == "MATCH":
            status_line = (
                f"VERDICT: MATCH  |  |wrapped error| = {abs(analysis.heading_error_deg):.6e}° <= tolerance {analysis.tolerance_deg:.1f}°"
            )
        else:
            status_line = (
                f"VERDICT: DEVIATION DETECTED  |  |wrapped error| = {abs(analysis.heading_error_deg):.6f}° > tolerance {analysis.tolerance_deg:.1f}°"
            )
        card_text = "\n".join(
            [
                f"{analysis.label.upper()} GOAL   [{analysis.verdict}]",
                f"position = ({float(analysis.goal['position']['x']):.6f}, {float(analysis.goal['position']['y']):.6f}, {float(analysis.goal['position']['z']):.6f}) m   |   position legal: YES",
                f"quaternion (x,y,z,w) = ({float(q['x']):.1f}, {float(q['y']):.1f}, {float(q['z']):+.12f}, {float(q['w']):+.12f})",
                f"||q|| = {analysis.norm:.15f}   |   |norm - 1| = {analysis.norm_error:.3e}   |   normalized: YES",
                f"recovered yaw = {analysis.recovered_deg:+.12f} deg   |   theta = +2*atan2(z,w) = {analysis.recovered_rad:.12f} rad",
                f"device bearing = {analysis.device_bearing_deg:+.12f} deg   |   wrapped error = {analysis.heading_error_deg:+.12f} deg",
                status_line,
            ]
        )
        ax.text(
            0.5,
            -0.105,
            card_text,
            transform=ax.transAxes,
            ha="center",
            va="top",
            fontsize=9.15,
            family="DejaVu Sans Mono",
            color="#1e293b",
            linespacing=1.43,
            bbox={"boxstyle": "round,pad=0.62", "facecolor": card_face, "edgecolor": card_edge, "linewidth": 1.5},
        )

    figure_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(figure_path, dpi=160, facecolor="white")
    plt.close(fig)


def resolve_output_paths(args: argparse.Namespace) -> tuple[Path, Path, Path]:
    def resolve(value: str) -> Path:
        path = Path(value)
        return path if path.is_absolute() else (Path.cwd() / path).resolve()

    return resolve(args.goal), resolve(args.wrong_goal), resolve(args.figure)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Week 4 Task 3: export pure-yaw goals, read them back, recover heading from quaternions and compare directions."
    )
    parser.add_argument("--goal", default=str(DEFAULT_GOAL_PATH), help="correct target JSON (kept separate from wrong copy)")
    parser.add_argument("--wrong-goal", default=str(DEFAULT_WRONG_GOAL_PATH), help="wrong-orientation target JSON (negative only)")
    parser.add_argument("--figure", default=str(DEFAULT_FIGURE_PATH), help="direction comparison PNG")
    parser.add_argument(
        "--wrong-offset-deg",
        type=float,
        default=WRONG_YAW_OFFSET_DEG,
        help=f"heading error to use for the wrong copy (default: +{WRONG_YAW_OFFSET_DEG:g} deg)",
    )
    args = parser.parse_args(argv)
    if not math.isfinite(args.wrong_offset_deg) or args.wrong_offset_deg == 0.0:
        parser.error("--wrong-offset-deg must be a finite nonzero angle so the copy is actually wrong")

    goal_path, wrong_path, figure_path = resolve_output_paths(args)
    if goal_path.resolve() == wrong_path.resolve():
        parser.error("--goal and --wrong-goal must be different files; correct and wrong targets cannot overwrite each other")
    if goal_path.resolve() == figure_path.resolve() or wrong_path.resolve() == figure_path.resolve():
        parser.error("output paths must keep the two goals separate from the figure")

    source_validation, source = load_validated_source()
    wrong_yaw_deg = source.yaw_deg + args.wrong_offset_deg

    print("=" * 104)
    print("STEP 1  Re-run Task 2 validation on protected originals (map_a)")
    print("=" * 104)
    print(
        f"SOURCE_VALIDATION: PASS | map_id={source.map_id} | frame={source.frame_id} | "
        f"PASS={source_validation.count('PASS')} FAIL={source_validation.count('FAIL')} "
        f"SKIP={source_validation.count('SKIP')} INFO={source_validation.count('INFO')}"
    )
    print(f"SOURCE_POSE: name={source.name} position=({source.x!r}, {source.y!r}, 0.0) m | source_yaw={source.yaw_deg!r} deg")
    print(f"DEVICE_DIRECTION: atan2({source.device_y - source.y:+.1f}, {source.device_x - source.x:+.1f}) = {source.device_bearing_deg!r} deg")

    correct_goal = build_goal(source, source.yaw_deg)
    wrong_goal = build_goal(source, wrong_yaw_deg)
    write_json(goal_path, correct_goal)
    write_json(wrong_path, wrong_goal)

    correct = read_goal_from_disk(goal_path, "correct", source, source.yaw_deg)
    wrong = read_goal_from_disk(wrong_path, "wrong", source, wrong_yaw_deg)

    for analysis, designed in ((correct, source.yaw_deg), (wrong, wrong_yaw_deg)):
        assert analysis.recovered_rad is not None and analysis.recovered_deg is not None
        assert analysis.norm is not None and analysis.norm_error is not None
        assert analysis.heading_error_deg is not None
        print("-" * 104)
        print(f"READBACK [{analysis.label.upper()}] {display_path(analysis.path)}")
        for check in analysis.checks:
            print(f"  [{check.status}] {check.code} {check.item} :: {check.detail}")
        print(f"  designed_yaw={designed!r} deg (recomputed from validated inputs; never stored as a yaw field)")
        print(f"  quaternion_norm={analysis.norm!r} | abs(norm-1)={analysis.norm_error:.6e} | normalized={analysis.normalized}")
        print(f"  recovered_theta=2*atan2(z,w)={analysis.recovered_rad!r} rad")
        print(f"  recovered_yaw={analysis.recovered_deg!r} deg | device_bearing={source.device_bearing_deg!r} deg")
        print(f"  wrapped_delta=wrap_deg(recovered-device)={analysis.heading_error_deg!r} deg | abs_delta={abs(analysis.heading_error_deg)!r} deg")
        print(f"  tolerance={analysis.tolerance_deg!r} deg -> VERDICT: {analysis.verdict}")

    # The negative copy must keep the source identity/position and differ only in orientation.
    same_context = (
        correct.goal["name"] == wrong.goal["name"] == source.name
        and correct.goal["frame_id"] == wrong.goal["frame_id"] == source.frame_id
        and correct.goal["position"] == wrong.goal["position"]
        and correct.goal["position"] == {"x": source.x, "y": source.y, "z": 0.0}
    )
    orientation_changed = correct.goal["orientation"] != wrong.goal["orientation"]
    position_legal = next(check for check in wrong.checks if check.code == "R09").passed
    correct_match = correct.verdict == "MATCH" and abs(correct.heading_error_deg) <= correct.tolerance_deg
    wrong_detected = wrong.verdict == "DEVIATION_DETECTED" and abs(wrong.heading_error_deg) > wrong.tolerance_deg
    design_roundtrip_ok = (
        abs(wrap_degrees(correct.recovered_deg - source.yaw_deg)) <= 1e-9
        and abs(wrap_degrees(wrong.recovered_deg - wrong_yaw_deg)) <= 1e-9
    )
    all_ok = (
        source_validation.passed
        and correct.all_checks_passed
        and wrong.all_checks_passed
        and correct.normalized
        and wrong.normalized
        and same_context
        and orientation_changed
        and position_legal
        and correct_match
        and wrong_detected
        and design_roundtrip_ok
        and goal_path.resolve() != wrong_path.resolve()
    )
    if not all_ok:
        raise RuntimeError(
            "Task 3 checks failed: "
            f"same_context={same_context}, orientation_changed={orientation_changed}, position_legal={position_legal}, "
            f"correct_match={correct_match}, wrong_detected={wrong_detected}, design_roundtrip_ok={design_roundtrip_ok}"
        )

    print("-" * 104)
    print(
        f"PAIR_CHECK: name/frame/position identical={same_context} | orientation_changed={orientation_changed} | "
        f"wrong_position_legal={position_legal} | correct_match={correct_match} | wrong_detected={wrong_detected} | "
        f"designed_yaw_roundtrip={design_roundtrip_ok}"
    )

    plot_direction_comparison(source, correct, wrong, figure_path)
    print(f"FIGURE_WRITTEN: {display_path(figure_path)} ({figure_path.stat().st_size} bytes)")
    print(f"FILES: correct={display_path(goal_path)} | wrong={display_path(wrong_path)} | separate={goal_path.resolve() != wrong_path.resolve()}")
    print("TASK3_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
