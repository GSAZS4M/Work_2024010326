# Week 4 任务 2：逐项校验记录

- 生成时间：`2026-12-21T11:30:14+08:00`
- 校验环境：Python `3.13.2`，PyYAML `6.0.5`
- 运行方式：从 Week4 根目录执行 `python code/validate_config.py`（Python 解释器：`C:\Users\87923\AppData\Local\Temp\week4_2024010316_runtime_venv\Scripts\python.exe`）。
- 校验方式：对磁盘文件直接调用 `yaml.safe_load`；合法原件 `doc/site.yaml`、`doc/waypoints.yaml` 只读，边界取自读回的 `site.bounds`。
- 文件组织：按老师规定只使用 `doc/`、`imgs/`、`code/`。两份错误副本仅在本次运行时由原配置派生到系统临时目录，并经同一 `validate_pair` 校验；临时目录退出时自动清理，不在 Week4 增建文件夹。副本全文、实际判断和修正办法均保存在本记录中。

## 1. 运行对象与预期

| 代号 | 检查对象 | 配置位置 | 相对原件的改动 | 预期 |
|---|---|---|---|---|
| `original` | 原始合法配置 | `doc/` | 无改动；doc/site.yaml、doc/waypoints.yaml 仅只读 | **PASS** |
| `A` | 错误副本 A：删除必填字段 x | 系统临时目录（A） | 仅派生副本的 waypoints.points[0] 缺少 x；site 与原件逐字节相同 | **FAIL** |
| `B` | 错误副本 B：停车点 x 越界 | 系统临时目录（B） | 仅将派生副本的 waypoints.points[0].x 从 4.0 改为 13.0；site 与原件逐字节相同 | **FAIL** |

## 2. 运行结果总览

| 代号 | site.yaml | waypoints.yaml | PASS | FAIL | SKIP | INFO | 实际结论 | 单独运行退出码 | 符合预期 |
|---|---|---|---:|---:|---:|---:|---|---:|---|
| `original` | PASS | PASS | 24 | 0 | 0 | 1 | **PASS** | `0` | 是 |
| `A` | PASS | FAIL | 21 | 1 | 2 | 1 | **FAIL** | `1` | 是 |
| `B` | PASS | FAIL | 23 | 1 | 0 | 1 | **FAIL** | `1` | 是 |

`INFO` 是补充观察，不是必检通过项；`SKIP` 表示前面的字段缺失而无法检查，不计作通过。默认汇总命令按预期行为验收正例与负例：原配置退出码 0，A、B 的校验结果退出码为 1；整套实际符合预期时汇总退出 0。`imgs/validation_results.png` 由本次真实结果绘制，展示同样的计数和判定。

**失败原因摘要（来自实际校验结果）**

- `original`：无错误，所有必检项通过。
- `A` 的 `W08` 失败：缺少必填字段: x
- `B` 的 `W13` 失败：parking=(13.0, 2.5) 超出 x∈[2.0, 12.0]、y∈[1.5, 9.5]：x=13.0 > xmax=12.0（超出上界 1 m）

## 3. 逐项校验明细

### 3.1 original：原始合法配置

- 实际结论：**PASS**；单独运行退出码 `0`；符合预期：是。
- 统计：PASS 24，FAIL 0，SKIP 0，INFO 1。

