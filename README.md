# Cadenza Humanoid

A personal humanoid robotics project exploring bimanual manipulation,
imitation learning and fault-aware control, built on Enactic's OpenArm.

## Paper-oriented research

Cadenza Humanoid and [AMR Agentic Lab](https://github.com/Jeffaaay/amr-agentic-lab)
are the owner's two main research tracks for future papers, confirmed on
2026-12-08. This repository is the home for the humanoid track's research
questions, implementations, experiment protocols, results and eventual manuscripts.

The current question is whether abstract action perturbations predict
imitation-policy performance and failure modes under physically grounded hardware
faults. The [evaluation plan](BASELINES.md) and [milestones](#research-milestones)
track the evidence needed before making paper claims. This direction update does
not add experimental results or select a venue or submission date.

## Direction

The long-term direction is a humanoid platform. Current work starts with a
bench-mounted arm and a fixed bimanual upper body; lower-body work comes later.
The platform has not yet completed physical assembly or closed-loop task validation.

The current engineering question is material substitution with the original CAD
geometry, thickness and holes held fixed. Printed structural redesign remains a
follow-up option. Existing motors and standard hardware are retained.

## Explore the project

- [Hardware and assembly](BUILD.md)
- [Material assessment and CAD](design/material-review/README.md)
- [Same-geometry material study](design/material-review/structural-screen/same-cad-materials.md)
- [SmolVLA / ACT offline inference](experiments/offline-inference/README.md)
- [Evaluation methods and fault-injection research](BASELINES.md)
- [Research milestones](#research-milestones)

Completed work includes CAD/material reviews, component-level mechanical
screening and offline model inference. The research asks whether abstract action
noise predicts policy failures under physically grounded hardware faults.
Real-robot policy evaluation remains a later milestone.

OpenArm attribution and component licenses remain with their original sources.
Cadenza names this integration and research project.

<details>
<summary>Detailed engineering notes, milestones and project history</summary>

当前验证问题（2026-11-20 最新澄清）：**先保持原 CAD 的形状、厚度、孔位不变，比较换打印材料的可行性。** 不把改厚/加筋/箱梁当作这道问题的答案。已补 [同 CAD 材料参数筛查与变形图](design/material-review/structural-screen/same-cad-materials.md)，以及 [CAD 文件清单、逐件预览与 Fusion 兼容性](design/material-review/cad/README.md)。下方打印重设计仍是备选制作计划，先不实施；它不是本次同形替材的验证结果。

仓库现有内容：`design/material-review/` 是 34 功能组材料评估、73 个选中 CAD 实例预览和载荷数据；其中 `structural-screen/` 有 5 个抽取 STEP、部件有限元代码/结果及材料参数比较。`experiments/offline-inference/` 是 SmolVLA/ACT 离线推理程序与记录。`BUILD.md` 记搭建/采购，`BASELINES.md` 记评估和研究协议。完整官方 CAD 发布包保留上游链接与本机副本，不重复上传；仓库不是完整的已验证打印生产包。

基于 OpenArm 的双臂家用机器人与操作学习研究项目。当前先沿用已购电机，以**尽量避免定制金属、优先打印重设计**的方式探索固定上半身；第一轮只做一条桌面执行臂的轻物抓放模型演示，再扩展双臂，下半身暂缓。

制造决策更新（2026-11-20 后续澄清）：取代同日“首版大批保留金属”的采购建议。现有 PLA 做配合/附件，J4/J6 重画闭合梁，肩根/电机座也纳入打印重设计，比较 PLA、PET-CF、PAHT-CF；现成轴承、紧固件和必要轴/套筒保留。**这不是已验证的全塑料制造方案**，原 J4/J6 同外形 PLA 已未过筛查，特殊轴仍可能需要少量定制例外。见 [图解与逐件材料安排](design/material-review/README.md)。

既有个人研究主线 **Fault Injection：抽象动作噪声能否预测模仿学习策略在真实硬件故障下的表现与失败模式？** 保留。VLA 与用户所称“NCT”是应用方向；NCT 含义未确认，不替换成 ACT。硬件双臂目标与首轮研究可选单臂任务分开管理，具体任务、策略、首故障及投稿目标尚未冻结。

状态更新（2026-11-19）：用户确认主臂电机已购、没有随箱线材；具体型号、数量、修订仍需实物盘点。P1S 已收到，无 AMS。Mini 文件准备和本次 CAD/静态计算均不是已打印、已装配或实机验收。已实际运行 [PLA 机械仿真筛查](design/material-review/structural-screen/README.md)：原 J4/J6 薄板外形直接换 PLA 未通过两向载荷包络的刚度筛查；理想闭合截面对照仅支持继续重设计。新 PLA 承力件仍无经过验证的制造 CAD 和实测性能。

## 已确定的范围

采购更新（2026-11-20 后续澄清）：[当前采购安排](BUILD.md#procurement-budget)转为打印试件、标准件与电气缺项。旧 $1,500 混合方案目标、60 件金属询价和 $4,000–$10,000 美国加工假设均不是当前预算；工程料、打印升级/干燥、重打印和电气费用待核。没有正式报价、供应商联系或订单。

- 双臂 OpenArm＋两只夹爪，参考共 14 个臂关节＋2 个夹爪驱动；逐侧装配/联调，最终验证双臂公共工作区。参考 BOM 不替代实际收货记录，不据它更换已购电机。
- 第一阶段为固定上半身：双臂、肩部支承、必要的短躯干和相机，可靠连接到工作台/固定支架；优先跑通 VLA 与其他学习模型的实验。轮架、轮组、移动电池和下半身移到后续，不作为本阶段前置条件；双臂目标保持。
- 自行装配，先做被动配合和带真实接口的打印承力台架；标准件与电气核缺后补。失败位置才比较局部加强或金属备选，不先询整套定制金属。
- 允许重新设计主承力件并调整截面、连接和分件；保留原版几何/惯量作对照，记录轴线、质量、限位和控制参数变化。原结构不等比例缩小，不沿用旧概念额外外移 85 mm/侧的肩位。
- 先核实际接口、电气与固定支承；优先带打印端部和标准紧固/套筒的 J6 闭合梁，之后 J4/肩根。新结构通过对应工况验证后才逐侧装配；没有生产 CAD 或装机许可。
- 复用现有电脑、Jetson、P1S、D405 和通信设备。Mini 仍是示教输入候选；两条参考 Mini 共需 16 个小舵机，已记录的 12 个 SER0069 数量不足完整双套，减速比和回驱兼容性也未验证。
- 五指手、钢琴和腿暂缓；参考上臂 +5 cm、三视角和公开 folding_final 不是当前打印结构的直接制造指令。是否采用取决于任务、兼容性和验证。
- 研究先比较同一策略的抽象噪声与有依据故障；平台复刻、换壳及结构打印是工程成果，本身不代表已形成论文贡献。

## 第一阶段：固定上半身与模型实验

当前可行性判断：[PLA 机械仿真筛查](design/material-review/structural-screen/README.md) 已实际计算肩根、肘部和前臂的指定包络工况。原 J4/J6 薄板几何直接换成同尺寸 PLA 未通过刚度筛查；J1 孔边应力/连接仍待核。J6 尺度的理想闭合箱形截面显示改善空间，但未含真实安装接口或完成装配验证，不能当成制造方案。全部定制承力件是否能满足要求尚未证实。肩根、轴承座、夹爪轴/轮毂及电机附近的热态连接是优先验证点；可能需要较大的截面或局部标准件加强。

1. **模型离线跑通（已完成首轮）**：2026-11-19 在当前 RTX 5060 Laptop 8 GB 主机上，以公开记录分别运行 OpenArm SmolVLA 单臂策略和 ACT 双臂策略，检查完整动作块、显存与推理时间。代码、固定版本、全部尝试及复现命令见 [离线实验](experiments/offline-inference/README.md)。未连接电机，未测任务成功率；本轮 ACT 不代表已确认“NCT”含义。
2. **固定上半身可重复执行**：选定打印结构的接口、固定、电气与部件检查通过后逐侧联调，再验双臂；先确认遥操作、回到相同位置、热态漂移、停止行为与采集时间线。
3. **简单任务闭环**：从已称重的轻物抓放、分类、布角移动开始，以实测结果确定负载和动作范围；采集本机示范，核对预训练模型适配或训练/微调条件，记录成功率、时间、干预和失败。
4. **扩展能力**：基础任务稳定后再测双臂协作和简单折叠；移动底盘、长时间连续家务及原版负载指标留待后续验证。

加载权重、输出动作、实机完成任务分别验收。保持电机与轴线有助于接口复用，但打印件的柔性、相机布置和关节标定改变仍可能需要重新标定与本机数据适配。结构状态稳定后再进入既有正式研究协议。

## 研究问题与边界

同一任务、策略和平台下，比较抽象动作噪声与有物理/时序依据的真机故障干预。候选故障是 CAN 丢帧、指令延迟/抖动、力矩受限、摩擦增大；首轮只选一种。具体干预位置、可实现性和实际影响需要验证，不把所有候选变成已承诺实验。

原 [AMR F01](https://github.com/Jeffaaay/amr-faultbench) 不再是个人研究主线；保留故障目录、冻结评估器、隐藏测试及实验前写预测等方法。它的 MCU 恢复代码不能直接视为 OpenArm 策略评估代码，是否收尾为技术报告待定。公司 AMR 工程与原 P2/P3 的安排不因本次研究更新自动取消。

默认建议先用简单抓放，布角操作作为候选扩展；任务与 ACT / Diffusion Policy / VLA 在 M0/M2 结合可运行性确定，不承诺现有 GPU 可完成任意模型训练。首轮固定一个策略可检验预测问题；只有增加足够策略后才能讨论策略排名的普遍性。

重新考虑方向的依据仍是：完整文献检索发现具体问题已被回答，或单臂基准的真实失败证据指向其他问题。文献线索和另一位 AI 的检索摘要不等于新颖性已证实。实验定义见 [BASELINES.md](BASELINES.md#fault-injection-protocol)。

<a id="research-milestones"></a>

## 研究 milestones

状态截至 2026-11-19。“文档已写”不等于实验门槛已通过。M0–M5 是研究阶段；BASELINES 中 B0–B5 是平台/任务基准，两套编号用途不同。

| 阶段 | 工作与交付物 | 验收条件 | 依赖与分工 | 当前状态 |
|---|---|---|---|---|
| M0 问题与协议 | 核查最近工作；一页假设与反例；任务/首故障候选；主指标、比较组、数据划分和实验版本 | 明确预测对象、对照、可反驳结果和后续冻结点；文献有原文位置和覆盖范围，不只列题名 | 可与 M1 并行；AI 整理原文证据/协议，用户评审问题与资源范围 | 方向已确认；协议草案在 BASELINES，完整检索与实验冻结未完成 |
| M1 平台可运行 | 缺件/修订表、Mini 试配、打印结构部件验证、逐侧装配与标定、双臂遥操作接口、相机/命令/反馈日志 | B0–B2 的接口与动作检查通过；方向/单位/限位/停止行为有实测记录；一次完整示范能对应图像和动作时间线 | 用户负责实物盘点、组装与现场试验；AI 支持接口核查、软件、记录和分析 | 主臂电机已购、P1S 已收到；线束缺；材料评估和首轮机械 FEA 已发布；原 J4/J6 直接换材筛查失败，已改为打印结构优先候选，替代件未定稿/未实测，整臂未验收 |
| M2 无故障学习基准 | 一个任务、一种策略；训练/调参/评估分组；冻结 checkpoint、配置与基线报告 | 首轮 B3 诊断完成；跨会话的成功率、分母、失败类型和波动可追溯；在看正式故障结果前冻结基线进入标准 | M1，及 M0 的任务/指标；用户采集/实测，AI 支持训练、数据质量与分析 | 未执行 |
| M3 一个可验证的故障 | 注入位置说明、计划/实际事件记录、无故障与零强度对照、重复执行记录 | 故障实际生效，幅度/时间可测且不超出声明条件；可区分注入器、控制器反应和策略失败；无注入的工具开销已量化 | 实机验收需 M1；正式比较需 M2；AI 准备注入/日志工具，用户现场验证 | 未实现；首故障未冻结 |
| M4 预测能力比较 | 抽象噪声与时序相关对照；必要时加入真实日志校准模型；冻结后留出评估、误差图表和消融 | 校准与留出数据分离；独立评估器；对齐故障暴露与预算；报告不确定性、失败/中止及预测改进或无改进 | M0–M3；AI 支持协议检查和分析，用户核对实机失败与录像 | 未执行 |
| M5 论文与复现包 | 主张—证据表、复现说明、论文草稿；按结论需要扩展任务/策略或保留窄范围结论 | 每项主张有实验支持；负面结果和局限保留；他人能按版本/配置重跑可公开部分；会议与时间按证据再选 | M4；用户判断科学结论，AI 协助分析/写作/材料整理 | 未开始；无投稿日期承诺 |

### 最近一周的执行队列

- **AI／M0**：核对最接近原文，整理“注入位置—机制—平台—指标—未覆盖范围”；补齐预测定义、对照和数据划分草案。预留 2–3 个投入工作日作首轮核查，不等于承诺完成穷尽检索。
- **用户／M1**：盘点实际主臂电机及修订、接头/针脚、结构件、线束/配电缺项；核对 Mini 首件及主臂接口试片；按材料评估先做 PLA 配合/附件及 J6 真实接口承力台架，比较必要工程料。
- **AI＋用户／M1 采购**：按 [当前采购安排](BUILD.md#procurement-budget)先核标准件、线束/配电和打印条件缺口；结构不先采购整套金属。现有相机须与所选模型输入匹配。报价、下单和到货均未发生。
- **AI＋用户／M1**：根据实际驱动确定日志字段、时钟与采集接口，先离线审查一段示例数据；未接硬件时不记成遥操作通过。
- **共同检查**：用实物盘点与首轮联调结果更新 M1 预计完成时间。M2 之后的周计划按实际训练、复位和单次试验耗时估算，不沿用旧 AMR 的十月日程。
- **暂不开展**：为凑结果扩大故障种类、混入恢复算法改动、未经结构/接口验证部署 folding_final；把材料筛查或外观预览写成已完成实机实验。

M0 和 M1 可并行；M3 的离线设计也可提前，但正式实机故障比较须在可运行平台和冻结无故障基准之后。每次里程碑推进在此表填写证据链接、日期和版本；未通过项仍标未完成。

## 从哪里开始

- [搭建与结构范围](BUILD.md)：固定双臂上半身方案、已有设备、PLA 打样次序与装配缺项。
- [轻载材料评估与 PLA 路线](design/material-review/README.md)：原版 CAD 视图、34 组逐件分析、载荷计算及复算入口。
- [PLA 机械仿真筛查](design/material-review/structural-screen/README.md)：已运行的有限元结果、边界条件、网格敏感性与未通过项；没有整机 PLA 验证结论。
- [基准与研究方法](BASELINES.md)：结构进入条件、逐侧/双臂基准、Fault Injection 协议与叠衣参考。
- [研究 milestones](#research-milestones)：分工、依赖、验收与当前状态；更新进度时维护本表。
- [上游版本记录](upstreams.lock.json)：已检查的源码提交、发布包与本地文件哈希。记录来源不等于这些版本已完成联合兼容测试。

下一项具体工作是盘点实际电机/线束/标准件，测量关键安装接口，设计并验证第一组含真实安装接口的 J6_A/B/C 打印闭合梁；台架结果通过前，不把后续整机模型当作可制造定稿。Mini 首件属于独立示教器路线，不能当作主臂结构包。

2026-10-22 的单臂询价与设备记录保留为历史依据，不据旧预算重复购买电机，也不把旧价当成当前双臂成本或美国库存。实际新增件按库存、PLA 设计、标准件接口与电气缺项重新形成清单，见 [BUILD.md](BUILD.md)。

公开 folding_final 是双臂 16 维动作、三视角策略；即使维度与双臂平台一致，臂长、单位、零点、相机和处理器仍须验证，不能因结构能动就直接部署。首轮学习研究可以先选单臂任务，但双臂硬件目标保持。

直接参考的技术报告、图片和视频集中在[Unfolding Robotics 阅读笔记](https://github.com/Jeffaaay/robotics-research-notes/tree/main/unfolding-robotics)。该报告是作者公开的工程实验，不标成已确认同行评审论文。Sunday Memo 作为完整家用系统的对照，不作为 OpenArm 的同款硬件或可直接部署的软件。

## 已有资料的状态

| 资产 | 已有内容 | 当前边界 |
|---|---|---|
| OpenArm 硬件 | 本机已有 2.0.0 发布包中的整机 STEP、BOM、KER 和 Cell 资料 | 用户确认电机已购；结构材料评估已发布，实物盘点和 PLA 制造验证未完成 |
| 官方 MuJoCo | 本机已有源码和 v2 模型，提交见版本记录 | 历史演示不是本项目的遥操作基准，也不是实体能力证明 |
| 模型离线实验 | OpenArm SmolVLA 与双臂 ACT 均已用记录图像/状态输出动作，附可复现脚本与测量 | 没有运行闭环仿真或实机任务；没有验证 PLA 结构、折叠能力或本机微调效果 |
| 历史 OpenArm 与 LEAP 连接预览 | 几何拼接、关节运动画面、接口提取 | 转接件孔位、紧固与承载未完成验证；暂停此路线 |
| 钢琴实验软件 | 先前有评分与试验设计原型 | 没有实际五指按键试验；目前不作为平台验收 |
| 文献与技术报告 | 既有四篇笔记，以及 Unfolding Robotics 的模型、驱动、数据元信息和公开设计审查 | 本轮查的是文本、源码与元信息；没有复现成绩或逐帧评测录像 |

原始 CAD、论文 PDF、视频、虚拟环境和历史演示不重复塞入本仓库。实际开发产生的配置、代码、实验记录和原创外壳设计按用途加入，不先创建空目录。

## 上游与研究笔记

本项目复用 Enactic 的 [OpenArm](https://github.com/enactic/openarm) 平台。参考承力机构来自 OpenArm；Cadenza 是我们的集成、PLA 结构改造、外观与研究项目名称，不代表重新发明了机械臂。

- [OpenArm 硬件 2.0.0](https://github.com/enactic/openarm_hardware/releases/tag/2.0.0)：上游硬件标注 CERN-OHL-S-2.0。
- [官方文档](https://docs.openarm.dev/)与[遥操作](https://docs.openarm.dev/teleop/)：具体运行版本需与硬件一起核对。
- [研究笔记仓库](https://github.com/Jeffaaay/robotics-research-notes)：论文正文、PDF、图片和视频入口继续集中在各论文文件夹。本仓库只链接相关分析，不复制一套笔记。

复用或修改上游文件时保留原有版权、许可证与修改记录；后续新增外壳和控制代码分别记录来源。

项目与研究计划更新：2026-11-20 后续澄清。当前优先重设计打印承力结构，尽量避免定制金属，先单侧桌面模型演示，再扩展固定双臂；必要标准五金保留，下半身后续再做。2026-11-18 研究协议保留；2026-11-19 部件 FEA 结果未改变，本次只重绘图解，没有新增求解或实机测量。

</details>
