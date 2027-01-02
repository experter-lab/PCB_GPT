# 嘉立创EDA工程绘板 Skill 设计规格

版本 0.18.0 · 2027-01-03

v0.18.0 共 55 条规则、176 项领域原件。新增 `RTR-USB3-001` 与差分分段复量工具，逐脚核对两款 USB 3.x 转接板的 65 组端子，保存两次原板坐标试改和十五版六层局部布线。嘉立创EDA目标板回读与样板测试待核。[实板复盘](../research/notes/usb3-routing.md) · [专项回归](../skills/jlc-eda-engineering-design/tests/test_usb3_evidence.py)

v0.17.0 共 54 条规则、157 项领域原件。新增 `ANA-AUDIO-001`，复核两板共 95 组端子，重放六版时钟清理和十四版功放局部布线。目标工程及同工况样板测试待核。[音频复盘](../research/notes/audio-class-d.md) · [专项回归](../skills/jlc-eda-engineering-design/tests/test_audio_evidence.py)

v0.16.0 共 53 条规则、134 项领域原件。扩展 `DFM-FLEX-001`，核对三块柔板和十版局部试走，增加补强记录清点、展开弯折带审查和网格地铜复测。成品叠层、嘉立创EDA目标工程和整件寿命待核。[试板与测量](../research/notes/flex-bend.md) · [专项回归](../skills/jlc-eda-engineering-design/tests/test_flex.py)

v0.15.0 共 53 条规则、111 项领域原件。扩展 `DDR-CA-001` 和 `STK-RETURN-001`。从同面实板核对 27 条共享路径，另做四网镜像试板十一版，复测分接层、过孔、参考面横截面和局部 DRC。镜像实板配套约束、嘉立创EDA目标板和封装时延待核。[试板与测量](../research/notes/ddr-mirror.md) · [专项回归](../skills/jlc-eda-engineering-design/tests/test_ddr_taps.py)

v0.14.0 共 53 条规则、108 项领域原件。新增 `PWR-PHASE-001`。对照两块六层双相电源板，保存 73 组端子、12 版改线和两种取样模型。专项回归复查输入旁路分岛、取样支路、网对间距和温差敏感度。嘉立创EDA回读、转换副本遗留错误、同工况相电流与温升待核。[双相专项](../research/notes/multiphase.md) · [回归](../skills/jlc-eda-engineering-design/tests/test_phase_evidence.py)

v0.13.0 共 52 条规则、91 项领域原件。新增 `PWR-FLYBACK-001`，扩展 `SCH-OPTION-001` 的装配参数覆盖检查。对照两款反激电源的钳位和反馈，记录 44 组端子、十六版试改、变宽处净距、远端取样、孔口开窗与五组原厂波形。RCD 模型失配、转换副本遗留 DRC、嘉立创EDA目标工程回读和样板复测待核。[反激电源专项](../research/notes/flyback.md)

v0.12.0 共 51 条规则、77 项领域原件。新增 `ANA-ADC-001`，按输入结构复核比率测量和开关电容基准。对照 TIPD120 与 DC105A，留存九版试改、隔离焊盘后的分支检查、异网间距回退、共模误差和采样窗口复算。目标嘉立创EDA工程回读、独立审阅与样板量测待做。[24 位 ADC 基准与输入](../research/notes/adc-reference.md)

v0.11.0 共 50 条规则、68 项领域原件。新增 `ANA-TIA-001`，扩展 `SCH-FOOTPRINT-001` 和 `ANA-KEEP-001`。对照 TIPD176 的双层局部退铜和 TIDA-01350 E2 的地参考要求，记录八版试改、转换断地、跨库极性映射与焊盘面积复算。嘉立创EDA目标工程回读、独立审阅和样板验证待做。[两款光电跨阻放大器](../research/notes/photodiode-tia.md)

