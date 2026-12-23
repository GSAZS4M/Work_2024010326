# Week 4 实验报告


## 摘要

| 任务 | 核查对象 | 实际结果 |
|---|---|---|
| 任务 1 | 场地 `map_a`、俯视图、停车点与设备坐标、YAML、`atan2` | **通过。** Δx=+4.0 m，Δy=+3.0 m，yaw=36.86989764584402°；写入 `doc/site.yaml`、`doc/waypoints.yaml` 后回读重算差为 0° |
| 任务 2 | `yaml.safe_load`、字段/类型/边界校验、两类错误副本 | **通过。** 原件 PASS 24、FAIL 0、SKIP 0、INFO 1；A 触发 W08 缺必填字段，B 触发 W13 停车点越界；两者均按预期返回 1 |
| 任务 3 | 导航目标 JSON、四元数反算、整圈折算、方向对照 | **通过（离线的读回与几何复核）。** 正确目标反算偏航 36.86989764584402°，偏差 0°，`MATCH`；位置合法但朝向错误的副本反算约 106.87°，偏差 70°，`DEVIATION_DETECTED` |
| 工程与交付 | 四份可执行交付脚本、输出位置、原始配置保留、四张 PNG、报告预览 | **通过。** 均从项目根目录实际运行；程序只写 `doc/` 或 `imgs/`；原配置未被错误副本覆盖；全部图片由程序真实生成并核验可读 |

**最终保留给下一步的唯一正确目标是 `doc/goal_preview.json`。** `doc/goal_wrong_orientation.json` 只用于验证能否识别错误朝向，绝不能下发给车辆。

## 1. 实验环境、文件组织与复现

### 1.1 实际环境

| 项目 | 实际检查结果 |
|---|---|
| 操作系统 | Windows 11，64 位 |
| Python | **3.13.2**；默认解释器 `C:\Users\87923\AppData\Local\Programs\Python\Python313\python.exe` |
| PyYAML | **6.0.5**，可正常导入并完成 YAML 读取 |
| Matplotlib | **3.10.6**，保存图片使用无窗口 `Agg` 后端 |
| NumPy | **2.3.2**，可正常导入并用于数组与坐标处理 |
| 运行解释器 | 独立虚拟环境中的 Python 3.13.2；实验未修改系统 Python 环境 |
| 任务书 | 原有的 `Week4任务要求.md` 存在、UTF-8 可读（4419 字节、75 行），未改写 |

以上版本均为实验实际运行时的版本。

### 1.2 最终目录：只保留规定的三个文件夹

```text
Week4/
├── Week4任务要求.md                  
├── doc/
│   ├── team_钱国仟_week4_final.md
│   ├── waypoints.yaml
│   ├── site.yaml
│   ├── goal_preview.json
│   ├── goal_wrong_orientation.json
│   ├── validation_report.md
│   └── 实验过程记录.md
├── imgs/
│   ├── map_overview.png
│   ├── direction_comparison.png
│   ├── validation_results.png
│   └── goal_readback.png
└── code/
    ├── calculate_yaw.py
    ├── validate_config.py
    ├── export_goal.py
    ├── readback.py
    └── README.md
```

最终核查：根目录只有 `doc/`、`imgs/`、`code/` 三个文件夹及原有的 `Week4任务要求.md`。三个文件夹内文件齐全，共 17 个交付文件加 1 个原任务书，无其他子文件夹或缓存。

合法配置原件统一存于 `doc/`，由 `site.yaml` 的 `map_id: map_a` 标识。两份错误副本由校验程序在运行时派生到系统临时目录并立即校验，退出时自动删除；其内容、散列和逐项判断保存在 `validation_report.md`。

### 1.3 从项目根目录实际运行

在本机最终实测时，下面 `python` 指 1.1 所述的隔离解释器。四个命令全部在 Week4 根目录执行，不需要先进入 `code/`。

```powershell
python code/calculate_yaw.py
python code/validate_config.py
python code/export_goal.py
python code/readback.py
```

