# OpenArm 2.0 + ORCA STS：右手集成与按键诊断

**追加复核：六个工况已重跑并逐项对照一致；当前姿态 J7 在整个 10 秒内超过官方 3 N·m 额定值。** 新的 `audit.py` 会检查额定力矩与完整接触记录，当前应失败。机械装配也未通过，见 [全项复核](../../design/orca-adapter/VERIFICATION.md)。

2026-12-13 已在 Windows / Python 3.12 / MuJoCo 4.1.0 实际运行。右臂 7 关节、ORCA 右手 17 自由度、88 个被动琴键；尚未集成左手、训练 RL 或演奏完整曲目。

社区改版完整保存于 [Jeffaaay/orca-hand-sim2real](https://github.com/Jeffaaay/orca-hand-sim2real)，源作者是 [George121380](https://github.com/George121380/orca-hand-sim2real)。集成固定使用 `b687ecac86d081108755eb187325daaffbae7bf0`，不随 fork 的后续变化漂移。

## 仿真结果与边界

以下为本机物理仿真结果，**不是实体机器人测量**。见 [TEST_REPORT.md](TEST_REPORT.md)、[完整判定](results/validation.json) 和 [失败/调参记录](results/development-attempts.json)。

- 17 个手部关节逐一收到运动指令，并在对应窗口实际运动超过 0.05 rad；手臂保持目标姿态。
- 标称工况实际触发 5 次 C4，完整释放 5 次，其他 87 键无起音事件。
- 关闭手指与键的接触、或冻结手指指令后，起音均为 0，验证音符来自接触。
- 加重 0.5 kg、指令延迟乘 1.5 的敏感性工况也各有 5 次按下和释放。
- **节奏未通过**：标称起音比计划晚约 777–778 ms；起音在返回动作期间发生，不能把计数正确说成弹奏合格。下一步应改指尖轨迹和接触姿态，再做速度及力度标定。

## 重跑

在本目录创建 Python 3.12 虚拟环境，安装 `requirements.txt`。然后：

```powershell
python fetch_sources.py
python build_scene.py
python validate.py --video
```

`fetch_sources.py` 将固定版本下载到仓库的 `work/orca-openarm/upstream/`；不下载训练数据，也不连接实物电机。`build_scene.py` 生成 `build/scene.xml`、模型参数和许可证。`validate.py` 输出 `runs/validation/` 下的六个工况、JSON、NPZ 轨迹和两段视频。

当前 `validate.py` 预期返回非零状态：计数与反证测试通过，节奏检查失败。不要修改起音阈值来让它变绿。仅重跑单键：

```powershell
python run.py --mode press --config press-config.json --video
```

随交付包附带的 `simulation/` 已包含所需网格，可直接用 `python run.py --model simulation --mode press --config press-config.json --video`。视频为无声诊断画面；JSON 中的音符事件来自键位移，不是预先播放的音乐。

## 模型契约

几何与关节来自固定版本的 ORCA v1，速度、加速度、可用角度和逐关节延迟来自社区 `hand_20261130` 参数包。原项目 CSV 的死区约 80 ms，其 PPO 代码另用了 45 ms；本测试明确采用逐关节 CSV，避免把两套数值混用。

每步先经过指令延迟、加速度/速度限制和回差，再送入关节位置执行器。它不是逐根绳索的弹性模型，也没有仿真供电压降、总线丢包和舵机发热。0.30 N·m 关节执行器限幅、8 N·m/rad 刚度属于社区未测量的标称假设；不能解释为指尖实测力或 STS 堵转扭矩。

社区只提供电机座分件 STL，没有完整装配约束。电机架以推定的 134×104.8×98.6 mm 包络和腕部颈段表示；手指、手掌使用原始网格。整手质量约 1.537 kg、转接件 0.250 kg 是仿真配置，不是称重结果。原 OpenArm 腕部/夹爪底座的惯量保留，移除夹指和相机，可能偏保守。

转接坐标为暂定刚性连接；可制造接口与外罩方案见 [设计目录](../../design/orca-adapter/README.md)。仿真中的简化转接几何没有完全重现 CAD 外罩，不能以视频判定装配和扫掠间隙。

初始化通过逆运动学放到键盘上方；开始后只写执行器命令，未直接改手指或琴键位置。未验证从收纳姿态到键盘的轨迹。手臂使用原始力矩上限与位置增益，叠加模型重力/偏置补偿。手掌目标为朝下并向键盘倾斜 30°。

琴键采用 RoboPianist 的尺寸、质量、弹簧和阻尼参数思路，由本项目生成 88 个被动转轴键。行程达到标称最大值 90% 计起音，低于 20% 计释放，监测全部 88 键。没有击弦机、触后/力度传感器、踏板或音源模型。

## 来源与许可

固定来源在 [sources.lock.json](sources.lock.json)。OpenArm MuJoCo：Apache-2.0；该版本 ORCA description：MIT；社区软件：MIT；社区硬件：CC BY-NC-SA 4.0。生成模型包附上这些上游许可证。琴键参数参考 RoboPianist，保留其 Apache-2.0 许可与来源。项目集成不代表原创这些机械结构或学习算法。
