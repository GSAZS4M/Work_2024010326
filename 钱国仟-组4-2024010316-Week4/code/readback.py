"""Week 4 Task 3: independently read back goal JSON files and recover heading.

Run from the Week4 root:
    python code/readback.py

This program opens the YAML originals in doc/ read-only, validates them with
validate_config.validate_pair, then opens both saved JSON goals from disk.
It checks required fields and types, position legality, pure-yaw quaternion
normalization, and recovers yaw ONLY from each stored orientation.z/w:

    theta = 2 * atan2(z, w)
    yaw = degrees(theta)
    delta = wrap_degrees(yaw - device_bearing)
    MATCH iff abs(delta) <= 1.0 degree; otherwise DEVIATION_DETECTED.

Output: imgs/goal_readback.png.  It does not use export_goal.py, does not write
either goal, and never uses the wrong-orientation file as a vehicle target.
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from validate_config import is_real_number, validate_pair


ROOT = Path(__file__).resolve().parents[1]
DOC_DIR = ROOT / "doc"
IMG_DIR = ROOT / "imgs"
SITE_FILE = DOC_DIR / "site.yaml"
WAYPOINTS_FILE = DOC_DIR / "waypoints.yaml"
CORRECT_FILE = DOC_DIR / "goal_preview.json"
WRONG_FILE = DOC_DIR / "goal_wrong_orientation.json"
OUTPUT_PNG = IMG_DIR / "goal_readback.png"

TOP_FIELDS = ("name", "frame_id", "position", "orientation")
POSITION_FIELDS = ("x", "y", "z")
ORIENTATION_FIELDS = ("x", "y", "z", "w")
NORM_TOLERANCE = 1e-9
HEADING_TOLERANCE_DEG = 1.0


def wrap_degrees(angle_deg: float) -> float:
    """Fold a degree angle difference into [-180, 180) (one whole turn = 360)."""
    return (angle_deg + 180.0) % 360.0 - 180.0


@dataclass
class GoalReadback:
    key: str
    label: str
    path: Path
    goal: dict[str, Any]
    checks: list[tuple[str, str, bool, str]] = field(default_factory=list)
    norm: float = float("nan")
    norm_error: float = float("nan")
    recovered_rad: float = float("nan")
    recovered_deg: float = float("nan")
    abs_delta_deg: float = float("nan")
    verdict: str = "NOT_EVALUATED"

    @property
    def format_valid(self) -> bool:
        return bool(self.checks) and all(ok for _code, _item, ok, _detail in self.checks)

    @property
    def normalized(self) -> bool:
        return math.isfinite(self.norm_error) and self.norm_error <= NORM_TOLERANCE


def strict_json(path: Path) -> Any:
    """Parse standard JSON and reject non-standard NaN/Infinity tokens."""
    def reject_constant(token: str) -> Any:
        raise ValueError(f"Non-finite JSON token {token!r}")

    return json.loads(path.read_text(encoding="utf-8"), parse_constant=reject_constant)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_source() -> dict[str, Any]:
    source = validate_pair(SITE_FILE, WAYPOINTS_FILE, expected_map_id="map_a")
    if not (source.passed and source.count("PASS") == 24 and source.count("FAIL") == 0):
        raise RuntimeError("The legal original YAML configuration did not pass validation")
    site = yaml.safe_load(SITE_FILE.read_text(encoding="utf-8"))
    waypoints = yaml.safe_load(WAYPOINTS_FILE.read_text(encoding="utf-8"))
    point = waypoints["points"][0]
    px, py = float(point["x"]), float(point["y"])
    dx = float(site["device"]["x"]) - px
    dy = float(site["device"]["y"]) - py
    return {
        "site": site,
        "point": point,
        "frame": str(waypoints["frame"]),
        "px": px,
        "py": py,
        "dx": dx,
        "dy": dy,
        "bearing_deg": math.degrees(math.atan2(dy, dx)),
        "source_checks": source,
    }


def read_goal(path: Path, key: str, label: str, source: dict[str, Any]) -> GoalReadback:
    goal = strict_json(path)
    result = GoalReadback(key=key, label=label, path=path, goal=goal)
    checks = result.checks

    def record(code: str, item: str, ok: bool, detail: str) -> bool:
        checks.append((code, item, bool(ok), detail))
        return bool(ok)

    is_mapping = record("G01", "JSON readable, top level is object", isinstance(goal, dict), f"type={type(goal).__name__}; bytes={path.stat().st_size}")
    if not is_mapping:
        return result
    record("G02", "exact top-level keys", tuple(goal.keys()) == TOP_FIELDS, f"keys={list(goal.keys())}")
    record("G03", "name and frame match validated source", goal.get("name") == source["point"]["name"] and goal.get("frame_id") == source["frame"], f"name={goal.get('name')!r}; frame_id={goal.get('frame_id')!r}")

    position = goal.get("position")
    position_keys_ok = record("G04", "position has x,y,z", isinstance(position, dict) and tuple(position.keys()) == POSITION_FIELDS, f"position={position!r}")
    pos_numeric = isinstance(position, dict) and all(is_real_number(position.get(k)) for k in POSITION_FIELDS)
    record("G05", "position x,y,z are finite numbers (bool rejected)", pos_numeric, f"position={position!r}")
    if position_keys_ok and pos_numeric:
        px, py, pz = (float(position[k]) for k in POSITION_FIELDS)
        record("G06", "position z is zero", pz == 0.0, f"z={pz!r}")
        record("G07", "position x,y equal legal source waypoint", px == source["px"] and py == source["py"], f"goal=({px!r},{py!r}), source=({source['px']!r},{source['py']!r})")
        bounds = source["site"]["bounds"]
        inside = float(bounds["xmin"]) <= px <= float(bounds["xmax"]) and float(bounds["ymin"]) <= py <= float(bounds["ymax"])
        record("G08", "goal position is inside site bounds (closed interval)", inside, f"({px!r},{py!r}) in x[{bounds['xmin']!r},{bounds['xmax']!r}], y[{bounds['ymin']!r},{bounds['ymax']!r}]")
    else:
        record("G06", "position z is zero", False, "position numeric fields unavailable")
        record("G07", "position x,y equal legal source waypoint", False, "position numeric fields unavailable")
        record("G08", "goal position is inside site bounds (closed interval)", False, "position numeric fields unavailable")

    orientation = goal.get("orientation")
    orientation_keys_ok = record("G09", "orientation has x,y,z,w", isinstance(orientation, dict) and tuple(orientation.keys()) == ORIENTATION_FIELDS, f"orientation={orientation!r}")
    ori_numeric = isinstance(orientation, dict) and all(is_real_number(orientation.get(k)) for k in ORIENTATION_FIELDS)
    record("G10", "orientation x,y,z,w are finite numbers", ori_numeric, f"orientation={orientation!r}")
    if orientation_keys_ok and ori_numeric:
        qx, qy, qz, qw = (float(orientation[k]) for k in ORIENTATION_FIELDS)
        record("G11", "pure-yaw quaternion: x=0 and y=0", qx == 0.0 and qy == 0.0, f"x={qx!r}, y={qy!r}")
        result.norm = math.sqrt(qx * qx + qy * qy + qz * qz + qw * qw)
        result.norm_error = abs(result.norm - 1.0)
        record("G12", "quaternion normalized: abs(norm-1) <= 1e-9", result.norm_error <= NORM_TOLERANCE, f"norm={result.norm!r}; abs(norm-1)={result.norm_error:.6e}")
        # The heading comes from disk values, not from a yaw field or design constant.
        result.recovered_rad = 2.0 * math.atan2(qz, qw)
        result.recovered_deg = math.degrees(result.recovered_rad)
        delta = wrap_degrees(result.recovered_deg - source["bearing_deg"])
        result.abs_delta_deg = abs(delta)
        result.verdict = "MATCH" if result.abs_delta_deg <= HEADING_TOLERANCE_DEG else "DEVIATION_DETECTED"
    else:
        record("G11", "pure-yaw quaternion: x=0 and y=0", False, "orientation numeric fields unavailable")
        record("G12", "quaternion normalized: abs(norm-1) <= 1e-9", False, "orientation numeric fields unavailable")
    return result


def plot_readback(source: dict[str, Any], correct: GoalReadback, wrong: GoalReadback) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.family": "DejaVu Sans"})
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16.0, 9.6), dpi=150)
    fig.patch.set_facecolor("white")
    fig.subplots_adjust(left=0.205, right=0.975, top=0.75, bottom=0.305, wspace=0.40)
    fig.suptitle(
        "Week 4 Task 3  |  Independent goal readback and quaternion heading recovery",
        x=0.5, y=0.978, fontsize=21, fontweight="bold", color="#0f172a",
    )
    fig.text(
        0.5, 0.925,
        "Read only from doc/goal_preview.json and doc/goal_wrong_orientation.json   ·   θ = 2·atan2(z, w)   ·   delta wraps recovered heading minus device direction",
        ha="center", fontsize=10.6, color="#334155",
    )

    items = [(correct, "#16a34a"), (wrong, "#dc2626")]
    y_positions = [1.0, 0.0]
    for ax in (ax1, ax2):
        ax.set_facecolor("#f8fafc")
        ax.set_axisbelow(True)
        ax.grid(axis="x", color="#cbd5e1", linestyle=":", linewidth=0.9, zorder=0)
        for spine in ("top", "right"):
            ax.spines[spine].set_visible(False)
        for spine in ("left", "bottom"):
            ax.spines[spine].set_color("#64748b")

    # Left: compare the two independent angle sources on the same scale.
    height = 0.30
    bearing = source["bearing_deg"]
    for y, (item, accent) in zip(y_positions, items):
        ax1.barh(y + height / 2, bearing, height=height, color="#2563eb", edgecolor="white", zorder=3)
        ax1.barh(y - height / 2, item.recovered_deg, height=height, color="#dc2626", edgecolor="white", zorder=3)
        ax1.text(bearing / 2.0, y + height / 2, f"{bearing:.6f}°", ha="center", va="center", color="white", fontsize=10.8, fontweight="bold", zorder=4)
        ax1.text(item.recovered_deg / 2.0, y - height / 2, f"{item.recovered_deg:.6f}°", ha="center", va="center", color="white", fontsize=10.8, fontweight="bold", zorder=4)
        ax1.text(
            145.0, y + 0.40, f"{item.verdict}  ·  abs(delta)={item.abs_delta_deg:.6f}°",
            ha="right", va="center", fontsize=11.0, fontweight="bold", color=accent,
        )
    ax1.set_yticks(y_positions, ["Correct target\ngoal_preview.json", "Wrong-orientation negative\ngoal_wrong_orientation.json"], fontsize=10.6)
    ax1.tick_params(axis="y", length=0, pad=8)
    ax1.set_xlim(0, 148)
    ax1.set_ylim(-0.48, 1.62)
    ax1.set_xlabel("Heading angle in map frame (degrees)", fontsize=11)
    ax1.set_title("A  |  Device direction vs. heading from stored quaternion", fontsize=13.2, fontweight="bold", color="#0f172a", pad=40, loc="left")
    from matplotlib.patches import Patch
    ax1.legend(
        handles=[Patch(facecolor="#2563eb", label="Device bearing from validated coordinates"), Patch(facecolor="#dc2626", label="Heading recovered from JSON quaternion")],
        loc="lower left", bbox_to_anchor=(0.0, 1.0), ncol=1, frameon=False, fontsize=9.7, handlelength=1.3, borderaxespad=0.6,
    )

    # Right: absolute wrapped deviation against the stated 1 degree decision tolerance.
    ax2.axvspan(0.0, HEADING_TOLERANCE_DEG, color="#86efac", alpha=0.42, zorder=1)
    ax2.axvline(HEADING_TOLERANCE_DEG, color="#f59e0b", linewidth=2.1, linestyle="--", zorder=2)
    ax2.text(HEADING_TOLERANCE_DEG + 1.2, 1.56, "decision tolerance = 1.0°", color="#92400e", fontsize=10.2, fontweight="bold")
    for y, (item, accent) in zip(y_positions, items):
        x = item.abs_delta_deg
        ax2.hlines(y, 0, x, color=accent, linewidth=4.0, alpha=0.55, zorder=3)
        ax2.scatter([x], [y], s=190, color=accent, edgecolor="white", linewidth=1.8, zorder=5)
    ax2.annotate(
        f"abs(delta) = {correct.abs_delta_deg:.6f}°\n≤ 1.0°  →  MATCH",
        xy=(0.25, 1), xytext=(14, 1.27), fontsize=10.8, fontweight="bold", color="#166534",
        arrowprops={"arrowstyle": "->", "color": "#16a34a", "linewidth": 1.7}, zorder=6,
    )
    ax2.annotate(
        f"abs(delta) = {wrong.abs_delta_deg:.6f}°\n> 1.0°  →  DEVIATION_DETECTED",
        xy=(69.3, 0), xytext=(23, -0.31), fontsize=10.8, fontweight="bold", color="#991b1b",
        arrowprops={"arrowstyle": "->", "color": "#dc2626", "linewidth": 1.7}, zorder=6,
    )
    ax2.set_yticks(y_positions, ["Correct target", "Wrong-orientation negative"], fontsize=10.8)
    ax2.tick_params(axis="y", length=0, pad=8)
    ax2.set_xlim(-1.5, 82)
    ax2.set_ylim(-0.52, 1.78)
    ax2.set_xlabel("Absolute wrapped heading deviation from device direction (degrees)", fontsize=11)
    ax2.set_title("B  |  Readback deviation vs. decision tolerance", fontsize=13.2, fontweight="bold", color="#0f172a", pad=40, loc="left")

    def fmt_q(item: GoalReadback) -> str:
        q = item.goal["orientation"]
        return f"q(x,y,z,w)=({q['x']!r}, {q['y']!r}, {q['z']!r}, {q['w']!r})"

    def derived_lines(item: GoalReadback) -> list[str]:
        return [
            f"  norm={item.norm!r}  |  abs(norm-1)={item.norm_error:.3e}  |  theta=2*atan2(z,w)={item.recovered_rad!r} rad  →  yaw={item.recovered_deg!r}°",
            f"  delta={item.abs_delta_deg!r}°  |  tolerance=1.0°  →  {item.verdict}",
        ]

    lines = [
        "ACTUAL READBACK EVIDENCE  ·  both goals: name=inspection_point_1, frame_id=map, position=(4.0,2.5,0.0) m (inside bounds)",
        f"CORRECT TARGET  goal_preview.json  →  {fmt_q(correct)}",
        *derived_lines(correct),
        f"WRONG-ORIENTATION NEGATIVE  goal_wrong_orientation.json  →  {fmt_q(wrong)}",
        *derived_lines(wrong),
        f"CONTEXT  device bearing={bearing!r}° from validated YAML  |  only goal_preview.json is the correct target; negative file is not a vehicle goal",
    ]
    fig.text(
        0.5, 0.155, "\n".join(lines), ha="center", va="center", fontsize=9.0, family="DejaVu Sans Mono", linespacing=1.62,
        color="#0f172a", bbox={"boxstyle": "round,pad=0.8", "facecolor": "#f1f5f9", "edgecolor": "#64748b", "linewidth": 1.1},
    )
    fig.text(0.5, 0.035, "Generated by code/readback.py from the saved files only; no export helper or hard-coded recovered angle is used.", ha="center", fontsize=9.4, color="#475569")
    OUTPUT_PNG.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUTPUT_PNG, dpi=150, facecolor="white")
    plt.close(fig)


def main() -> int:
    print("=" * 100)
    print("WEEK 4 TASK 3 | INDEPENDENT DISK READBACK")
    print("=" * 100)
    source = read_source()
    print(f"SOURCE: doc/site.yaml + doc/waypoints.yaml | validation PASS={source['source_checks'].count('PASS')} FAIL={source['source_checks'].count('FAIL')}")
    print(f"SOURCE: frame={source['frame']} position=({source['px']!r}, {source['py']!r}) m | dx={source['dx']:+g}, dy={source['dy']:+g} | device bearing={source['bearing_deg']!r} deg")
    print(f"TARGETS ARE SEPARATE FILES: {CORRECT_FILE.name} != {WRONG_FILE.name} -> {CORRECT_FILE != WRONG_FILE}")
    if not (CORRECT_FILE.is_file() and WRONG_FILE.is_file()):
        raise FileNotFoundError("Both saved goal JSON files must exist first")
    correct = read_goal(CORRECT_FILE, "correct", "CORRECT target", source)
    wrong = read_goal(WRONG_FILE, "wrong", "WRONG-ORIENTATION negative", source)

    for item in (correct, wrong):
        print("-" * 100)
        print(f"READBACK [{item.key}] {item.path.relative_to(ROOT).as_posix()} | bytes={item.path.stat().st_size} | sha256={sha256_file(item.path)}")
        print(f"  raw position={item.goal.get('position')!r}")
        print(f"  raw orientation={item.goal.get('orientation')!r}")
        for code, name, ok, detail in item.checks:
            print(f"  [{'PASS' if ok else 'FAIL'}] {code} {name} :: {detail}")
        print(f"  norm={item.norm!r} | abs(norm-1)={item.norm_error:.6e} | normalized={item.normalized}")
        print(f"  theta_recovered=2*atan2(z,w)={item.recovered_rad!r} rad")
        print(f"  yaw_recovered={item.recovered_deg!r} deg | device_bearing={source['bearing_deg']!r} deg")
        print(f"  wrapped delta=wrap_deg(recovered-device)={wrap_degrees(item.recovered_deg - source['bearing_deg'])!r} deg | abs_delta={item.abs_delta_deg!r} deg")
        print(f"  tolerance={HEADING_TOLERANCE_DEG!r} deg -> VERDICT: {item.verdict}")

    same_position_identity = (
        correct.goal.get("name") == wrong.goal.get("name") == source["point"]["name"]
        and correct.goal.get("frame_id") == wrong.goal.get("frame_id") == source["frame"]
        and correct.goal.get("position") == wrong.goal.get("position")
    )
    orientation_differs = correct.goal.get("orientation") != wrong.goal.get("orientation")
    correct_match = correct.verdict == "MATCH" and correct.abs_delta_deg <= HEADING_TOLERANCE_DEG
    wrong_detected = wrong.verdict == "DEVIATION_DETECTED" and wrong.abs_delta_deg > HEADING_TOLERANCE_DEG
    all_ok = (
        correct.format_valid and wrong.format_valid and correct.normalized and wrong.normalized
        and same_position_identity and orientation_differs and correct_match and wrong_detected
    )
    print("-" * 100)
    print(f"PAIR_CHECK: name/frame/position identical={same_position_identity} | orientation_changed={orientation_differs} | both_format_valid={correct.format_valid and wrong.format_valid} | both_normalized={correct.normalized and wrong.normalized} | correct_match={correct_match} | wrong_detected={wrong_detected}")
    if not all_ok:
        raise RuntimeError("Goal readback verification failed")
    plot_readback(source, correct, wrong)
    print(f"FIGURE_WRITTEN: {OUTPUT_PNG.relative_to(ROOT).as_posix()} ({OUTPUT_PNG.stat().st_size} bytes)")
    print("READBACK_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