| 编号 | 检查项 | 结果 | 实际值 / 说明 |
|---|---|---|---|
| `S01` | site.yaml 存在、UTF-8 可读且 yaml.safe_load 成功 | **PASS** | yaml.safe_load 返回 dict |
| `S02` | site 顶层为映射（mapping） | **PASS** | 实际类型: dict |
| `S03` | site 必填顶层字段 map_id、bounds、device | **PASS** | 全部存在 |
| `S04` | map_id 为非空字符串并与期望场地一致 | **PASS** | map_id='map_a'；期望 'map_a'，一致 |
| `S05` | bounds 为映射 | **PASS** | dict |
| `S06` | bounds 必填字段 xmin、xmax、ymin、ymax | **PASS** | 全部存在 |
| `S07` | bounds 四个边界值为有限实数 | **PASS** | xmin=2.0, xmax=12.0, ymin=1.5, ymax=9.5；全部为有限实数 |
| `S08` | 边界顺序 xmin < xmax 且 ymin < ymax | **PASS** | xmin=2.0 < xmax=12.0；ymin=1.5 < ymax=9.5 |
| `S09` | device 为映射 | **PASS** | dict |
| `S10` | device 必填字段 x、y | **PASS** | 全部存在 |
| `S11` | 设备坐标 x、y 为有限实数 | **PASS** | x=8.0, y=5.5；全部为有限实数 |
| `S12` | 补充观察：设备坐标位于边界闭区间内 | **INFO** | device=(8.0, 5.5) 位于 x∈[2.0, 12.0]、y∈[1.5, 9.5] 内 |
| `W01` | waypoints.yaml 存在、UTF-8 可读且 yaml.safe_load 成功 | **PASS** | yaml.safe_load 返回 dict |
| `W02` | waypoints 顶层为映射（mapping） | **PASS** | dict |
| `W03` | waypoints 必填顶层字段 frame、points | **PASS** | 全部存在 |
| `W04` | frame 为非空字符串且值为 'map' | **PASS** | frame='map'；期望 'map'，一致 |
| `W05` | points 为列表 | **PASS** | list，实际长度 1 |
| `W06` | points 列表仅含一个点（len == 1） | **PASS** | len(points) == 1 |
| `W07` | points[0] 为映射 | **PASS** | dict |
| `W08` | points[0] 必填字段 name、x、y、yaw | **PASS** | 全部存在 |
| `W09` | points[0].name 非空 | **PASS** | name='inspection_point_1'，strip 后非空 |
| `W10` | points[0].x 为有限实数 | **PASS** | x=4.0，math.isfinite=True |
| `W11` | points[0].y 为有限实数 | **PASS** | y=2.5，math.isfinite=True |
| `W12` | points[0].yaw 为有限实数 | **PASS** | yaw=36.86989764584402，math.isfinite=True |
| `W13` | 停车点 (x, y) 位于 site.bounds 闭区间内 | **PASS** | parking=(4.0, 2.5) 在 x∈[2.0, 12.0]、y∈[1.5, 9.5] 内 |

### 3.2 A：错误副本 A：删除必填字段 x

- 实际结论：**FAIL**；单独运行退出码 `1`；符合预期：是。
- 统计：PASS 21，FAIL 1，SKIP 2，INFO 1。

**错误清单**

- `W08` **points[0] 必填字段 name、x、y、yaw**：缺少必填字段: x

| 编号 | 检查项 | 结果 | 实际值 / 说明 |
|---|---|---|---|
| `S01` | site.yaml 存在、UTF-8 可读且 yaml.safe_load 成功 | **PASS** | yaml.safe_load 返回 dict |
| `S02` | site 顶层为映射（mapping） | **PASS** | 实际类型: dict |
| `S03` | site 必填顶层字段 map_id、bounds、device | **PASS** | 全部存在 |
| `S04` | map_id 为非空字符串并与期望场地一致 | **PASS** | map_id='map_a'；期望 'map_a'，一致 |
| `S05` | bounds 为映射 | **PASS** | dict |
| `S06` | bounds 必填字段 xmin、xmax、ymin、ymax | **PASS** | 全部存在 |
| `S07` | bounds 四个边界值为有限实数 | **PASS** | xmin=2.0, xmax=12.0, ymin=1.5, ymax=9.5；全部为有限实数 |
| `S08` | 边界顺序 xmin < xmax 且 ymin < ymax | **PASS** | xmin=2.0 < xmax=12.0；ymin=1.5 < ymax=9.5 |
| `S09` | device 为映射 | **PASS** | dict |
| `S10` | device 必填字段 x、y | **PASS** | 全部存在 |
| `S11` | 设备坐标 x、y 为有限实数 | **PASS** | x=8.0, y=5.5；全部为有限实数 |
| `S12` | 补充观察：设备坐标位于边界闭区间内 | **INFO** | device=(8.0, 5.5) 位于 x∈[2.0, 12.0]、y∈[1.5, 9.5] 内 |
| `W01` | waypoints.yaml 存在、UTF-8 可读且 yaml.safe_load 成功 | **PASS** | yaml.safe_load 返回 dict |
| `W02` | waypoints 顶层为映射（mapping） | **PASS** | dict |
| `W03` | waypoints 必填顶层字段 frame、points | **PASS** | 全部存在 |
| `W04` | frame 为非空字符串且值为 'map' | **PASS** | frame='map'；期望 'map'，一致 |
| `W05` | points 为列表 | **PASS** | list，实际长度 1 |
| `W06` | points 列表仅含一个点（len == 1） | **PASS** | len(points) == 1 |
| `W07` | points[0] 为映射 | **PASS** | dict |
| `W08` | points[0] 必填字段 name、x、y、yaw | **FAIL** | 缺少必填字段: x |
| `W09` | points[0].name 非空 | **PASS** | name='inspection_point_1'，strip 后非空 |
| `W10` | points[0].x 为有限实数 | **SKIP** | points[0].x 缺失，无法检查数值 |
| `W11` | points[0].y 为有限实数 | **PASS** | y=2.5，math.isfinite=True |
| `W12` | points[0].yaw 为有限实数 | **PASS** | yaw=36.86989764584402，math.isfinite=True |
| `W13` | 停车点 (x, y) 位于 site.bounds 闭区间内 | **SKIP** | 前置坐标不可用: points[0].x |