v0.10.0 共 49 条规则、59 项领域原件。新增 `PWR-USBPD-001`，扩展 `RTR-ANGLE-001` 和 `VER-RECEIPT-001`。从 TPS25750EVM 与 TIDA-050047 的装配和供电方向追到控制器并脚、保护回流和过孔组。保留四层制造铜读数、九次 CC 布线试改与转换 DRC。嘉立创EDA目标工程及样板待验证。[USB-C PD 复盘](../research/notes/usb-c-pd.md)

v0.9.0 共 48 条规则、51 项领域原件。新增 `PWR-BMS-001`，扩展 `ANA-SHUNT-001` 和 `VER-RECEIPT-001`。以 BQ76952EVM 和 TIDA-010208 对照单颗与并联分流、开断状态及误差来源，复算五次滤波组试摆。目标嘉立创EDA回读及样板验证待做。[BMS 复盘](../research/notes/bq76952-bms.md)

v0.8.0 共 47 条规则、43 项领域原件。新增 `PWR-GATE-001` 和端子核对命令。D04 逐层核射频开关座，D05 对照六路栅极、三相源极及两种收折，D08 按装配组合拆分有效通路与预留铜段。[研究路线](../research/notes/domain-roadmap.md) · [原件清单](../research/notes/measurements/domain-sources.csv) · [射频测试口](../research/notes/pca10056-rf.md) · [电机驱动](../research/notes/vesc-gate-loops.md) · [飞控传感器](../research/notes/pixhawk-imu.md)

v0.7.0 的 D03 新增 `DDR-CA-001`，配合 `DDR-BYTE-001` 分别核对双负载分接、端接与字节内时序。D07 按实际层对、铜盘和表面开窗复核 WLCSP 扇出。[双颗 DDR3L](../research/notes/gp-evm-ddr.md) · [盲埋孔及供电变体](../research/notes/ckaa-hdi.md)

沿用 D02 的 LM5145 四层铜、D06 的隔离域和装配证据，以及 D03 单颗 x16 实板的 22 网坐标、两种 U12 摆位和三处碎折试改。该单颗板的转换副本重铺铜后有 97 项未连接，原生约束与实物验证待补。[单颗 x16 复盘](../research/notes/beaglebone-ddr.md)

此前两轮复盘 24 款独立设计，附 40 份源文件定位、133 条网的量测和两组局部试改。原厂测试、设计文件几何、目标平台试验与成品认证按各自版本记录。[首轮复盘](../research/notes/board-studies.md) · [第二轮图集及逐网读数](../research/notes/board-atlas.md)

## 目标

建立一套跨平台学习、规则分层、嘉立创EDA执行和证据化验收的工作流，覆盖：

- 原理图组织、网络命名、封装映射、标号和同步
- 器件布局、机械边界、功能分区、去耦、时钟、模拟和功率区域
- 叠层、参考平面、回流路径、过孔、差分对和等长组
- 低速数字、混合信号、DC-DC、电池/BMS、电机、高速数字、RF、热设计和装配
- 线宽、间距、孔径、环宽、阻焊、丝印、板边、V-Cut、Gerber和钻孔验收
- 规则来源、状态、工具输出、工程哈希和持续迭代

## 已研究的平台

嘉立创EDA/EasyEDA、KiCad、Altium Designer、Cadence OrCAD X/Allegro、Autodesk Fusion Electronics、Proteus Design Suite 和 DipTrace。平台资料只提取流程和约束体系的共性，具体执行仍以嘉立创EDA当前版本、目标板厂和器件手册为准。

## 资料交付

- `research/notes/source-index.md`：平台和来源总索引
- `research/notes/easyeda-official.md`：嘉立创EDA官方能力
- `research/notes/kicad-official.md`：KiCad官方流程和本地PDF
- `research/notes/altium-official.md`：Altium公开规则体系
- `research/notes/cadence-official.md`：OrCAD X约束与DRC分类
- `research/notes/proteus-diptrace.md`：Proteus和DipTrace平台摘要
- `research/notes/jlcpcb-capabilities.md`：JLCPCB官方制造能力摘录
- `research/notes/upstream-lceda-layout-skill-audit.md`：用户指定上游仓库审计
- `research/pdf/`：KiCad 10.0和DipTrace官方PDF学习资料

