---
name: jlc-eda-engineering-design
description: 用嘉立创EDA设计、复核或整理原理图和 PCB，按领域深拆公开工程并迭代绘板规则。适用于布局扇出、走线杂乱、直角折返、过孔过多、差分对、开关电源、模拟采样、RF、电机与 BMS、隔离、HDI、柔板和制造验收。可从 .epcb2、单板工程 ZIP 或 board.json 定位布线问题。
metadata:
  short-description: 嘉立创EDA原理图与PCB工程绘板规范
---

# 嘉立创EDA工程化设计 Skill

本 Skill 的目标是把电气意图、器件数据手册、目标板厂能力和嘉立创EDA的规则/检查入口连接成一条可复核的设计链。执行时优先读取项目内的规则文件和来源记录，再根据板卡类型加载相应参考资料。

## 按领域选择研究和绘板任务

- 画板前按电路功能选取 D01–D08，混合板可以同时选多个领域。原理图标出每个关键回路的源脚、负载、选装状态和回流，布局时先处理各领域共用的器件和边界。[领域执行细则](references/domain-profiles.md)
- 用户要求继续深造或复盘实板时，按指定领域接续“下一步”一栏。未指定时按路线表的顺序推进。锁定原件版本，对照原理图与各铜层，记录关键位号、网络和可复查的读数，比较两种摆法或另一块母本。[八领域研究路线](../../research/notes/domain-roadmap.md)
- 更新对应子题的证据等级、来源和规则适用范围。把原厂量测、几何提取、推算与本项目样板实测逐项标明。涉及安规、叠层或弯折时，缺失的设计输入列在交付记录中。[原件清单](../../research/notes/measurements/domain-sources.csv)

## 先确认的上下文

在修改原理图或 PCB 之前，读取并记录以下信息。缺项时把规则标为 `blocked_until_context` 或 `conditional`，不能用默认值冒充项目事实。

- 电源输入范围、最大电流、关键时钟和接口速率
- 板层、板厚、铜厚、阻抗要求、目标板厂和表面处理
- 关键器件的封装、焊盘、散热焊盘、推荐布局和 keepout
- 机械外形、安装孔、连接器位置、禁布区和装配方向
- 原理图与 PCB 的工程文件路径、当前 DRC/ERC 状态和待修问题

## 规则来源优先级

按以下顺序裁决冲突。每条被采用的规则都要在规则文件中保留 `source_refs`、`evidence.level`、`status` 和适用条件。

1. 项目专用机械约束、安规要求和用户明确要求
2. 目标板厂针对选定层叠、铜厚、工艺的能力表
3. 器件官方数据手册、参考设计和 Layout Guidelines
4. 嘉立创EDA官方文档、当前版本的规则与检查能力
5. KiCad、Altium、Cadence、Proteus、DipTrace等公开流程资料的共性原则
6. 工程经验和上游 Skill 的候选启发式规则

## 设计闭环

1. **需求与证据登记**。建立电源、接口、速度、机械和制造假设，给每个关键器件登记数据手册版本和页码。
2. **原理图治理**。按功能分块并画正交导线，逐脚追踪跨页路径、串阻与保护器件两侧。给关键元件写出服务引脚和放置意图。核对手册后处理悬空脚并运行电气检查。
3. **同步到PCB**。比较位号、物理引脚、焊盘、网络的对应关系并复核封装和飞线变化。抽查引脚对调、重复脚和裸露焊盘。
4. **板框、层叠和机械布局**。先放板框、安装孔、连接器和受机械约束的器件，再固定电源入口、主芯片、时钟、模拟前端和功率器件。
5. **关键网络优先**。先看去回路径，试走最窄通道的两侧及最难一根。拥堵时先调整朝向和扇出。优先完成电源回路、差分、时钟、采样和射频。
6. **按网络类布线**。用 Net Class、差分对和等长组表达宽度、间距、层、长度和过孔约束。宽度和阻抗不能只凭视觉判断。
7. **铺铜和回流路径**。完成关键走线后铺铜，检查参考平面连续性、跨层回流、地过孔和敏感区域的隔离，避免把铺铜当成连接正确性的替代品。
8. **走线清理与验收**。按下节检查普通直角、锐角折返和远绕。回读最终工程，重铺铜并复查原理图、PCB DRC、连通性、3D、Gerber 与钻孔。保存结果和规则版本。