| 次序 | 实际运行的命令 | 实际回显与结果 | 退出码 |
|---:|---|---|---:|
| 1 | `python code/calculate_yaw.py` | 写 `doc/site.yaml`、`doc/waypoints.yaml` 和 `imgs/map_overview.png`；回读偏航与重算差 `0.0e+00 deg`；`TASK1_OK` | 0 |
| 2 | `python code/validate_config.py` | 原件 PASS 24；临时 A 仅 W08 FAIL；临时 B 仅 W13 FAIL；三者均符合预期；写 `doc/validation_report.md`、`imgs/validation_results.png`；`TASK2_OK` | 0（整套符合预期；A、B 的单独校验结果应各为退出 1） |
| 3 | `python code/export_goal.py` | 先复核合法原件 PASS 24；写两份独立 JSON 与 `imgs/direction_comparison.png`；回读正确目标 `MATCH`、错误副本 `DEVIATION_DETECTED`；`TASK3_OK` | 0 |
| 4 | `python code/readback.py` | 独立打开两个已保存 JSON，逐项检查格式/位置/单位四元数并反算；输出 `imgs/goal_readback.png`；`READBACK_OK` | 0 |

所有 Python 程序均由 `Path(__file__).resolve().parents[1]` 定位 Week4 根目录。生成物只写到 `doc/` 和 `imgs/`；只读校验副本由系统自动管理的临时目录承载，不写入任何其他项目子文件夹。`code/README.md` 记录各脚本职责、输入输出、命令和异常口径。

### 1.4 磁盘实读与最终文件完整性

最终四个可执行脚本只使用合法原件作为任务 3 的输入；重新打开磁盘 YAML/JSON 得到 Python `dict`，位置和数值来自文件而不是报告手抄。关键文件实测如下（PNG 为磁盘原始字节的 SHA-256）。

| 磁盘文件 | 大小 | 实际格式/尺寸 | SHA-256 |
|---|---:|---|---|
| `doc/site.yaml` | 106 B | YAML，`dict`，map_a | `a31f7689c8e39665f1b7ee34f6ab2868375179a7e308c7e1453e969fc47788ca` |
| `doc/waypoints.yaml` | 95 B | YAML，`dict`，单点列表 | `80411c0f525818bca3406107370a3ebbd831b75439b60068f260436bc3ddc548` |
| `doc/goal_preview.json` | 228 B | JSON，`dict`，正确目标 | `3003fdb906408b4b76460ad806368d5a0ba39b72fb53939d7b1a8fc30fe4f702` |
| `doc/goal_wrong_orientation.json` | 227 B | JSON，`dict`，错误朝向负例 | `602dec50f55c4caffcfcf07a114eaab870551342ece415129c15435868d38706` |
| `imgs/map_overview.png` | 208085 B | 1856 × 1408，RGBA PNG | `693093fa5b8c073cb0981d79cf2d9e20e8a4ffed0ab9ffb72341465cf9a08ecd` |
| `imgs/validation_results.png` | 152344 B | 2160 × 1200，RGBA PNG | `889d0372250438a0b75eeff30bf14613a50914123b85a2d8f3af738c1fc254f5` |
| `imgs/direction_comparison.png` | 337831 B | 3008 × 1792，RGBA PNG | `17134bb09a24923875c5c4d1890ca2cce675422c7fc007ccec0cf14a032a5345` |
| `imgs/goal_readback.png` | 336965 B | 2400 × 1440，RGBA PNG | `9cc03d0c03673220062fbf1508de0a630256482c13373118ab3d23031ae2b618` |

四张 PNG 均为程序实际生成的实验图，报告中所有图片均以相对路径 `../imgs/…` 引用。原始 `site.yaml` 与 `waypoints.yaml` 未被错误副本覆盖，始终是任务 3 唯一输入的合法原件。

## 2. 任务 1：计算朝向并编写配置

### 2.1 场地、坐标与 `atan2`

地图 `map_a`，参考系 `map`，单位米；0° 指向 +x，逆时针为正。自选矩形停车区（闭区间）为 x∈[2.0, 12.0] m、y∈[1.5, 9.5] m，宽 10.0 m、高 8.0 m。区内停车点 P1=`inspection_point_1` 取 (4.0, 2.5) m，设备 D1 取 (8.0, 5.5) m，两者都在边界内。

相机朝车头安装，前向由设备坐标减停车点坐标得到：

```text
Δx = x_device − x_parking = 8.0 − 4.0 = +4.0 m
Δy = y_device − y_parking = 5.5 − 2.5 = +3.0 m
θ  = atan2(Δy, Δx) = atan2(+3.0, +4.0) = 0.6435011087932844 rad
yaw = degrees(θ) = 36.86989764584402°
```

