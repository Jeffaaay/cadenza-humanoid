# Cadenza Humanoid

基于 Enactic OpenArm 的机器人钢琴演奏项目：OpenArm 双臂与固定上半身、自研灵巧手、原创外壳，以及可复现的仿真训练和实机评价。

**方向更新：2026-12-12，用户已确认。** 以《Call of Silence》为首个完整曲目，最终覆盖《进击的巨人》的目标全曲库。项目新名称待定，现阶段沿用 Cadenza Humanoid 与当前仓库地址。钢琴和自研手已升为主目标；旧故障注入研究保留为后续可选课题，抓放与叠衣不再是弹琴研究的前置里程碑。

## 当前进度与下一步

**2026-12-15 论文选题已确定**　[机器人弹晚了，该提前发令、挪手，还是重新标定？](experiments/two-probe-calibration/README.md) 先用两次中指试按，检验能否恢复双手三拍和弦。相同的 160 组仿真中，换按法通过 156 组，重复同一种按法通过 135 组。换了琴键回弹，旧表可能失效。下一轮重点查何时应重标，以及同等总耗时下能否保留收益。

[实验反例和失败记录](experiments/two-probe-calibration/LESSONS.md) · [采购与装配核对](BUILD.md#sts-parts) · [逐组评分](experiments/two-probe-calibration/scores.csv)

- 已有：OpenArm CAD/材料评估、部件机械筛查、SmolVLA/ACT 离线推理记录。
- 本次新增：[ORCA STS + OpenArm 右手集成](experiments/orca-openarm/README.md)，已跑 6 个 MuJoCo 工况；C4 计数 5/5，起音时序失败。另有 [转接件概念 CAD](design/orca-adapter/README.md)；[追加复核](design/orca-adapter/VERIFICATION.md)发现原夹爪干涉和腕部额定力矩超限，当前不能用于制造。
- 基准入口：[RoboPianist 基准入口](experiments/robopianist/README.md)，含固定上游版本、机器可读配置、默认预览的启动器、运行记录与 checkpoint 保存、主机层行为测试。
- 待完成的工作包括 RoboPianist 环境安装与 RL 训练、自己的 MIDI/指法准备、自研手定型、双手完整首曲、实体装配验收与真实钢琴演奏。
- 下一步软件实验：按基准入口准备独立 Linux/WSL2 或 macOS 环境，验证依赖，跑短程 smoke，再完成原版 Twinkle Twinkle 基准。短程 smoke 只检验流程，不代表学会弹琴。
- 下一首曲目：《Call of Silence》的具体钢琴改编版本、MIDI、段落、速度、指法与踏板信息尚未冻结。未提供曲谱不能记成已训练。

## 平台与学习路线

OpenArm 提供机械臂与上半身基础，自研灵巧手承担按键，原创外壳形成完整外观。先固定琴前平台；下半身、行走和移动底盘仍为后续方向。手的自由度、驱动、传感器和腕部接口需要按键宽、跨度、重复击键及重量约束设计，尚未选定制造方案。

采用 RoboPianist 的 MuJoCo 琴键/手部环境、乐谱前瞻、指法引导、奖励设计、DroQ/SAC 专用策略训练和音符评价作为起点。原版 Shadow Hand 基准与自研手/OpenArm 适配分别记录。当前锁定的公开代码与 2023 论文有差异，见[配置与复现边界](experiments/robopianist/README.md)。

先完成每曲专用策略和可核对的曲库覆盖，再研究多曲统一策略或 Behavioral Cloning 蒸馏。LLM 规划、选段、纠错与练习安排保留为候选对照；低层控制仍需独立验证，不预设哪种方法胜出。

## 演奏里程碑

| 阶段 | 交付与验收 | 当前状态 |
|---|---|---|
| P0 原版基准 | 固定版本与配置；短程流程验证；完整示例训练、checkpoint、视频与逐次评价 | 入口已保存，实际仿真与训练未执行 |
| P1 首曲仿真 | 冻结《Call of Silence》钢琴版本、MIDI/指法/速度；先片段后整曲，记录错音、漏音、时序 | 曲谱与实验未准备完成 |
| P2 自研手 | 定义可制造/可控制的手模型与腕部接口；音阶、和弦、重复击键与首曲片段 | STS 候选已建模，腕部 CAD 为概念；制造未验证 |
| P3 OpenArm 联合仿真 | 手臂与手联合模型、琴台布局、质量/惯量/限位/碰撞；双手跨键与完整首曲 | 已跑右手诊断、双手固定和弦校准与短任务，完整首曲尚未验证 |
| P4 真实演奏 | 从单键到片段、整曲；同步记录命令、关节反馈、实际 MIDI/音符与视频 | 平台未验收，未执行 |
| P5 曲库与外观 | 安装原创外壳后复测；逐曲登记完整演奏结果，再评估统一模型 | 长期目标 |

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