## 每次画板或整理布线时

- 按拓扑选一个相近案例，记录可借鉴的摆法和本板不同的约束。电机控制、主控最小系统、降压和 USB 双口看[首轮读图笔记](../../research/notes/board-studies.md)。密集扇出、直角试改、模拟测量、接口选装与 RF 看[20 款工程图集](../../research/notes/board-atlas.md)。
- 先按装配状态追到外部脚，按焊盘物理顺序试摆每排两端和换排位置。把主路径、支路、弧线、通孔焊盘换层与多边形分别记录。见[原理图](references/schematic-rules.md)和[布局布线](references/layout-routing-rules.md)。
- PCB 普通连续线以横、竖和 45° 斜向走线，转向用 45° 或相切圆弧。交付前将未解释的直角和锐角折返清零。分支、孔盘、调长与特殊结构逐项回看。
- 有源文件时，布线前后从仓库根执行 `python -X utf8 -B skills/jlc-eda-engineering-design/scripts/audit_routes.py "板文件.epcb2"`，按 [审查说明](references/route-review.md) 处理坐标、图元 ID、绕行比与覆盖范围。保留两版路径图和关键网络差异。仅有图片时记录图层与人工读图范围。
- 在全板、单层与局部三个尺度复看。比较同一电气路径上的过孔、折点、长度和回流，记录保留绕行的理由。下一次改规则时把误报或漏报加入回归样例。

## 规则文件

主规则文件位于 [rules/jlc-eda-rules.yaml](rules/jlc-eda-rules.yaml)。它把规则分为原理图、布局、叠层、布线、电源/高速、模拟/RF、热设计、DFM和验收门禁，并为每条规则记录证据等级和适用条件。

- 需要当前项目参数的规则读取 `status: conditional` 或 `blocked_until_context`。
- 只描述推荐方向的规则使用 `severity: advisory`，不能把它们写成制造硬门槛。
- 任何小于板厂常规推荐值的几何值都必须绑定具体工艺、层叠和确认记录。
- 只要规则来源是工程启发式，就保留验证任务，不能标成官方硬限制。

## 参考资料路由

- 通用流程和门禁读取 [references/operating-model.md](references/operating-model.md)。
- 原理图、封装、网名和同步读取 [references/schematic-rules.md](references/schematic-rules.md)。
- 布局、叠层、回流和走线读取 [references/layout-routing-rules.md](references/layout-routing-rules.md)。
- 嘉立创EDA操作、规则入口和导出读取 [references/easyeda-execution.md](references/easyeda-execution.md)。
- 规则字段定义和证据状态读取 [references/rule-schema.md](references/rule-schema.md)。
- 规则来源短标识读取 [references/source-map.md](references/source-map.md)。

项目研究资料和来源索引位于 [../../research/notes/source-index.md](../../research/notes/source-index.md)。上游 `staystrongluo-eng/lceda-layout-skill` 保存在 `../../research/upstream/lceda-layout-skill`，只作为未授权原文的审阅副本，不直接改名重发。

## 交付和迭代要求

每次交付至少保留以下证据。工程文件快照、规则版本、原理图检查输出、PCB DRC 输出、Gerber/钻孔检查输出、关键器件依据和未关闭问题清单。若工具无法证明某项，就把该项写成未验证状态。

规则版本采用 `major.minor.patch`。新增来源或规则先进入 `provisional`，经过至少一个真实工程和一次独立检查后再升格为 `verified`。发现误报、漏报或与目标板厂能力冲突时，优先修改单条规则并保留变更记录。