## 实现结构

- `skills/jlc-eda-engineering-design/SKILL.md`：入口工作流和规则路由
- `skills/jlc-eda-engineering-design/rules/jlc-eda-rules.yaml`：机器可读规则集
- `skills/jlc-eda-engineering-design/references/`：原理图、布局、领域和嘉立创EDA执行细则
- `skills/jlc-eda-engineering-design/scripts/validate_rules.py`：规则 schema 校验器
- `scripts/audit_pins.py` 按项目给出的同网与异网关系核对物理盘。支持嘉立创EDA V3 单板和带端子表的毫米快照，可在布线前使用。[端子审查](../skills/jlc-eda-engineering-design/references/route-review.md)
- `skills/jlc-eda-engineering-design/scripts/audit_routes.py` 与 `route_input.py` 读取铜线、按坐标定位转角、列出绕行和过孔复核项。[运行方法与适用范围](../skills/jlc-eda-engineering-design/references/route-review.md)
- `skills/jlc-eda-engineering-design/tests/test_routes.py` 覆盖转角、碎折两侧主线方向、分支、多层、记录版本、输入边界和实板回归。`tests/test_domain_evidence.py` 核对 D03 的料号、球位、过孔接入、字节预算和试改重放。
- `tests/test_multilayer_evidence.py` 按三维节点重建 GP EVM 的 50 棵信号树，复核分接次序、分层长度和时钟试改。CKAA 用钻孔、顶层铜、阻焊与锡膏读数分别复算孔盘对。
- `tests/test_tia_evidence.py` 复核光电管反接与换库、孔位配准、退铜和反馈几何，按有限增益带宽积复算跨阻与噪声增益。[专项测试](../skills/jlc-eda-engineering-design/tests/test_tia_evidence.py)

## 重要决策

1. 使用证据等级和规则状态分层，避免混淆板厂能力、器件约束和工程偏好。
2. 采用“项目约束 > 板厂能力 > 器件手册 > 官方工具文档 > 跨平台共性 > 工程启发式”的冲突裁决顺序。
3. 默认值只作为通用混合信号四层板的起始模板。涉及阻抗、温升、RF、安规、Via-in-Pad、微孔和等长的规则必须等待项目上下文。
4. 上游仓库没有顶层 LICENSE，因此只保留未修改副本做审阅，规则和 Skill 由本项目根据已核对来源独立整理。
5. “DRC通过”只证明当前规则集下没有检测到违规，不能替代信号完整性、热、机械、制造文件和实板验证。

## 验收标准

- Skill 通过 `quick_validate.py`。
- 规则 YAML 通过 `validate_rules.py`，规则 ID 不重复、证据字段完整、数值可解析。
- 每个 `verified` 规则有来源标识。
- 条件化规则不会被默认配置误当成绝对硬限制。
- 规则文件能够直接映射到嘉立创EDA的 Design Rules、Net Class、差分对、等长组、DRC和Gerber审阅入口。
- 新增规则必须带来源、适用条件、检查类型、修复方向和验证记录。

## 后续迭代顺序

1. D03 优先复核 USB 3.x 成对走线穿过插座、保护器件与换层孔的摆位和回流。D08 待补音频目标工程与带载实测。D07 待补柔板成品厚度、装配剖面和整件循环记录。D03 待补完整镜像实板与时延证据。D02 待补同步逐相电流和温升。D01 待补基准驱动和电流交换首样，D08 待补双向端口目标板和正反插波形，D05 待核原生放电驱动网，D07 待补填孔盖镀和生产验收证据。
2. 将 `conditional` 规则实例化为项目规则，运行嘉立创EDA原理图和 PCB 检查。
3. 对一个电源/混合信号案例和一个高速或 RF 案例进行回归，记录误报和漏报。目标板层、工艺、器件数据和实板工况须属于被验证的同一项目。
4. 逐条把经过真实工程验证的通用规则升格为 `verified`，其余保持 `provisional`。
5. 根据实际检查输出扩展离线审计器和嘉立创EDA API/CLI适配器。
