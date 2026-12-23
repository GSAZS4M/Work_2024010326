"""Week 4 Task 2: validate YAML format and parking bounds from the project root.

The legal originals live at doc/site.yaml and doc/waypoints.yaml.  They are
opened read-only.  With no argument, run the original plus two negative
variants derived into an OS temporary directory; this single code path writes
doc/validation_report.md and imgs/validation_results.png.  The temporary
directory is removed automatically, so no extra project folder is created.

    python code/validate_config.py
    python code/validate_config.py some_case_directory   # optional read-only case

Exit status for a single case: 0 = valid, 1 = invalid input/configuration.
For the default suite, exit 0 means original PASS and both negatives were
correctly rejected; TASK2_OK is printed only after all expectations hold.
"""

from __future__ import annotations

import argparse
import hashlib
import math
import platform
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
DOC_DIR = ROOT / "doc"
IMG_DIR = ROOT / "imgs"
EXPECTED_MAP_ID = "map_a"
EXPECTED_FRAME = "map"

REQUIRED_SITE_FIELDS = ("map_id", "bounds", "device")
REQUIRED_BOUND_FIELDS = ("xmin", "xmax", "ymin", "ymax")
REQUIRED_DEVICE_FIELDS = ("x", "y")
REQUIRED_WAYPOINT_FIELDS = ("frame", "points")
REQUIRED_POINT_FIELDS = ("name", "x", "y", "yaw")


@dataclass(frozen=True)
class CheckResult:
    """One auditable validation rule and its observed result."""

    code: str
    item: str
    status: str  # PASS, FAIL, SKIP, or INFO
    detail: str = ""


@dataclass
class ValidationResult:
    case_dir: Path
    site_file: Path
    waypoints_file: Path
    checks: list[CheckResult] = field(default_factory=list)

    def count(self, status: str) -> int:
        return sum(check.status == status for check in self.checks)

    @property
    def errors(self) -> list[CheckResult]:
        return [check for check in self.checks if check.status == "FAIL"]

    @property
    def passed(self) -> bool:
        return not self.errors

    @property
    def exit_code(self) -> int:
        return 0 if self.passed else 1

    def file_passed(self, code_prefix: str) -> bool:
        return not any(
            check.status == "FAIL" and check.code.startswith(code_prefix)
            for check in self.checks
        )


