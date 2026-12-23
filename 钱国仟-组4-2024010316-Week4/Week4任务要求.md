# Week 4

## Week4 任务书：巡检点位与导航目标预览

项目 4 · 基于小车的定点巡检与拍照

---

## 一、课程目标（Learning Objectives）

1. 自绘停车区，选择拍摄位置，按设备方向生成一个巡检点。
2. 分别识别点位文件的格式错误和与当前场地有关的越界错误。
3. 输出可读回的目标位姿，用图和角度检查车头朝向，供下周判断到达。

---

## 二、本周教学内容（Teaching Content）

1. **任务 1　地图、朝向与点位配置。** 在 map 平面中，0° 指向 +x，逆时针为正。相机朝车头安装。设备坐标减停车点坐标得到方向向量。

2. **任务 2　字段与停车边界。** YAML 用映射表示字段，用列表组织点位。停车范围由对应的地图配置给出，校验时分别检查格式和位置。

3. **任务 3　目标姿态与方向复核。** 角度转成弧度 θ，纯偏航的四元数按 (x,y,z,w) 写作 `(0,0,sin(θ/2),cos(θ/2))`。读回后可恢复车头方向。

---

## 三、本周实训任务（Practical Tasks）

### 任务 1：计算朝向并编写配置

**要求**

自己画一张带尺寸的俯视图，标明地图标识、原点、+x、+y、矩形停车区边界、一个区内停车点和一台设备，位置单位为米。选择两点时让方向分量 Δx、Δy 都非零且绝对值不相等。

用 Python 3 的 `atan2(Δy, Δx)` 求车头方向，转成度并画出箭头。写 `waypoints.yaml`。顶层 `frame` 取 `map`，`points` 为只含一个点的列表，字段为 `name,x,y,yaw`，名称自定且非空，`yaw` 以度记录。

单独写 `site.yaml`。用 `map_id` 标明场地，用 `bounds` 保存 `xmin,xmax,ymin,ymax`，用 `device` 保存设备的 `x,y`。把两个文件放在以地图标识命名的同一目录，按所选场地读取。

**提交内容**　带标注的俯视图、方向计算过程、点位和场地配置、生成代码。

### 任务 2：检查格式和停车范围

**要求**

使用 `yaml.safe_load` 读取同一场地的两份配置。检查地图标识、参考系、单点列表、必填字段、名称和有限数值。核对边界顺序及点位是否在闭区间内。范围从配置读取。

自己制作两份错误副本，分别触发必填字段缺失、坐标越界。对比原文件和副本的判断，指出具体错误及修正办法。

**提交内容**　校验程序、原配置、两份副本和逐项检查记录。保留合法原件供下一步使用。

### 任务 3：输出并反查目标位姿

**要求**

对通过校验的点输出 `goal_preview.json`，顶层为 `name,frame_id,position,orientation`。位置含 `x,y,z`，z 为 0，姿态含 `x,y,z,w`。读回位置和四元数，以 `2 × atan2(z,w)` 还原纯偏航（弧度），转为度后按整圈折算角差。

在同一张图上比较车头与设备方向。自行改出一个位置合法但朝向错误的副本，复核能否发现偏向。最终保留正确目标。

**提交内容**　导出代码、目标文件、读回图及方向对照。下周使用同一目标，上车前重新实测。

---

## 四、提交方式（Submission）

1. 独立完成，将本周输入、代码、结果和报告上传个人 GitHub 仓库的 `Week4/` 目录。
2. 报告用相对路径引用图片，写清运行方法和核对依据。草稿为 `team_姓名_week4_draft.md`，终稿为 `team_姓名_week4_final.md`。记录一处调整的理由和复测前后结果。
3. 本人将完整作业打包交组长，组长收齐后统一发到老师指定的邮箱。

---

## 五、参考资料（References）

- **任务 1**　[atan2 参数与象限](https://docs.python.org/3/library/math.html#math.atan2) · [REP 103 坐标](https://raw.githubusercontent.com/ros-infrastructure/rep/master/rep-0103.rst) · [PyYAML 映射与列表](https://pyyaml.org/wiki/PyYAMLDocumentation)
- **任务 2**　[safe_load](https://pyyaml.org/wiki/PyYAMLDocumentation) · [有限数值 isfinite](https://docs.python.org/3/library/math.html#math.isfinite)
- **任务 3**　[PoseStamped 字段](https://raw.githubusercontent.com/ros/common_msgs/noetic-devel/geometry_msgs/msg/PoseStamped.msg) · [旋转与四元数](https://nu-msr.github.io/ros_notes/ros1/lecture05_tf.html) · [JSON 写入](https://docs.python.org/3/library/json.html#json.dump)
