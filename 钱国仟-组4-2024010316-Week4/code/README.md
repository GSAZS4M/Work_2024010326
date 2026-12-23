# Week 4 代码说明

项目：基于小车的定点巡检与拍照——巡检点位与导航目标预览。  

本目录只放老师要求的 5 个文件。所有命令都从 **Week4 项目根目录**执行；脚本用 `Path(__file__).resolve().parents[1]` 定位根目录，所以不依赖启动时所在盘符，但规范运行位置是项目根目录。

## 1. 文件职责

| 文件 | 作用 | 实际输出（均在指定目录） |
|---|---|---|
| `calculate_yaw.py` | 任务 1：由设备坐标减停车点坐标，`atan2(dy,dx)` 求相机/车头偏航，写合法原件并画带尺寸俯视图 | `doc/site.yaml`、`doc/waypoints.yaml`、`imgs/map_overview.png` |
| `validate_config.py` | 任务 2：用 `yaml.safe_load` 读合法原件，检查格式、字段、类型、边界顺序及闭区间；运行期另派生两份负例走同一校验函数 | `doc/validation_report.md`、`imgs/validation_results.png` |
| `export_goal.py` | 任务 3：重新确认合法原件通过校验且散列未变，位置加 `z=0`，角度转弧度后按 `(0,0,sin(θ/2),cos(θ/2))` 生成四元数；另导出 +70° 的错误朝向负例 | `doc/goal_preview.json`、`doc/goal_wrong_orientation.json`、`imgs/direction_comparison.png` |
| `readback.py` | 独立读回两个目标文件，检查结构、位置合法、单位纯偏航四元数，从磁盘的 `z,w` 用 `2*atan2(z,w)` 恢复偏航并折算角差，判定 `MATCH` / `DEVIATION_DETECTED` | `imgs/goal_readback.png`、终端实际回显 |
| `README.md` | 运行方法、路径、输入输出和验收口径 | 本说明 |

## 2. 环境与依赖

实际检查环境：Windows 11 64 位；Python **3.13.2**；已实际导入 PyYAML **6.0.5**、Matplotlib **3.10.6**、NumPy **2.3.2**。Matplotlib 使用无窗口的 `Agg` 后端保存 PNG。初始默认全局 Python 缺少 PyYAML，最初在项目内隔离虚拟环境安装了 PyYAML，未覆盖全局包；按老师严格目录规定整理后，该隔离环境整体移至项目外，最终 `Week4/` 不留 `.venv`、`audit` 或临时目录，只含规定的三个文件夹。

若在另一台机器复现，请使用已安装上述包的 Python 解释器（或按团队环境在自己的项目外虚拟环境安装）。下面用 `python` 表示该解释器；在本机最终实测时，这个 `python` 是项目外临时虚拟环境的 Python 3.13.2，未写入全局环境。示例（PowerShell，命令在 `Week4` 根目录运行）：

```powershell
python -m pip install PyYAML==6.0.5 matplotlib==3.10.6 numpy==2.3.2
```

不需要安装 ROS、地图服务或任何硬件驱动；本实验是离线配置、校验、目标导出与几何复核。

## 3. 推荐运行顺序

```powershell
python code/calculate_yaw.py
python code/validate_config.py
python code/export_goal.py
python code/readback.py
```

- **脚本不要求先切换工作目录到 `code/`**；应在 Week4 根目录运行上述相对路径。脚本写入只有 `doc/` 和 `imgs/`，不会创建 `map_a/`、`invalid_cases/`、`audit/` 等额外文件夹。
- 所有脚本使用 `UTF-8`，成功时退出码 0；出现不符合预期的数据或校验状态会抛出异常/返回非零。
- 重新运行会按相同规则重建确定性生成物。原始合法配置与错误负例始终分文件；错误副本不覆盖合法原件，正确目标也不被错误朝向文件覆盖。

## 4. 各程序细节

### 4.1 `calculate_yaw.py`

```powershell
python code/calculate_yaw.py
```

- 地图 `map_a`，`frame=map`，单位米；0° 沿 +x，逆时针为正。
- 停车点 `inspection_point_1 = (4.0, 2.5)` m；设备 `(8.0, 5.5)` m；边界 `x∈[2.0,12.0]`、`y∈[1.5,9.5]` m。
- `dx = 8.0 - 4.0 = +4.0 m`，`dy = 5.5 - 2.5 = +3.0 m`，两者非零且绝对值不等。
- `θ = atan2(3.0,4.0) = 0.6435011087932844 rad`，`yaw = 36.86989764584402°`（YAML 中按 Python 实际浮点写出）。
- 写 `doc/site.yaml`、`doc/waypoints.yaml`，从磁盘 `safe_load` 回读后重算方向，并生成 `imgs/map_overview.png`。成功末尾回显 `TASK1_OK`。

### 4.2 `validate_config.py`

```powershell
python code/validate_config.py
```