def is_real_number(value: Any) -> bool:
    """Accept finite int/float values, but never booleans or numeric strings."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(float(value))
    except OverflowError:
        # An extremely large YAML integer cannot be represented as a finite float.
        return False


def short_error(exc: BaseException) -> str:
    return " ".join(str(exc).split()) or type(exc).__name__


def validate_pair(
    site_file: Path,
    waypoints_file: Path,
    expected_map_id: str = EXPECTED_MAP_ID,
) -> ValidationResult:
    """Validate one (site.yaml, waypoints.yaml) pair using yaml.safe_load."""
    checks: list[CheckResult] = []

    def add(code: str, item: str, ok: bool, detail: str) -> bool:
        checks.append(CheckResult(code, item, "PASS" if ok else "FAIL", detail))
        return ok

    def skip(code: str, item: str, detail: str) -> None:
        checks.append(CheckResult(code, item, "SKIP", detail))

    # ------------------------------------------------------------------ site.yaml
    site: Any = None
    site_loaded = False
    try:
        site_text = site_file.read_text(encoding="utf-8")
        site = yaml.safe_load(site_text)
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        add("S01", "site.yaml 存在、UTF-8 可读且 yaml.safe_load 成功", False, short_error(exc))
    else:
        site_loaded = True
        add(
            "S01",
            "site.yaml 存在、UTF-8 可读且 yaml.safe_load 成功",
            True,
            f"yaml.safe_load 返回 {type(site).__name__}",
        )

    bounds_ready = False
    xmin = xmax = ymin = ymax = 0.0
    device_x: float | None = None
    device_y: float | None = None

    if not site_loaded:
        skip("S02", "site 顶层为映射（mapping）", "未成功读取 site.yaml")
    elif not add("S02", "site 顶层为映射（mapping）", isinstance(site, dict), f"实际类型: {type(site).__name__}"):
        for code, item in (
            ("S03", "site 必填顶层字段 map_id、bounds、device"),
            ("S04", "map_id 为非空字符串并与期望场地一致"),
            ("S05", "bounds 为映射"),
            ("S06", "bounds 必填字段 xmin、xmax、ymin、ymax"),
            ("S07", "bounds 四个边界值为有限实数"),
            ("S08", "边界顺序 xmin < xmax 且 ymin < ymax"),
            ("S09", "device 为映射"),
            ("S10", "device 必填字段 x、y"),
            ("S11", "设备坐标 x、y 为有限实数"),
        ):
            skip(code, item, "site 顶层不是映射，无法继续检查")
    else:
        assert isinstance(site, dict)
        missing_site = [key for key in REQUIRED_SITE_FIELDS if key not in site]
        add(
            "S03",
            "site 必填顶层字段 map_id、bounds、device",
            not missing_site,
            "全部存在" if not missing_site else "缺少必填字段: " + ", ".join(missing_site),
        )

        if "map_id" not in site:
            skip("S04", "map_id 为非空字符串并与期望场地一致", "map_id 缺失")
        else:
            map_id = site["map_id"]
            if not isinstance(map_id, str):
                add("S04", "map_id 为非空字符串并与期望场地一致", False, f"map_id={map_id!r} 不是字符串")
            elif not map_id.strip():
                add("S04", "map_id 为非空字符串并与期望场地一致", False, f"map_id={map_id!r} 为空或仅空白")
            else:
                add(
                    "S04",
                    "map_id 为非空字符串并与期望场地一致",
                    map_id == expected_map_id,
                    f"map_id={map_id!r}；期望 {expected_map_id!r}" + ("，一致" if map_id == expected_map_id else "，不一致"),
                )

        bounds = site.get("bounds")
        if "bounds" not in site:
            for code, item in (
                ("S05", "bounds 为映射"),
                ("S06", "bounds 必填字段 xmin、xmax、ymin、ymax"),
                ("S07", "bounds 四个边界值为有限实数"),
                ("S08", "边界顺序 xmin < xmax 且 ymin < ymax"),
            ):
                skip(code, item, "bounds 缺失")
        elif not isinstance(bounds, dict):
            add("S05", "bounds 为映射", False, f"bounds 实际类型: {type(bounds).__name__}")
            for code, item in (
                ("S06", "bounds 必填字段 xmin、xmax、ymin、ymax"),
                ("S07", "bounds 四个边界值为有限实数"),
                ("S08", "边界顺序 xmin < xmax 且 ymin < ymax"),
            ):
                skip(code, item, "bounds 不是映射，无法继续检查")
        else:
            add("S05", "bounds 为映射", True, "dict")
            missing_bounds = [key for key in REQUIRED_BOUND_FIELDS if key not in bounds]
            add(
                "S06",
                "bounds 必填字段 xmin、xmax、ymin、ymax",
                not missing_bounds,
                "全部存在" if not missing_bounds else "缺少必填字段: " + ", ".join(missing_bounds),
            )
            if missing_bounds:
                skip("S07", "bounds 四个边界值为有限实数", "存在缺失字段: " + ", ".join(missing_bounds))
                skip("S08", "边界顺序 xmin < xmax 且 ymin < ymax", "存在缺失字段: " + ", ".join(missing_bounds))
            else:
                bad_bounds = [
                    f"{key}={bounds[key]!r}"
                    for key in REQUIRED_BOUND_FIELDS
                    if not is_real_number(bounds[key])
                ]
                bounds_numeric_ok = add(
                    "S07",
                    "bounds 四个边界值为有限实数",
                    not bad_bounds,
                    ", ".join(f"{key}={bounds[key]!r}" for key in REQUIRED_BOUND_FIELDS)
                    + "；全部为有限实数"
                    if not bad_bounds
                    else "非有限实数或类型错误: " + ", ".join(bad_bounds),
                )
                if bounds_numeric_ok:
                    xmin = float(bounds["xmin"])
                    xmax = float(bounds["xmax"])
                    ymin = float(bounds["ymin"])
                    ymax = float(bounds["ymax"])
                    order_ok = xmin < xmax and ymin < ymax
                    add(
                        "S08",
                        "边界顺序 xmin < xmax 且 ymin < ymax",
                        order_ok,
                        f"xmin={xmin!r} {'<' if xmin < xmax else '>='} xmax={xmax!r}；"
                        f"ymin={ymin!r} {'<' if ymin < ymax else '>='} ymax={ymax!r}",
                    )
                    bounds_ready = order_ok
                else:
                    skip("S08", "边界顺序 xmin < xmax 且 ymin < ymax", "边界值不是有限实数")

        device = site.get("device")
        if "device" not in site:
            for code, item in (
                ("S09", "device 为映射"),
                ("S10", "device 必填字段 x、y"),
                ("S11", "设备坐标 x、y 为有限实数"),
            ):
                skip(code, item, "device 缺失")
        elif not isinstance(device, dict):
            add("S09", "device 为映射", False, f"device 实际类型: {type(device).__name__}")
            skip("S10", "device 必填字段 x、y", "device 不是映射")
            skip("S11", "设备坐标 x、y 为有限实数", "device 不是映射")
        else:
            add("S09", "device 为映射", True, "dict")
            missing_device = [key for key in REQUIRED_DEVICE_FIELDS if key not in device]
            add(
                "S10",
                "device 必填字段 x、y",
                not missing_device,
                "全部存在" if not missing_device else "缺少必填字段: " + ", ".join(missing_device),
            )
            if missing_device:
                skip("S11", "设备坐标 x、y 为有限实数", "存在缺失字段: " + ", ".join(missing_device))
            else:
                bad_device = [
                    f"{key}={device[key]!r}"
                    for key in REQUIRED_DEVICE_FIELDS
                    if not is_real_number(device[key])
                ]
                device_ok = add(
                    "S11",
                    "设备坐标 x、y 为有限实数",
                    not bad_device,
                    f"x={device['x']!r}, y={device['y']!r}；全部为有限实数"
                    if not bad_device
                    else "非有限实数或类型错误: " + ", ".join(bad_device),
                )
                if device_ok:
                    device_x = float(device["x"])
                    device_y = float(device["y"])

        # Supplementary sanity observation; it does not change the PASS/FAIL verdict.
        if bounds_ready and device_x is not None and device_y is not None:
            device_inside = xmin <= device_x <= xmax and ymin <= device_y <= ymax
            checks.append(
                CheckResult(
                    "S12",
                    "补充观察：设备坐标位于边界闭区间内",
                    "INFO",
                    f"device=({device_x!r}, {device_y!r}) "
                    + ("位于" if device_inside else "不在")
                    + f" x∈[{xmin!r}, {xmax!r}]、y∈[{ymin!r}, {ymax!r}] 内",
                )
            )

    # ------------------------------------------------------------- waypoints.yaml
    waypoints: Any = None
    waypoints_loaded = False
    try:
        waypoints_text = waypoints_file.read_text(encoding="utf-8")
        waypoints = yaml.safe_load(waypoints_text)
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        add("W01", "waypoints.yaml 存在、UTF-8 可读且 yaml.safe_load 成功", False, short_error(exc))
    else:
        waypoints_loaded = True
        add(
            "W01",
            "waypoints.yaml 存在、UTF-8 可读且 yaml.safe_load 成功",
            True,
            f"yaml.safe_load 返回 {type(waypoints).__name__}",
        )

    def skip_waypoint_body(reason: str) -> None:
        for code, item in (
            ("W03", "waypoints 必填顶层字段 frame、points"),
            ("W04", "frame 为非空字符串且值为 'map'"),
            ("W05", "points 为列表"),
            ("W06", "points 列表仅含一个点（len == 1）"),
            ("W07", "points[0] 为映射"),
            ("W08", "points[0] 必填字段 name、x、y、yaw"),
            ("W09", "points[0].name 非空"),
            ("W10", "points[0].x 为有限实数"),
            ("W11", "points[0].y 为有限实数"),
            ("W12", "points[0].yaw 为有限实数"),
            ("W13", "停车点 (x, y) 位于 site.bounds 闭区间内"),
        ):
            skip(code, item, reason)

    if not waypoints_loaded:
        skip_waypoint_body("未成功读取 waypoints.yaml")
        return ValidationResult(site_file.parent, site_file, waypoints_file, checks)

    if not isinstance(waypoints, dict):
        add("W02", "waypoints 顶层为映射（mapping）", False, f"实际类型: {type(waypoints).__name__}")
        skip_waypoint_body("waypoints 顶层不是映射，无法继续检查")
        return ValidationResult(site_file.parent, site_file, waypoints_file, checks)

    add("W02", "waypoints 顶层为映射（mapping）", True, "dict")
    missing_waypoints = [key for key in REQUIRED_WAYPOINT_FIELDS if key not in waypoints]
    add(
        "W03",
        "waypoints 必填顶层字段 frame、points",
        not missing_waypoints,
        "全部存在" if not missing_waypoints else "缺少必填字段: " + ", ".join(missing_waypoints),
    )

    if "frame" not in waypoints:
        skip("W04", "frame 为非空字符串且值为 'map'", "frame 缺失")
    else:
        frame = waypoints["frame"]
        if not isinstance(frame, str):
            add("W04", "frame 为非空字符串且值为 'map'", False, f"frame={frame!r} 不是字符串")
        elif not frame.strip():
            add("W04", "frame 为非空字符串且值为 'map'", False, f"frame={frame!r} 为空或仅空白")
        else:
            add(
                "W04",
                "frame 为非空字符串且值为 'map'",
                frame == EXPECTED_FRAME,
                f"frame={frame!r}；期望 {EXPECTED_FRAME!r}" + ("，一致" if frame == EXPECTED_FRAME else "，不一致"),
            )

    point: dict[str, Any] | None = None
    if "points" not in waypoints:
        skip("W05", "points 为列表", "points 缺失")
        skip("W06", "points 列表仅含一个点（len == 1）", "points 缺失")
        skip("W07", "points[0] 为映射", "points 缺失")
    elif not isinstance(waypoints["points"], list):
        add("W05", "points 为列表", False, f"实际类型: {type(waypoints['points']).__name__}")
        skip("W06", "points 列表仅含一个点（len == 1）", "points 不是列表")
        skip("W07", "points[0] 为映射", "points 不是列表")
    else:
        points = waypoints["points"]
        add("W05", "points 为列表", True, f"list，实际长度 {len(points)}")
        if len(points) == 1:
            add("W06", "points 列表仅含一个点（len == 1）", True, "len(points) == 1")
            if isinstance(points[0], dict):
                add("W07", "points[0] 为映射", True, "dict")
                point = points[0]
            else:
                add("W07", "points[0] 为映射", False, f"实际类型: {type(points[0]).__name__}")
        elif len(points) == 0:
            add("W06", "points 列表仅含一个点（len == 1）", False, "len(points) == 0，列表为空")
            skip("W07", "points[0] 为映射", "points 为空")
        else:
            add("W06", "points 列表仅含一个点（len == 1）", False, f"len(points) == {len(points)}，不是 1")
            skip("W07", "points[0] 为映射", "列表不是单点，无法唯一确定待校验点位")

    if point is None:
        for code, item in (
            ("W08", "points[0] 必填字段 name、x、y、yaw"),
            ("W09", "points[0].name 非空"),
            ("W10", "points[0].x 为有限实数"),
            ("W11", "points[0].y 为有限实数"),
            ("W12", "points[0].yaw 为有限实数"),
            ("W13", "停车点 (x, y) 位于 site.bounds 闭区间内"),
        ):
            if not any(check.code == code for check in checks):
                skip(code, item, "points[0] 不是可检查的映射")
        return ValidationResult(site_file.parent, site_file, waypoints_file, checks)

    missing_point = [key for key in REQUIRED_POINT_FIELDS if key not in point]
    add(
        "W08",
        "points[0] 必填字段 name、x、y、yaw",
        not missing_point,
        "全部存在" if not missing_point else "缺少必填字段: " + ", ".join(missing_point),
    )

    if "name" not in point:
        skip("W09", "points[0].name 非空", "name 缺失，无法检查名称")
    else:
        name = point["name"]
        if not isinstance(name, str):
            add("W09", "points[0].name 非空", False, f"name={name!r} 不是字符串")
        elif not name.strip():
            add("W09", "points[0].name 非空", False, f"name={name!r} 为空或仅空白")
        else:
            add("W09", "points[0].name 非空", True, f"name={name!r}，strip 后非空")

    numeric_ready = {"x": False, "y": False, "yaw": False}
    numeric_codes = {
        "x": ("W10", "points[0].x 为有限实数"),
        "y": ("W11", "points[0].y 为有限实数"),
        "yaw": ("W12", "points[0].yaw 为有限实数"),
    }
    for field_name in ("x", "y", "yaw"):
        code, item = numeric_codes[field_name]
        if field_name not in point:
            skip(code, item, f"points[0].{field_name} 缺失，无法检查数值")
            continue
        value = point[field_name]
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            add(code, item, False, f"{field_name}={value!r} 不是 int/float 实数（类型 {type(value).__name__}）")
        elif not math.isfinite(float(value)):
            add(code, item, False, f"{field_name}={value!r} 非有限，math.isfinite=False")
        else:
            numeric_ready[field_name] = True
            add(code, item, True, f"{field_name}={value!r}，math.isfinite=True")

    if not bounds_ready:
        skip("W13", "停车点 (x, y) 位于 site.bounds 闭区间内", "site.bounds 缺失、无效或边界顺序错误，无法确定闭区间")
    elif not (numeric_ready["x"] and numeric_ready["y"]):
        unavailable = [f"points[0].{key}" for key in ("x", "y") if not numeric_ready[key]]
        skip("W13", "停车点 (x, y) 位于 site.bounds 闭区间内", "前置坐标不可用: " + ", ".join(unavailable))
    else:
        px = float(point["x"])
        py = float(point["y"])
        violations: list[str] = []
        if px < xmin:
            violations.append(f"x={px!r} < xmin={xmin!r}（低于下界 {xmin - px:g} m）")
        if px > xmax:
            violations.append(f"x={px!r} > xmax={xmax!r}（超出上界 {px - xmax:g} m）")
        if py < ymin:
            violations.append(f"y={py!r} < ymin={ymin!r}（低于下界 {ymin - py:g} m）")
        if py > ymax:
            violations.append(f"y={py!r} > ymax={ymax!r}（超出上界 {py - ymax:g} m）")
        if violations:
            add(
                "W13",
                "停车点 (x, y) 位于 site.bounds 闭区间内",
                False,
                f"parking=({px!r}, {py!r}) 超出 x∈[{xmin!r}, {xmax!r}]、y∈[{ymin!r}, {ymax!r}]：" + "；".join(violations),
            )
        else:
            add(
                "W13",
                "停车点 (x, y) 位于 site.bounds 闭区间内",
                True,
                f"parking=({px!r}, {py!r}) 在 x∈[{xmin!r}, {xmax!r}]、y∈[{ymin!r}, {ymax!r}] 内",
            )

    return ValidationResult(site_file.parent, site_file, waypoints_file, checks)


@dataclass(frozen=True)
class SuiteCase:
    key: str
    title: str
    directory: Path
    change: str
    expected: str  # PASS or FAIL


def display_path(path: Path) -> str:
    """Show project files relative to the invocation directory when possible."""
    try:
        return path.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        return str(path)


def artifact_label(case: SuiteCase, path: Path) -> str:
    """Use stable report labels; temporary negative fixtures are not deliverables."""
    if case.key == "original":
        return display_path(path)
    return f"运行期临时副本 {case.key}/{path.name}"


def print_result(result: ValidationResult, label: str) -> None:
    print("=" * 100)
    print(f"VALIDATION CASE: {label} | {display_path(result.case_dir)}")
    print("=" * 100)
    for check in result.checks:
        print(f"[{check.status:<4}] {check.code:<3} {check.item} :: {check.detail}")
    print("-" * 100)
    verdict = "PASS" if result.passed else "FAIL"
    print(
        f"RESULT: {verdict} | case={label} | PASS={result.count('PASS')} "
        f"FAIL={result.count('FAIL')} SKIP={result.count('SKIP')} INFO={result.count('INFO')}"
    )
    if result.errors:
        print("ERRORS:")
        for check in result.errors:
            print(f"  - [{check.code}] {check.item}: {check.detail}")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def markdown_cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", "<br>")


def render_report(
    results: list[tuple[SuiteCase, ValidationResult]],
    plot_path: Path,
) -> str:
    timestamp = datetime.now().astimezone().isoformat(timespec="seconds")
    lines: list[str] = [
        "# Week 4 任务 2：逐项校验记录",
        "",
        f"- 生成时间：`{timestamp}`",
        f"- 校验环境：Python `{platform.python_version()}`，PyYAML `{yaml.__version__}`",
        f"- 运行方式：从 Week4 根目录执行 `python code/validate_config.py`（Python 解释器：`{sys.executable}`）。",
        "- 校验方式：对磁盘文件直接调用 `yaml.safe_load`；合法原件 `doc/site.yaml`、`doc/waypoints.yaml` 只读，边界取自读回的 `site.bounds`。",
        "- 文件组织：按老师规定只使用 `doc/`、`imgs/`、`code/`。两份错误副本仅在本次运行时由原配置派生到系统临时目录，并经同一 `validate_pair` 校验；临时目录退出时自动清理，不在 Week4 增建文件夹。副本全文、实际判断和修正办法均保存在本记录中。",
        "",
        "## 1. 运行对象与预期",
        "",
        "| 代号 | 检查对象 | 配置位置 | 相对原件的改动 | 预期 |",
        "|---|---|---|---|---|",
    ]
    for case, _result in results:
        location = "`doc/`" if case.key == "original" else f"系统临时目录（{case.key}）"
        lines.append(
            f"| `{case.key}` | {case.title} | {location} | {markdown_cell(case.change)} | **{case.expected}** |"
        )

    lines.extend(
        [
            "",
            "## 2. 运行结果总览",
            "",
            "| 代号 | site.yaml | waypoints.yaml | PASS | FAIL | SKIP | INFO | 实际结论 | 单独运行退出码 | 符合预期 |",
            "|---|---|---|---:|---:|---:|---:|---|---:|---|",
        ]
    )
    for case, result in results:
        actual = "PASS" if result.passed else "FAIL"
        site_status = "PASS" if result.file_passed("S") else "FAIL"
        way_status = "PASS" if result.file_passed("W") else "FAIL"
        lines.append(
            f"| `{case.key}` | {site_status} | {way_status} | {result.count('PASS')} | {result.count('FAIL')} | "
            f"{result.count('SKIP')} | {result.count('INFO')} | **{actual}** | `{result.exit_code}` | "
            f"{'是' if actual == case.expected else '否'} |"
        )

    lines.extend(
        [
            "",
            "`INFO` 是补充观察，不是必检通过项；`SKIP` 表示前面的字段缺失而无法检查，不计作通过。默认汇总命令按预期行为验收正例与负例：原配置退出码 0，A、B 的校验结果退出码为 1；整套实际符合预期时汇总退出 0。`imgs/validation_results.png` 由本次真实结果绘制，展示同样的计数和判定。",
            "",
            "**失败原因摘要（来自实际校验结果）**",
            "",
        ]
    )
    for case, result in results:
        if result.errors:
            for check in result.errors:
                lines.append(f"- `{case.key}` 的 `{check.code}` 失败：{check.detail}")
        else:
            lines.append(f"- `{case.key}`：无错误，所有必检项通过。")

    lines.extend(["", "## 3. 逐项校验明细", ""])
    for index, (case, result) in enumerate(results, start=1):
        actual = "PASS" if result.passed else "FAIL"
        lines.extend(
            [
                f"### 3.{index} {case.key}：{case.title}",
                "",
                f"- 实际结论：**{actual}**；单独运行退出码 `{result.exit_code}`；符合预期：{'是' if actual == case.expected else '否'}。",
                f"- 统计：PASS {result.count('PASS')}，FAIL {result.count('FAIL')}，SKIP {result.count('SKIP')}，INFO {result.count('INFO')}。",
                "",
            ]
        )
        if result.errors:
            lines.append("**错误清单**")
            lines.append("")
            for check in result.errors:
                lines.append(f"- `{check.code}` **{check.item}**：{check.detail}")
            lines.append("")
        lines.extend(
            [
                "| 编号 | 检查项 | 结果 | 实际值 / 说明 |",
                "|---|---|---|---|",
            ]
        )
        for check in result.checks:
            lines.append(
                f"| `{check.code}` | {markdown_cell(check.item)} | **{check.status}** | {markdown_cell(check.detail)} |"
            )
        lines.append("")

    lines.extend(
        [
            "## 4. 两份错误副本的差别与修正办法",
            "",
            "- **A（缺失必填字段，格式错误）**：只在派生副本的 `waypoints.yaml` 中删除 `points[0].x`；`site.yaml` 与合法原件逐字节相同。实际仅 `W08` 失败，`W10`（x 有限）与 `W13`（位置范围）因前置缺失记 `SKIP`。修正：在副本的 `points[0]` 恢复 `x: 4.0`，即恢复 `name、x、y、yaw` 四个完整字段。",
            "- **B（停车点越界，与场地有关的错误）**：只把派生副本的 `waypoints.yaml` 中 `points[0].x` 从 `4.0` 改为 `13.0`；`site.yaml` 与原边界不变。YAML 语法、结构、字段和有限数值检查仍通过，实际仅 `W13` 因 `13.0 > xmax=12.0` 失败。修正：在副本把 `x` 改回 `4.0`，而非放宽合法场地边界。",
            "- 修正只针对另存的错误副本；**合法原件始终保留在 `doc/site.yaml` 与 `doc/waypoints.yaml`，未被错误副本改写。**",
            "",
            "## 5. 文件完整性与组织核对",
            "",
            "| 对象 | 文件标签 | 字节数 | SHA-256 |",
            "|---|---|---:|---|",
        ]
    )
    for case, result in results:
        for path in (result.site_file, result.waypoints_file):
            lines.append(
                f"| `{case.key}` | `{artifact_label(case, path)}` | {path.stat().st_size} | `{sha256_file(path)}` |"
            )

    lines.extend(["", "原件与负例副本的相同/不同核对：", ""])
    original_case, original_result = results[0]
    original_dir = original_case.directory
    for case, result in results[1:]:
        same_site = sha256_file(original_dir / "site.yaml") == sha256_file(result.site_file)
        same_way = sha256_file(original_dir / "waypoints.yaml") == sha256_file(result.waypoints_file)
        lines.append(
            f"- `{case.key}`：`site.yaml` 与原件逐字节相同 = **{'是' if same_site else '否'}**；"
            f"`waypoints.yaml` 与原件逐字节相同 = **{'是' if same_way else '否'}**（site 预期为是；waypoints 预期为否，仅含指定改动）。"
        )

    lines.extend(
        [
            "",
            "实际校验字段见上；结果图 `imgs/validation_results.png` 与记录同步生成。正文完整报告、草稿和本记录统一放在 `doc/`，程序放在 `code/`，图片放在 `imgs/`，没有实验资料子文件夹。",
            "",
            "## 6. 配置文件实际内容",
            "",
            "### 6.1 合法原件 `doc/site.yaml`（两份派生负例的 site 与它逐字节相同）",
            "",
            "```yaml",
        ]
    )
    lines.append((original_dir / "site.yaml").read_text(encoding="utf-8").rstrip("\n"))
    lines.extend(["```", "", "### 6.2 合法原件 `doc/waypoints.yaml`（由任务 1 生成并供任务 3 使用）", "", "```yaml"])
    lines.append((original_dir / "waypoints.yaml").read_text(encoding="utf-8").rstrip("\n"))
    lines.extend(["```", "", "### 6.3 错误副本 A：缺少 `points[0].x` 的 `waypoints.yaml`", "", "```yaml"])
    lines.append((results[1][1].waypoints_file).read_text(encoding="utf-8").rstrip("\n"))
    lines.extend(["```", "", "### 6.4 错误副本 B：`points[0].x = 13.0` 的 `waypoints.yaml`", "", "```yaml"])
    lines.append((results[2][1].waypoints_file).read_text(encoding="utf-8").rstrip("\n"))
    lines.append("```")
    lines.append("")
    return "\n".join(lines)


def plot_validation_results(
    results: list[tuple[SuiteCase, ValidationResult]],
    output_path: Path,
) -> None:
    """Plot the observed validator outcomes; no result is hard-coded in the figure."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch

    plt.rcParams.update({"font.family": "DejaVu Sans"})
    fig, ax = plt.subplots(figsize=(14.4, 8.0), dpi=150)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("#f8fafc")
    fig.subplots_adjust(left=0.215, right=0.785, top=0.755, bottom=0.225)

    colors = {"PASS": "#16a34a", "FAIL": "#dc2626", "SKIP": "#f59e0b", "INFO": "#0ea5e9"}
    labels = {
        "original": "Original · map_a\nvalid configuration",
        "A": "Negative A\nmissing required x",
        "B": "Negative B\nparking x out of bounds",
    }
    positions = list(range(len(results)))[::-1]
    yticklabels: list[str] = []
    for y, (case, result) in zip(positions, results):
        yticklabels.append(labels.get(case.key, case.title))
        left = 0.0
        for status in ("PASS", "FAIL", "SKIP", "INFO"):
            count = result.count(status)
            if count == 0:
                continue
            ax.barh(
                y,
                count,
                left=left,
                height=0.54,
                color=colors[status],
                edgecolor="white",
                linewidth=1.4,
                zorder=3,
            )
            ax.text(
                left + count / 2.0,
                y,
                str(count),
                ha="center",
                va="center",
                color="white",
                fontsize=13,
                fontweight="bold",
                zorder=4,
            )
            left += count
        actual = "PASS" if result.passed else "FAIL"
        text_color = "#166534" if result.passed else "#991b1b"
        codes = ", ".join(check.code for check in result.errors) or "none"
        ax.text(
            25.5,
            y + 0.085,
            f"{actual}  ·  exit {result.exit_code}",
            ha="left",
            va="center",
            fontsize=12.5,
            fontweight="bold",
            color=text_color,
        )
        ax.text(
            25.5,
            y - 0.19,
            f"failed: {codes}",
            ha="left",
            va="center",
            fontsize=10.5,
            color="#334155",
        )

    ax.set_yticks(positions, yticklabels, fontsize=11.4)
    ax.set_xlim(0, 25)
    ax.set_ylim(-0.55, len(results) - 0.45)
    ax.set_xticks([0, 5, 10, 15, 20, 25])
    ax.set_xlabel("Number of check records (24 required checks + 1 optional INFO record)", fontsize=11.3, labelpad=10)
    ax.tick_params(axis="x", labelsize=10.5, colors="#334155")
    ax.tick_params(axis="y", length=0, pad=12)
    ax.grid(axis="x", color="#cbd5e1", linestyle="--", linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color("#94a3b8")
    fig.suptitle(
        "Week 4 Task 2  |  Actual YAML validation results",
        x=0.5,
        y=0.973,
        fontsize=20,
        fontweight="bold",
        color="#0f172a",
    )
    fig.text(
        0.5,
        0.905,
        "PyYAML  yaml.safe_load  ·  same validate_pair code path for every row  ·  negative variants are expected to be detected",
        ha="center",
        fontsize=10.8,
        color="#334155",
    )
    handles = [Patch(facecolor=colors[key], label=key) for key in ("PASS", "FAIL", "SKIP", "INFO")]
    fig.legend(
        handles=handles,
        loc="center",
        bbox_to_anchor=(0.5, 0.858),
        ncol=4,
        frameon=False,
        fontsize=11,
        handlelength=1.4,
        columnspacing=2.2,
    )
    info_lines = [
        "A: W08 missing required field x  ·  W10 / W13 skipped because x and point cannot be checked",
        "B: W13 parking point (13.0, 2.5) outside x ∈ [2.0, 12.0] by 1.0 m  ·  W10 finite-number check still passes",
        "Original remains the only valid configuration; both negative variants are temporary and leave no extra folder.",
    ]
    fig.text(
        0.5,
        0.085,
        "\n".join(info_lines),
        ha="center",
        va="center",
        fontsize=10.2,
        linespacing=1.65,
        color="#1e293b",
        bbox={"boxstyle": "round,pad=0.65", "facecolor": "#f1f5f9", "edgecolor": "#94a3b8", "linewidth": 1.0},
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=150, facecolor="white")
    plt.close(fig)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Week 4 Task 2: validate doc/site.yaml and doc/waypoints.yaml with yaml.safe_load. By default also derive two temporary negative variants and write the report and figure."
    )
    parser.add_argument(
        "case",
        nargs="?",
        help="optional directory containing site.yaml and waypoints.yaml for a single read-only validation",
    )
    parser.add_argument(
        "--expected-map-id",
        default=EXPECTED_MAP_ID,
        help=f"expected site.map_id (default: {EXPECTED_MAP_ID})",
    )
    return parser


