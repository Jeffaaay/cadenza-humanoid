# Cadenza Humanoid

基于 Enactic OpenArm 的机器人钢琴演奏项目：OpenArm 双臂与固定上半身、自研灵巧手、原创外壳，以及可复现的仿真训练和实机评价。

**方向更新：2026-12-12，用户已确认。** 以《Call of Silence》为首个完整曲目，最终覆盖《进击的巨人》的目标全曲库。项目新名称待定，现阶段沿用 Cadenza Humanoid 与当前仓库地址。钢琴和自研手已升为主目标；旧故障注入研究保留为后续可选课题，抓放与叠衣不再是弹琴研究的前置里程碑。

## 当前进度与下一步

[两次试按校准](experiments/two-probe-calibration/README.md)采用社区 STS 版仿真。换按法通过 156/160 组，重复同一个按法通过 135/160 组。琴键回弹变化后，旧标定表会失效。查看[失败记录](experiments/two-probe-calibration/LESSONS.md)及[硬件核对](BUILD.md#sts-parts)。

**2026-12-16 · 先让同一段琴弹得准、松得开，再决定换什么。** 下一轮暂用 OpenArm 2.0 原臂、ORCA v2 和 B 壳的质量模型。目标是双手按谱演奏《Call of Silence》。先在固定手位解决重复音与三音，再把换位接回双臂。

| 顺序 | 做什么 | 根据什么决定下一步 |
|---|---|---|
| 现在并行 | 跑 Shadow 的 [6,000 步训练流程检查](experiments/robopianist/README.md)，同时[测一根手指和琴键](BUILD.md#finger-test) | 前者确认学习、评估和保存可用，后者约束手指速度、回差与触键时间。无需等外壳定型 |
| 第一轮 ORCA | 同一响应模型、同一乐谱，比较重新调过的常规控制和只学小幅修正的 RL | 看新节奏、长重复音和未调过的片段是否更准。[实验与升级条件](BASELINES.md#piano-next) |
| 扩展到双手 | 一组音内稳住手腕，跨键时才移动手臂。先复测 34 音，再接首曲选段 | 记录错音、起音、松键、同步、力度与关节余量。按实际失效位置决定改手还是改臂 |

**为什么先保留原臂？** 同一条双手指令在快速响应假设下弹中 34/34，恢复较慢的手部模型后只中 21/34，单独加大肘部限扭仍是 21/34。这里没有为慢响应重新编动作，不能据此判定手的能力上限。[对照数据、外壳和手位图](design/arm-load/fairing/README.md)

- 已有：OpenArm CAD/材料评估、部件机械筛查、SmolVLA/ACT 离线推理记录。
- 早期试验保留了[ORCA STS + OpenArm 右手集成](experiments/orca-openarm/README.md)，已跑 6 个 MuJoCo 工况；C4 计数 5/5，起音时序失败。另有 [转接件概念 CAD](design/orca-adapter/README.md)；[追加复核](design/orca-adapter/VERIFICATION.md)发现原夹爪干涉和腕部额定力矩超限，当前不能用于制造。
- 基准入口：[RoboPianist 基准入口](experiments/robopianist/README.md)，含固定上游版本、机器可读配置、默认预览的启动器、运行记录与 checkpoint 保存、主机层行为测试。
- [双臂负载、改造方案与踩坑记录](design/arm-load/README.md)覆盖 ORCA v2、OpenArm 2.0 和整套 Shadow 接臂试验。用快速手部响应假设和逐曲动作，双手《小星星》34/34。原手部响应沿用这套动作会漏音。
- 已做 [Shadow 双中指短任务 RL](BASELINES.md#piano-next)。原版整曲训练、ORCA 联合策略、实物验收和首曲整曲演奏仍待完成。
- 下一首曲目：《Call of Silence》的具体钢琴改编版本、MIDI、段落、速度、指法与踏板信息尚未冻结。未提供曲谱不能记成已训练。

## 平台与学习路线

OpenArm 提供机械臂与上半身基础，自研灵巧手承担按键，原创外壳形成完整外观。先固定琴前平台；下半身、行走和移动底盘仍为后续方向。手的自由度、驱动、传感器和腕部接口需要按键宽、跨度、重复击键及重量约束设计，尚未选定制造方案。

采用 RoboPianist 的 MuJoCo 琴键/手部环境、乐谱前瞻、指法引导、奖励设计、DroQ/SAC 专用策略训练和音符评价作为起点。原版 Shadow Hand 基准与自研手/OpenArm 适配分别记录。当前锁定的公开代码与 2023 论文有差异，见[配置与复现边界](experiments/robopianist/README.md)。

先完成每曲专用策略和可核对的曲库覆盖，再研究多曲统一策略或 Behavioral Cloning 蒸馏。LLM 规划、选段、纠错与练习安排保留为候选对照；低层控制仍需独立验证，不预设哪种方法胜出。

## 演奏里程碑

| 阶段 | 交付与验收 | 当前状态 |
|---|---|---|
| P0 原版基准 | 固定版本与配置，验证训练流程，保留示例训练、权重、视频与逐次评价 | 官方示例动作已回放，入口 8 项主机测试通过，真实训练流程待跑 |
| P1 首曲仿真 | 冻结《Call of Silence》钢琴版本、MIDI/指法/速度；先片段后整曲，记录错音、漏音、时序 | 曲谱与实验未准备完成 |
| P2 自研手 | 定义可制造/可控制的手模型与腕部接口；音阶、和弦、重复击键与首曲片段 | STS 候选已建模，腕部 CAD 为概念；制造未验证 |
| P3 OpenArm 联合仿真 | 手臂与手联合模型、琴台布局、质量、限位和碰撞，双手跨键与完整首曲 | 已分别仿真 STS 双手和弦校准与 ORCA v2 双手《小星星》，完整首曲待验证 |
| P4 真实演奏 | 从单键到片段、整曲；同步记录命令、关节反馈、实际 MIDI/音符与视频 | 平台未验收，未执行 |
| P5 曲库与外观 | 安装原创外壳后复测，逐曲登记完整演奏结果，再评估统一模型 | A/B/C 壳体概念已做惯量和抽样干涉检查，未制造 |

“全曲库”需明确 OST、OP/ED 范围及钢琴编曲版本；按曲目与版本统计，不把同曲片段、不同降速版或人工接管完成混算。阈值在首次诊断后、正式评估前冻结，当前不编造成功率或完成日期。

## 项目入口

- [搭建与钢琴硬件接口](BUILD.md)
- [演奏基准、评价与后续研究](BASELINES.md)
- [可复用 RoboPianist 运行入口](experiments/robopianist/README.md)
- [RoboPianist 论文方法与失败经验](https://github.com/Jeffaaay/robotics-research-notes/tree/main/robopianist)
- [已有材料与 CAD 证据](design/material-review/README.md)
- [已有离线模型实验](experiments/offline-inference/README.md)
- [上游版本与来源](upstreams.lock.json)

## 既有成果与保留边界

原 CAD、标准接口与材料/结构结果保留。原 J4/J6 同外形换 PLA 未通过既定筛查；外壳设计不改变这个结果，刚体弹琴仿真也不能证明结构刚度或制造可行性。制造方案仍依据实际接口和验证决定。

原 Fault Injection 问题仍可在稳定的弹琴平台上研究：动作扰动是否预测真实延迟、力矩限制等条件下的演奏失败。它不再是当前主线的必经阶段；旧研究协议保留在 BASELINES，其他历史技术记录保留在版本历史，尚无该研究的实机结果。论文贡献须由具体对照实验支撑，不能把集成、换壳或引用开源项目直接算作新方法。

OpenArm 机构来自 Enactic；RoboPianist 环境和训练方法来自原作者。自研手、外壳、适配代码与实验结果分别注明来源和完成状态。引用、许可证与原作者署名保留。
