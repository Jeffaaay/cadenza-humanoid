# 全项复核：当前组合未通过装配与持续工作验收

复核日期：2026-12-13。基线是 PR #1 的 `8a93ad61440ec8df3042ddf83a7f15b020161380`。保留原 CAD、模型和失败结果；本次复核不把已知问题改写为成功，也不代表实物已安装。

## 核对结论

| 项目 | 结论 | 证据与含义 |
|---|---|---|
| 中国 STS 版来源 | 已确认 | 完整 fork，固定 `b687ecac86d081108755eb187325daaffbae7bf0`；17 个 STS3215，16 个手指自由度加手腕，腱绳驱动。 |
| OpenArm 候选孔阵列 | 已确认几何与原用途 | 完整 2.0 STEP 中，`end-efector_base_4310` 为 7 mm 厚；六个 Ø3.4 孔在 PCD 50 上。原装已有六颗 `CBE3-8` 螺钉，把底座固定在夹爪电机上。这不是闲置的专用工具法兰。 |
| 臂侧螺钉深度 | CAD 数据已确认，实物未验 | 电机模型对应孔为 Ø2.5、5 mm 深的名义底孔。不能把通孔直径当螺纹，也不能随意加长螺钉；还要考虑实际螺纹有效长度和孔底余量。 |
| 转接件与原夹爪 | **未通过** | 将转接件 XY 与上述底座对齐、底面放在底座 Z=7 mm，保留原齿轮/轴/外罩时发生实体干涉。转接底座与偏置齿轮约 1,160 mm³、与轴 B 约 229 mm³、与原外罩约 3,047 mm³ 重叠。 |
| 转接件自身四零件 | 几何检查通过 | 原来的零件有效性、水密性和自身不重叠检查仍成立；该检查未包含手和原夹爪，不能升级为整机装配通过。 |
| STS 电机仓尺寸 | 分件几何已确认 | 单件 STL 包络约 134×52.4×98.6 mm；已剖切两端并提取圆孔。一个端面有拟合 Ø4.20 孔，另一端有 Ø3.99 和约 Ø1.85 孔。孔的存在不证明它就是用于机械臂安装。 |
| STS 两半仓、塔尖与手掌配合 | 证据不足 | 社区仓库没有整手装配 STEP 或装配约束。另行读取官方 v1 完整 STEP，确认它是原 Dynamixel 机构；社区塔尖和舵机仓已改形，不能直接继承原装配变换或 Franka 接口。 |
| 社区电机仓 STL 完整性 | **网格检查未通过** | 当前文件有 18 条边界边和 12 条非流形边；在不改变模型尺度的去重/合并检查后仍非水密。不能直接用其体积作为可信质量，也需要切片前网格检查；不据此声称实物必然损坏。 |
| 手侧安装、定位与防转 | 尚未设计完成 | 上一版托板长孔是设计提案，未匹配真实电机仓安装点；缺少手侧固定块和明确定位面。 |
| 工具空间与拆装 | 未验证 | 先装臂侧座再装托板的顺序明确，但装好电机仓后能否拧到托板四颗螺钉、抽出工具、拆下外罩尚无完整装配模型证明。不能说已方便拆装。 |
| 仿真音符与接触 | 回放通过 | 六个工况已全部重跑，结果摘要与原记录完全相同；标称 10 秒逐事件复现，五次 C4 起音和释放；回放只检测到食指末节与 C4 接触，最大穿入约 0.318 mm。此结论仅限该刚体模型和姿态。 |
| 起音时机 | **未通过** | 开始接触在约 2.222 s；首个按下命令区间只达到约 83.6% 键行程，未到 90% 起音阈值；约 2.778 s 回程时才起音。不是把 STS 死区时间测成了 0.78 s。 |
| 手臂峰值力矩 | 当前姿态低于模型峰值 | 保留原模型 40/40/27/27/7/7/7 N·m 限幅；此结果不能替代额定力矩和热检查。 |
| 腕部持续负载 | **未通过额定力矩筛查** | J7 静止保持约 3.508 N·m，峰值 3.554 N·m；整个 10 秒均超过官方 3 N·m 额定值。7 N·m 是峰值。加重工况原记录达 4.44 N·m。 |
| 质量与重心 | 仅模型值 | 手与转接件约 1.787 kg，仍另外保留原末端底座 0.528 kg 惯量。仅手与转接件在该姿态对 J7 产生约 3.22 N·m 重力矩；没有实物称重或重心测试。 |
| 电源与通信 | 接口类别已确认，整机选型未完成 | 社区手使用 12 V、1 Mbps 半双工 TTL；OpenArm 使用 24 V 电机及 CAN。供电和信号不能直接接在同一接口上。必须区分 STS3215 具体子型号。 |
| 供电容量、接头、线束、散热 | 未验证 | 社区 5 A 电源是其搭建记录，不是本任务多指持续工作能力证明。完整型号、连接器外形、走线弯曲半径及热负载未确定；20×12 mm 走线口仍是占位尺寸。 |
| 连接刚度、疲劳和制造公差 | 未验证 | 刚体仿真不覆盖螺钉预紧、层间强度、绳索弹性、热变形、实际公差或长期重复击键。既有 J4/J6 PLA 刚度失败记录不变。 |
| 双手、全工作空间、完整歌曲 | 未执行 | 本次只有右臂/右手与基本动作。无双手避碰、从收纳姿态到琴台的轨迹或完整曲目证明。 |