Δx、Δy 均非零且绝对值不相等（4.0≠3.0）；方向向量在第一象限，约 36.87°，与图上从 +x 逆时针量起的紫色角弧一致。`code/calculate_yaw.py` 用 Python `math.atan2`/`math.degrees` 实际计算，写 YAML 后再从磁盘 `yaml.safe_load` 回读，用回读点与设备坐标重算，偏差实际为 `0.0e+00 deg`。

### 2.2 实际 YAML 原件

`doc/site.yaml` 实际读回内容：

```yaml
map_id: map_a
bounds:
  xmin: 2.0
  xmax: 12.0
  ymin: 1.5
  ymax: 9.5
device:
  x: 8.0
  y: 5.5
```

`doc/waypoints.yaml` 实际读回内容：

```yaml
frame: map
points:
- name: inspection_point_1
  x: 4.0
  y: 2.5
  yaw: 36.86989764584402
```

`frame` 为 `map`；`points` 是长度为 1 的列表，唯一元素的 `name` 非空，`yaw` 以度记录。路径和文件名严格按最终规定；场景标识由 `map_id` 体现。

### 2.3 自绘带尺寸俯视图

![任务 1 实际生成的 map_a 带尺寸俯视图](../imgs/map_overview.png)

该图由 `code/calculate_yaw.py` 用 Matplotlib 从实际配置数据绘制，不是手工拼图。图上标明 `map_a`、`frame: map`、单位米、原点 O=(0,0)、+x 与 +y 方向；浅蓝矩形与 `site.bounds` 一致，并标横向 10.0 m、纵向 8.0 m；绿色圆点为 P1(4.0,2.5)，橙色方块为 D1(8.0,5.5)；红色粗箭头为 P1→D1，紫色角弧及底部标注给出 `dx=+4.0`、`dy=+3.0`、`yaw=36.869898°`（显示舍入，文件值为 `36.86989764584402`）。

实际 PNG 为 1856×1408、208085 字节，散列见 1.4。**任务 1 结论：通过。**

## 3. 任务 2：检查格式与停车范围

### 3.1 校验设计

`code/validate_config.py` 对磁盘原件直接使用 `yaml.safe_load`，不使用 `eval` 等替代。场地检查 `S01–S11`、点位检查 `W01–W13`，共 24 个必检项；`S12` 是额外 `INFO` 观察设备是否位于边界闭区间内，不充当必检通过项。检查范围包括映射与列表结构、必填字段、`map_id`、`frame`、单点列表、名称非空、有限实数且排除布尔值、边界顺序以及点是否位于**从读入配置取得的**闭区间内。`SKIP` 表示前置字段缺失而不能继续判断，不计作通过；任何 `FAIL` 使该配置退出码为 1。

默认运行时，程序只读合法原件，再在系统临时目录实际派生两份独立的 `waypoints.yaml` 负例；每份负例的 `site.yaml` 用原始字节复制，确保与合法原件逐字节一致。三份配置走同一个 `validate_pair`，程序对预期结果、错误编号、计数和原件字节保留作断言，全部符合才写记录并退出 0。

### 3.2 实际校验统计

| 对象 | 相对合法原件的改动 | site.yaml | waypoints.yaml | PASS | FAIL | SKIP | INFO | 实际判定 | 单独校验退出码 |
|---|---|---|---|---:|---:|---:|---:|---|---:|
| `original` 原件 | 无；只读 `doc/site.yaml`、`doc/waypoints.yaml` | PASS | PASS | 24 | 0 | 0 | 1 | **PASS** | 0 |
| 临时负例 A | 仅在派生副本的 `points[0]` 删除必填字段 `x`；其余不变 | PASS | FAIL | 21 | 1 | 2 | 1 | **FAIL，识别 W08** | 1 |
| 临时负例 B | 仅将派生副本的 `points[0].x` 从 4.0 改为 13.0；site 不变 | PASS | FAIL | 23 | 1 | 0 | 1 | **FAIL，识别 W13** | 1 |

![任务 2 实际校验统计图：PASS、FAIL、SKIP、INFO 为本次真实结果](../imgs/validation_results.png)