### 3.3 B：错误副本 B：停车点 x 越界

- 实际结论：**FAIL**；单独运行退出码 `1`；符合预期：是。
- 统计：PASS 23，FAIL 1，SKIP 0，INFO 1。

**错误清单**

- `W13` **停车点 (x, y) 位于 site.bounds 闭区间内**：parking=(13.0, 2.5) 超出 x∈[2.0, 12.0]、y∈[1.5, 9.5]：x=13.0 > xmax=12.0（超出上界 1 m）

| 编号 | 检查项 | 结果 | 实际值 / 说明 |
|---|---|---|---|
| `S01` | site.yaml 存在、UTF-8 可读且 yaml.safe_load 成功 | **PASS** | yaml.safe_load 返回 dict |
| `S02` | site 顶层为映射（mapping） | **PASS** | 实际类型: dict |
| `S03` | site 必填顶层字段 map_id、bounds、device | **PASS** | 全部存在 |
| `S04` | map_id 为非空字符串并与期望场地一致 | **PASS** | map_id='map_a'；期望 'map_a'，一致 |
| `S05` | bounds 为映射 | **PASS** | dict |
| `S06` | bounds 必填字段 xmin、xmax、ymin、ymax | **PASS** | 全部存在 |
| `S07` | bounds 四个边界值为有限实数 | **PASS** | xmin=2.0, xmax=12.0, ymin=1.5, ymax=9.5；全部为有限实数 |
| `S08` | 边界顺序 xmin < xmax 且 ymin < ymax | **PASS** | xmin=2.0 < xmax=12.0；ymin=1.5 < ymax=9.5 |
| `S09` | device 为映射 | **PASS** | dict |
| `S10` | device 必填字段 x、y | **PASS** | 全部存在 |
| `S11` | 设备坐标 x、y 为有限实数 | **PASS** | x=8.0, y=5.5；全部为有限实数 |
| `S12` | 补充观察：设备坐标位于边界闭区间内 | **INFO** | device=(8.0, 5.5) 位于 x∈[2.0, 12.0]、y∈[1.5, 9.5] 内 |
| `W01` | waypoints.yaml 存在、UTF-8 可读且 yaml.safe_load 成功 | **PASS** | yaml.safe_load 返回 dict |
| `W02` | waypoints 顶层为映射（mapping） | **PASS** | dict |
| `W03` | waypoints 必填顶层字段 frame、points | **PASS** | 全部存在 |
| `W04` | frame 为非空字符串且值为 'map' | **PASS** | frame='map'；期望 'map'，一致 |
| `W05` | points 为列表 | **PASS** | list，实际长度 1 |
| `W06` | points 列表仅含一个点（len == 1） | **PASS** | len(points) == 1 |
| `W07` | points[0] 为映射 | **PASS** | dict |
| `W08` | points[0] 必填字段 name、x、y、yaw | **PASS** | 全部存在 |
| `W09` | points[0].name 非空 | **PASS** | name='inspection_point_1'，strip 后非空 |
| `W10` | points[0].x 为有限实数 | **PASS** | x=13.0，math.isfinite=True |
| `W11` | points[0].y 为有限实数 | **PASS** | y=2.5，math.isfinite=True |
| `W12` | points[0].yaw 为有限实数 | **PASS** | yaw=36.86989764584402，math.isfinite=True |
| `W13` | 停车点 (x, y) 位于 site.bounds 闭区间内 | **FAIL** | parking=(13.0, 2.5) 超出 x∈[2.0, 12.0]、y∈[1.5, 9.5]：x=13.0 > xmax=12.0（超出上界 1 m） |