## 这次改变的工程判断

当前版本不能用于直接加工或宣称已完成适配。上一版不应只把“手侧孔位待测”作为主要缺口：完整夹爪的干涉和腕部持续负载也是必须处理的问题。

优先评估拆除原夹爪机构、从腕部承力接口重新做短转接，让电机仓重心靠近腕轴。仅加高垫片避开齿轮会继续增大力臂。侧向锁紧托板可作为解决工具遮挡的候选，但尚未实现或验证。先确定承力路径、装配变换和拆装空间，再确定外罩外形。

以上是下一版需要解决的设计输入，不是声称已修好的结构。必须补全 STS 两半仓与塔尖的装配关系；若公开资料没有该信息，需获得作者装配文件或对实体测量。现有型号标签、称重、热测试及实际装配结果无法由网络资料代替。

## 可复跑的检查

机械检查（与生成 CAD 使用相同的 Python 环境）：

```powershell
python make_adapter.py --out exports
python audit_interfaces.py --arm-step PATH_TO_OpenArm_2.0.STEP --cage-stl PATH_TO_servo_housing_x2.stl --adapter exports --out interface-audit.json
```

仿真复核，在 `experiments/orca-openarm`：

```powershell
python audit.py --model build --baseline results/nominal.json --out runs/audit.json
```

当前两个入口都应返回非零状态。机械输出见 [verification-results.json](https://github.com/Jeffaaay/cadenza-humanoid/blob/orca-sts-openarm/design/orca-adapter/verification-results.json)，仿真复核见 [verification-simulation.json](../../experiments/orca-openarm/results/verification-simulation.json)。它们是失败诊断，不能靠降低标准使其通过。新增加的额定力矩筛查独立记录，不修改最初六工况的既定判定。

## 来源

- [社区硬件说明与 BOM](https://github.com/George121380/orca-hand-sim2real/tree/b687ecac86d081108755eb187325daaffbae7bf0/hardware)：17 个舵机、腱绳、装配范围与作者实际遇到的问题。
- [OpenArm 2.0 公开 CAD 来源](https://github.com/enactic/openarm_hardware/releases)：复核文件的 SHA256 为 `0f97a5fb308d5b09353aa67bbd32d7c08e55dc5629bcbe20c12f71c82ef13c94`。交付实物的修订尚未确定。
- [OpenArm 2.0 电机表](https://docs.openarm.dev/hardware/openarm-2.0/motor/)：DM4310 额定 3 N·m、峰值 7 N·m；各关节型号映射来自锁定的 MuJoCo XML。
- [OpenArm 2.0 载荷定义](https://docs.openarm.dev/hardware/openarm-2.0/general/)：标称负载是特定姿态保持一分钟的定义，且包含末端执行器，不能解释为任意重心下无限时工作。
- [官方 ORCA v1 装配 STEP](https://github.com/orcahand/orcahand_hardware/blob/0ce26465a4f67c8ab3391cf157853ac24b1fb9c1/orca_v1/ORCA_Assembly/ORCA_v1.step)：作为原版对照，不能证明 STS 改版组装位置相同。
- [飞特 ST-3215-C018 官方型号页](https://ftservo.github.io/ftservo-wiki/en/products/models/st-3215-c018/main/)：该子型号重量标称 55±1 g；不能据此确认用户已有舵机就是 C018，也不能把堵转力矩当连续工作力矩。

来源版本和文件哈希另见 [verification-sources.json](https://github.com/Jeffaaay/cadenza-humanoid/blob/orca-sts-openarm/design/orca-adapter/verification-sources.json)。公开上游几何和机构仍属于原作者；本次是集成核对与失败诊断。