- 对 `doc/site.yaml`、`doc/waypoints.yaml` 只读调用 `yaml.safe_load`。必检 24 项：场地 `S01–S11`，点位 `W01–W13`；`S12` 仅是额外 `INFO`（设备也在边界闭区间内），不计作通过。`SKIP` 表示前置字段缺失而无法继续，不算通过。
- **合法原件：** `PASS=24, FAIL=0, SKIP=0, INFO=1`，单独校验退出码 0。
- **负例 A（缺必填字段）：** 只在系统临时目录派生一份 `waypoints.yaml`，删 `points[0].x`；`site.yaml` 与原配置逐字节相同。实际仅 `W08` FAIL，`W10/W13` SKIP，`PASS=21, FAIL=1, SKIP=2, INFO=1`，退出码 1。
- **负例 B（越界）：** 只在临时目录派生一份 `waypoints.yaml`，将 `points[0].x` 从 4.0 改 13.0；`site.yaml` 不变。实际 `W10` 仍 PASS（13.0 是有限数），仅 `W13` FAIL（13.0 超出 x 上界 12.0 共 1.0 m），`PASS=23, FAIL=1, SKIP=0, INFO=1`，退出码 1。
- 默认汇总流程实际走同一 `validate_pair`，通过全部预期后生成 `doc/validation_report.md`（每项状态、实际值、负例全文、修正办法、哈希）与 `imgs/validation_results.png`（真实计数条形图），末尾打印 `TASK2_OK` 并退出 0。临时负例退出时自动删除，不产生实验资料子文件夹；其内容已记录在报告内。
- 也支持只校验一个显式目录：`python code/validate_config.py 某个目录`，该模式只读、不写报告或图片。默认无需参数。

### 4.3 `export_goal.py`

```powershell
python code/export_goal.py
```

- 唯一输入位姿来自 `doc/site.yaml` 与 `doc/waypoints.yaml`。脚本先再次调用任务 2 校验，并核对合法原件基线 SHA-256，防止误用错误副本。
- `doc/goal_preview.json`：由合法偏航 `36.86989764584402°` 生成。顶层恰为 `name, frame_id, position, orientation`；`position={x:4.0,y:2.5,z:0.0}`；`orientation={x:0.0,y:0.0,z:0.31622776601683794,w:0.9486832980505138}`；无额外 `yaw` 字段。
- `doc/goal_wrong_orientation.json`：仅作检测负例。保持 `name/frame_id/position` 与原目标一致，把设计偏航改为 `106.86989764584402°`（原件 +70°）并用同一四元数公式重新生成。实际 `z=0.8031810063152047,w=0.5957350678737109`，合法位置、仍归一化，但由四元数恢复的车头方向约 106.87°，比设备方向偏转 +70°。
- 从磁盘回读两个 JSON 的实际 `orientation.z/w` 做 13 项 `R01–R13` 检查，绘制同图双栏 `imgs/direction_comparison.png`。正确目标 `MATCH`，错误朝向 `DEVIATION_DETECTED`。成功末尾 `TASK3_OK`。它不再写额外的 `task3_report.md`；过程说明统一在 `doc/实验过程记录.md`。
- **下一周只用 `doc/goal_preview.json`；`doc/goal_wrong_orientation.json` 绝不能用作车辆目标。**

### 4.4 `readback.py`

```powershell
python code/readback.py
```

- 独立于 `export_goal.py` 的写文件及绘图代码；只导入任务 2 的校验函数确认源配置合法。重新打开 `doc/goal_preview.json` 与 `doc/goal_wrong_orientation.json`，执行严格 JSON（拒绝 NaN/Infinity）、顶层及子字段、有限实数且排除布尔、源点/参考系一致、位置闭区间、纯偏航 `x=y=0`、单位范数等检查。
- 仅用磁盘读回的 `orientation.z,w`：`theta=2*atan2(z,w)` 弧度，`degrees` 转度，`wrap_deg(recovered - atan2(dy,dx direction))` 到 `[-180°,180°)`；`abs(delta)<=1.0°` 为 `MATCH`，否则 `DEVIATION_DETECTED`。阈值 1° 是本程序的检测选择。
- 正确目标实际 `theta=0.6435011087932844 rad`、`yaw=36.86989764584402°`、`delta=0.0°`、`MATCH`。错误朝向实际 `theta=1.865231585189315 rad`、`yaw=106.86989764584402°`、`delta=70.0°`、`DEVIATION_DETECTED`。两者位置均 `(4.0,2.5,0.0)` 合法，`||q||=0.9999999999999999`，`|norm-1|=1.110223e-16`。
- 生成 `imgs/goal_readback.png`：左为从磁盘读回的航向角与设备方向对照，右为整圈折算后的绝对偏差对 1° 容差，底部为实际原始字段和反算结果。末尾 `READBACK_OK`。

## 5. 相对路径与最终目录

Markdown 报告/记录都位于 `doc/`，引用图片必须写 `../imgs/文件名.png`。代码引用路径写 `code/文件名.py`（从项目根目录看）。最终文件清单：

```text
Week4/
├── Week4任务要求.md                  （原有任务说明，保持不动）
├── code/
│   ├── README.md
│   ├── calculate_yaw.py
│   ├── export_goal.py
│   ├── readback.py
│   └── validate_config.py
├── doc/
│   ├── team_钱国仟_week4_draft.md
│   ├── team_钱国仟_week4_final.md
│   ├── waypoints.yaml
│   ├── site.yaml
│   ├── goal_preview.json
│   ├── goal_wrong_orientation.json
│   ├── validation_report.md
│   └── 实验过程记录.md
└── imgs/
    ├── map_overview.png
    ├── direction_comparison.png
    ├── validation_results.png
    └── goal_readback.png
```