## 4. 两份错误副本的差别与修正办法

- **A（缺失必填字段，格式错误）**：只在派生副本的 `waypoints.yaml` 中删除 `points[0].x`；`site.yaml` 与合法原件逐字节相同。实际仅 `W08` 失败，`W10`（x 有限）与 `W13`（位置范围）因前置缺失记 `SKIP`。修正：在副本的 `points[0]` 恢复 `x: 4.0`，即恢复 `name、x、y、yaw` 四个完整字段。
- **B（停车点越界，与场地有关的错误）**：只把派生副本的 `waypoints.yaml` 中 `points[0].x` 从 `4.0` 改为 `13.0`；`site.yaml` 与原边界不变。YAML 语法、结构、字段和有限数值检查仍通过，实际仅 `W13` 因 `13.0 > xmax=12.0` 失败。修正：在副本把 `x` 改回 `4.0`，而非放宽合法场地边界。
- 修正只针对另存的错误副本；**合法原件始终保留在 `doc/site.yaml` 与 `doc/waypoints.yaml`，未被错误副本改写。**

## 5. 文件完整性与组织核对

| 对象 | 文件标签 | 字节数 | SHA-256 |
|---|---|---:|---|
| `original` | `doc/site.yaml` | 106 | `a31f7689c8e39665f1b7ee34f6ab2868375179a7e308c7e1453e969fc47788ca` |
| `original` | `doc/waypoints.yaml` | 95 | `80411c0f525818bca3406107370a3ebbd831b75439b60068f260436bc3ddc548` |
| `A` | `运行期临时副本 A/site.yaml` | 106 | `a31f7689c8e39665f1b7ee34f6ab2868375179a7e308c7e1453e969fc47788ca` |
| `A` | `运行期临时副本 A/waypoints.yaml` | 80 | `41b6e9a79a86b4c67723fdf8a836b77744876a7a72476a2bb5bc8d255a578666` |
| `B` | `运行期临时副本 B/site.yaml` | 106 | `a31f7689c8e39665f1b7ee34f6ab2868375179a7e308c7e1453e969fc47788ca` |
| `B` | `运行期临时副本 B/waypoints.yaml` | 90 | `cd8e278b441425f717efae77666156dddfc520c85f67387f2a901afcbd731f70` |

原件与负例副本的相同/不同核对：

- `A`：`site.yaml` 与原件逐字节相同 = **是**；`waypoints.yaml` 与原件逐字节相同 = **否**（site 预期为是；waypoints 预期为否，仅含指定改动）。
- `B`：`site.yaml` 与原件逐字节相同 = **是**；`waypoints.yaml` 与原件逐字节相同 = **否**（site 预期为是；waypoints 预期为否，仅含指定改动）。

实际校验字段见上；结果图 `imgs/validation_results.png` 与记录同步生成。正文完整报告、草稿和本记录统一放在 `doc/`，程序放在 `code/`，图片放在 `imgs/`，没有实验资料子文件夹。

## 6. 配置文件实际内容

### 6.1 合法原件 `doc/site.yaml`（两份派生负例的 site 与它逐字节相同）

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

### 6.2 合法原件 `doc/waypoints.yaml`（由任务 1 生成并供任务 3 使用）

```yaml
frame: map
points:
- name: inspection_point_1
  x: 4.0
  y: 2.5
  yaw: 36.86989764584402
```

### 6.3 错误副本 A：缺少 `points[0].x` 的 `waypoints.yaml`

```yaml
frame: map
points:
- name: inspection_point_1
  y: 2.5
  yaw: 36.86989764584402
```

### 6.4 错误副本 B：`points[0].x = 13.0` 的 `waypoints.yaml`

```yaml
frame: map
points:
- name: inspection_point_1
  x: 13.0
  y: 2.5
  yaw: 36.86989764584402
```