`imgs/validation_results.png` 由 `code/validate_config.py` 读取真实校验结果后用 Matplotlib 绘制：原件为 24 PASS+1 INFO、判定 PASS/exit0；A 为 21 PASS、1 FAIL、2 SKIP、1 INFO，failed: W08；B 为 23 PASS、1 FAIL、1 INFO，failed: W13。图为 2160×1200、152344 字节，已目视确认标题、图例、堆叠条、右侧判词和底部说明不重叠。

### 3.3 两类错误的实际定位及修正

- **A：必填字段缺失，属于格式/结构错误。** 派生副本 `waypoints.points[0]` 删除了 `x`。`W08` 实际 FAIL，原因 `缺少必填字段: x`；`W10`（x 必须为有限实数）和 `W13`（点在边界内）分别因 x 缺失无法检查而 SKIP；其余检查通过。修正：在该副本的 `points[0]` 恢复 `x: 4.0`，使 `name、x、y、yaw` 完整，即可恢复 PASS；不能把 SKIP 当作通过。
- **B：停车点越界，属于与当前场地有关的范围错误。** 派生副本 `points[0].x=13.0`，YAML 语法、字段、单点结构、名称、有限数检查都合法，所以 `W10` 仍 PASS（13.0 确实是有限数）；实际只有 `W13` FAIL：`parking=(13.0, 2.5)` 的 x=13.0 大于 `site.bounds.xmax=12.0`，超出上界 1.0 m。修正：在该副本将其 x 改回 `4.0`，或按合法原件恢复，不应为迁就错误点而放宽真实场地边界。

上述修改只发生在**另行派生的错误副本**；合法原件 `doc/site.yaml` 与 `doc/waypoints.yaml` 的 SHA-256 始终为 1.4 所列值，从未被覆盖。两份错误副本全文、每个 S/W 编号的逐项实际值、错误与修正依据见同目录的 [validation_report.md](validation_report.md)；`imgs/validation_results.png` 是统计证据，逐项审计看该记录。**任务 2 结论：通过。**

## 4. 任务 3：目标位姿导出、回读反算与方向对照

### 4.1 从合法点生成两个独立目标

`code/export_goal.py` 先调用任务 2 的校验并复核合法原件基线，再取 `inspection_point_1` 的位置。绕 +z 的纯偏航四元数采用 `(x,y,z,w)` 顺序：θ=radians(yaw)，`orientation=(0,0,sin(θ/2),cos(θ/2))`，位置 `position=(x,y,0.0)`。正确目标 `doc/goal_preview.json` 实际为：

```json
{
  "name": "inspection_point_1",
  "frame_id": "map",
  "position": {"x": 4.0, "y": 2.5, "z": 0.0},
  "orientation": {"x": 0.0, "y": 0.0, "z": 0.31622776601683794, "w": 0.9486832980505138}
}
```

- **正确目标：** 用合法原件偏航 `36.86989764584402°`；228 字节，SHA-256 `3003fdb906408b4b76460ad806368d5a0ba39b72fb53939d7b1a8fc30fe4f702`。
- **错误朝向负例：** `doc/goal_wrong_orientation.json` 只作检测。保持 `name=inspection_point_1`、`frame_id=map`、`position=(4.0,2.5,0.0)` 与正确目标完全相同，将设计偏航改为 `36.86989764584402° + 70° = 106.86989764584402°`，用同一个四元数公式由新角度重新计算，实际 `orientation=(0.0,0.0,0.8031810063152047,0.5957350678737109)`；227 字节，SHA-256 `602dec50f55c4caffcfcf07a114eaab870551342ece415129c15435868d38706`。

两文件路径和名称不同、分别写入，没有改写对方；错误副本并非只改显示文字，也不是复制正确四元数。两份 JSON 顶层均恰为 `name、frame_id、position、orientation`，没有 `yaw` 字段，下面的角度全部从磁盘读回的四元数重新计算。

### 4.2 从磁盘四元数恢复偏航并整圈折算

`code/readback.py` 独立重新打开两个保存后的 JSON，实际读取 `orientation.z、w`，使用 `theta_recovered=2*atan2(z,w)` 弧度、再 `degrees()`。车头方向与设备方向的带符号差按整圈折算到 `[-180°,180°)`：`delta=((delta+180°) % 360°) − 180°`。以整圈折算后的绝对偏差与检测选择容差 `1.0°` 比较：`abs(delta)<=1.0°` 判 `MATCH`，否则判 `DEVIATION_DETECTED`。1° 是本程序的检测口径，不是把反算产生的浮点尾数当成错误偏向。