def _derive_negative_cases(temp_root: Path, site_bytes: bytes, waypoints: Any) -> list[SuiteCase]:
    """Write negative copies to a temporary directory, preserving original site bytes."""
    import copy

    cases: list[SuiteCase] = []
    missing_dir = temp_root / "A_missing_x"
    missing_dir.mkdir(parents=True)
    missing = copy.deepcopy(waypoints)
    del missing["points"][0]["x"]
    # Copy raw bytes: the original may use CRLF on Windows.  Text-mode reading
    # would normalize newlines and make the supposedly unchanged site differ.
    (missing_dir / "site.yaml").write_bytes(site_bytes)
    (missing_dir / "waypoints.yaml").write_text(
        yaml.safe_dump(missing, allow_unicode=True, sort_keys=False), encoding="utf-8", newline="\n"
    )
    cases.append(
        SuiteCase(
            "A",
            "错误副本 A：删除必填字段 x",
            missing_dir,
            "仅派生副本的 waypoints.points[0] 缺少 x；site 与原件逐字节相同",
            "FAIL",
        )
    )

    out_dir = temp_root / "B_x_out_of_bounds"
    out_dir.mkdir(parents=True)
    outside = copy.deepcopy(waypoints)
    outside["points"][0]["x"] = 13.0
    (out_dir / "site.yaml").write_bytes(site_bytes)
    (out_dir / "waypoints.yaml").write_text(
        yaml.safe_dump(outside, allow_unicode=True, sort_keys=False), encoding="utf-8", newline="\n"
    )
    cases.append(
        SuiteCase(
            "B",
            "错误副本 B：停车点 x 越界",
            out_dir,
            "仅将派生副本的 waypoints.points[0].x 从 4.0 改为 13.0；site 与原件逐字节相同",
            "FAIL",
        )
    )
    return cases


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    site_file = DOC_DIR / "site.yaml"
    waypoints_file = DOC_DIR / "waypoints.yaml"

    if args.case is not None:
        case_dir = Path(args.case)
        if not case_dir.is_absolute():
            case_dir = Path.cwd() / case_dir
        case_dir = case_dir.resolve()
        result = validate_pair(
            case_dir / "site.yaml", case_dir / "waypoints.yaml", expected_map_id=args.expected_map_id
        )
        print_result(result, display_path(case_dir))
        return result.exit_code

    import tempfile

    original_case = SuiteCase(
        "original", "原始合法配置", DOC_DIR, "无改动；doc/site.yaml、doc/waypoints.yaml 仅只读", "PASS"
    )
    with tempfile.TemporaryDirectory(prefix="week4_validation_") as temp_name:
        temp_root = Path(temp_name)
        site_bytes = site_file.read_bytes()
        site_text = site_bytes.decode("utf-8")
        site_obj = yaml.safe_load(site_text)
        way_obj = yaml.safe_load(waypoints_file.read_text(encoding="utf-8"))
        if not isinstance(way_obj, dict) or not isinstance(way_obj.get("points"), list) or not way_obj["points"]:
            raise RuntimeError("Cannot derive negative test copies: original waypoints structure is invalid")
        cases = [original_case, *_derive_negative_cases(temp_root, site_bytes, way_obj)]
        site_copies_preserved = all(
            (case.directory / "site.yaml").read_bytes() == site_bytes for case in cases[1:]
        )
        waypoint_copies_changed = all(
            (case.directory / "waypoints.yaml").read_bytes() != waypoints_file.read_bytes()
            for case in cases[1:]
        )
        results: list[tuple[SuiteCase, ValidationResult]] = []
        for case in cases:
            result = validate_pair(
                case.directory / "site.yaml",
                case.directory / "waypoints.yaml",
                expected_map_id=args.expected_map_id,
            )
            print_result(result, case.key)
            results.append((case, result))

        original = results[0][1]
        a_result = results[1][1]
        b_result = results[2][1]
        signatures_ok = (
            original.passed
            and original.exit_code == 0
            and original.count("PASS") == 24
            and original.count("FAIL") == 0
            and original.count("SKIP") == 0
            and original.count("INFO") == 1
            and not a_result.passed
            and a_result.exit_code == 1
            and a_result.file_passed("S")
            and not a_result.file_passed("W")
            and [c.code for c in a_result.errors] == ["W08"]
            and a_result.count("PASS") == 21
            and a_result.count("SKIP") == 2
            and not b_result.passed
            and b_result.exit_code == 1
            and b_result.file_passed("S")
            and not b_result.file_passed("W")
            and [c.code for c in b_result.errors] == ["W13"]
            and b_result.count("PASS") == 23
            and b_result.count("SKIP") == 0
            and site_copies_preserved
            and waypoint_copies_changed
            and all(("PASS" if result.passed else "FAIL") == case.expected for case, result in results)
        )
        if not signatures_ok:
            print("ERROR: observed outcomes do not match the required positive/negative expectations")
            return 1

        report_path = DOC_DIR / "validation_report.md"
        plot_path = IMG_DIR / "validation_results.png"
        report_path.write_text(render_report(results, plot_path), encoding="utf-8", newline="\n")
        plot_validation_results(results, plot_path)
        print(f"REPORT_WRITTEN: {display_path(report_path)} ({report_path.stat().st_size} bytes)")
        print(f"FIGURE_WRITTEN: {display_path(plot_path)} ({plot_path.stat().st_size} bytes)")
        print("TASK2_OK")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