| 实际回读量 | 正确目标 `goal_preview.json` | 错误朝向 `goal_wrong_orientation.json` |
|---|---|---|
| `orientation.(x,y,z,w)` | `(0.0,0.0,0.31622776601683794,0.9486832980505138)` | `(0.0,0.0,0.8031810063152047,0.5957350678737109)` |
| 位置 `(x,y,z)` m | `(4.0,2.5,0.0)`，合法且在闭区间内 | `(4.0,2.5,0.0)`，同样合法且位置完全相同 |
| 纯偏航 `x=y=0`、有限实数、结构检查 | 全部通过 | 全部通过 |
| 四元数范数 `norm` | `0.9999999999999999` | `0.9999999999999999` |
| 范数误差 `abs(norm−1)` | `1.110e-16 ≤ 1e-9`，已归一化 | `1.110e-16 ≤ 1e-9`，已归一化 |
| 反算 `theta=2*atan2(z,w)` | `0.6435011087932844 rad` | `1.865231585189315 rad` |
| 反算偏航（度） | `36.86989764584402°` | `106.86989764584402°` |
| 设备方向（由合法坐标 `atan2(+3,+4)`） | `36.86989764584402°` | `36.86989764584402°` |
| 原始差 / 整圈折算后 `delta` | `0.0°` / `0.0°` | `70.0°` / `70.0°` |
| 绝对偏差与容差比较 | `0.0° ≤ 1.0°` | `70.0° > 1.0°` |
| 实际判定 | **MATCH** | **DEVIATION_DETECTED** |

因此格式、位置和归一化检查**不能**替代朝向正确性检查：错误副本的位置仍合法、仍是单位纯偏航四元数，但反算方向与设备方向相差 +70°，被读回程序以偏差超容差实际检出。最终保留正确 `doc/goal_preview.json`；错误副本只留作验证负例。

### 4.3 方向对照图与独立读回图

![任务 3 方向对照：左为正确目标，右为位置合法但朝向错误的副本](../imgs/direction_comparison.png)

方向对照图由 `code/export_goal.py` 根据回读后的结果在同一坐标尺度上绘制。蓝色宽箭头是由 P1、D1 坐标算出的设备方向；红色细箭头是由各文件保存的四元数恢复的车头方向；两栏停车边界、P1(4.0,2.5)、D1(8.0,5.5) 与坐标尺度一致。左图红、蓝箭头几乎重合，实际 `MATCH`、绝对偏差 0°；右图起点与蓝箭头仍不变，但红箭头明显逆时针偏到左上，标出 +70°，实际 `DEVIATION_DETECTED`。图上底部使用最终文件名 `goal_wrong_orientation.json`，读取的是实际数值。实际 PNG 为 3008×1792、337831 字节，散列见 1.4。

![任务 3 独立 readback.py 实际生成的读回与容差检查图](../imgs/goal_readback.png)

`code/readback.py` 不从导出程序的中间变量取角度，只读两份已保存 JSON，重新检查结构、位置合法性、纯偏航和归一化，独立画出 `imgs/goal_readback.png`。左栏比较蓝色设备方向与红/蓝两组恢复偏航的实际值及判词；右栏给出整圈折算后的绝对偏差和 1° 橙/绿参考阈值。实际图 2400×1440、336965 字节，标题、长文件名标签、数值标注和底部实际字段/反算证据卡均在画布内、无重叠或裁切；散列见 1.4。**任务 3 结论：离线回读、四元数反算和错误朝向识别均通过；没有实车运动数据。**

## 5. 结论

- **任务 1：** 已生成带尺寸的俯视图及合法 YAML 配置，计算结果与回读一致。
- **任务 2：** 原件全部必检项通过；缺字段副本准确定位 W08，越界副本准确定位 W13，原配置保持不变。
- **任务 3：** 正确目标通过独立四元数读回，偏差为 0°；错误朝向副本被检出 70° 偏差。最终使用 `goal_preview.json`，错误副本不得用于车辆。
- **交付：** 本报告只反映实际完成的离线配置、校验、导出、读回和绘图实验，不代表实车验证或课程平台提交。
