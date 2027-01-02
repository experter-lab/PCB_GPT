# PCB/原理图学习资料索引

2027-01-03 · v0.18.0 已登记 176 项领域原件。新增 TI 两板 ODB++、装配、器件资料与四端口模型。[USB 3.x 复盘](usb3-routing.md) · [音频布板复盘](audio-class-d.md) · 原件保存在本机 `research/upstream/domains/`。[柔板弯折与网格地](flex-bend.md) · [镜像双 x8 局部试板](ddr-mirror.md) · [双相电源与取样试改](multiphase.md) · [八领域研究路线](domain-roadmap.md) · [来源、版本定位与 SHA-256](measurements/domain-sources.csv) · [反激钳位和反馈](flyback.md) · [24 位 ADC 基准与滤波](adc-reference.md) · [光电跨阻放大器](photodiode-tia.md) · [USB-C PD](usb-c-pd.md) · [两款 BMS](bq76952-bms.md) · [PCA10056](pca10056-rf.md) · [VESC](vesc-gate-loops.md) · [Pixhawk](pixhawk-imu.md)

平台资料检索于 2026-12-25。2026-12-26 两轮共复盘 24 款独立设计。首轮为双电机板、Raspberry Pi、TI 与乐鑫。第二轮含嘉立创EDA样例、社区工程、SparkFun 和 Adafruit，附 40 份源文件定位、133 条网的量测和两组局部试改。[首轮四款](board-studies.md) · [第二轮 20 款](board-atlas.md) · [固定版本及校验值](measurements/sources.csv)

## 资料分层

- **官方工具文档**：用于确认软件的对象模型、规则入口、检查器能力和导出流程。
- **板厂能力页**：用于确认可制造边界。板厂能力不能直接替代项目级设计规则，必须结合层叠、材料、铜厚、工艺和批次确认。
- **公开应用笔记/教材**：用于学习电源回路、回流路径、模拟/高速布局和封装落地。
- **工程经验/上游 Skill**：只能作为候选规则，必须通过官方文档、器件手册、目标板厂能力和实板验证后升格。

## 已核对的主要平台

| 平台 | 原理图 | PCB布局/走线 | 规则与检查 | 资料定位 | 本项目用途 |
|---|---:|---:|---|---|---|
| 嘉立创EDA / EasyEDA | 是 | 是 | 设计规则、Net Class、差分对、等长组、DRC、Gerber/JLCPCB输出 | 官方 Pro 文档 | 最终执行平台 |
| KiCad | 是 | 是 | ERC、Board Setup、Net Classes、差分对、长度调谐、DRC、Gerber/IPC-2581/ODB++ | 官方 10.0 文档和 PDF | 开源规则与流程对照 |
| Altium Designer | 是 | 是 | 约束驱动规则、DFM、SI/EMI、阻抗、长度匹配、制造检查 | Altium 官方 Learning/Resources | 高级规则体系对照 |
| Cadence OrCAD X / Allegro | 是 | 是 | Constraint Manager、物理/电气/间距/制造/3D约束、实时 DRC | Cadence PCB Academic Center | 约束管理与 DRC 分类对照 |
| Autodesk Fusion Electronics | 是 | 是 | 原理图、PCB、ECAD/MCAD协同、设计规则、CAM | Autodesk 官方资料 | 机械协同和输出流程对照 |
| Proteus Design Suite | 是 | 是 | ARES PCB、推挤布线、差分对、电源平面、DRC、仿真联动 | Labcenter 官方产品页和教程 | 教学/仿真流程对照 |
| DipTrace | 是 | 是 | Design Rules、Net Classes、实时 DRC、Gerber/ODB++、库编辑 | DipTrace 官方教程与帮助 | 可下载教材和规则对照 |

## 直接来源

### D01 光电跨阻放大器

- A1、A2、A4、A5 和 A12 对应 TIPD176 指南、Rev 1 工程与制造图、BOM、OPA320 和 SFH 213 手册。按极性对齐两套焊盘编号，核对原生走线、38 个钻孔、局部退铜和试改后的输出参考面。[原板与试改对照](photodiode-tia.md) · [端子、几何和模型](measurements/tipd176-tia.json)
- A3、A6–A11 对应 TIDA-01350 指南、E2 001 原理图和物料、加工与逐层图、CAM 包及 LMH5401 手册。A10 仅核对归档内容，信号笔画和地层避空取自 A9。制造 Gerber 下载需 myTI 登录。[分层图读数](measurements/tida-01350-tia.json)

### D03 BeagleBone Black DDR3L

- BeagleBoard 固定提交 `c7bbdb9676c0cacc8dd9a2f656ee2dab34d98fca` 下的 H1 原理图标 Rev D1，H2 DSN 与 H3 BRD 文件名含 RevD_250403，H6 BOM 的第 48 行标 RevD_250421。第 16 行 U12 与设计属性一致。按 44 个球位核对 H1 与 H3，确认 DQM0、DQS0 分属两条网。
- H4 为 TI SPRS717L Rev L，第 170–188 页用于配置、参考层、字节分组、最长曼哈顿距离和偏斜。H5 为 Kingston MKF-944.2 料号资料。H7 是 H4 点名的 TI SPRAAV0A 通用时序说明。
- KiCad 10.0.9 读取 H3 Allegro 17.4，在转换副本试改 D1、D2、D15。记录读取限制和重铺铜差异。[实板复盘](beaglebone-ddr.md) · [逐段几何和报告摘要](measurements/beaglebone-ddr-routes.json)

### D03 TI AM335x GP EVM 同面双 x8

- H8、H9 分别取 SPRR164、SPRR169 中的 3H0002 Rev 1.6A 文件。用原理图、BOM、双面装配图和原生 BRD 对齐 50 条 DDR 网络。记录旧版设计表的负载次序、当前分接点和时钟短段试改。[实板复盘](gp-evm-ddr.md) · [逐段几何与试改](measurements/gp-evm-ddr-routes.json)
- H4 第 180–182 页和表 7-68 区分同面与镜像的 A3 偏斜。H10 第 4 页 §2.6.2 用于低功耗下的 CKE、RESET 和端接方式。[TI 检查表](https://www.ti.com/lit/pdf/sprabn2)

### D03 镜像分接与层间回流

- H11 第 6 页核对 Starter Kit 的单颗配置。H12 的 ZCZ 封装模型对照 50 个控制器球，H13 提供 JLC06161H-3313 示例截面。按 H9 球阵在试板上比较十一版扇出、信号走线与重铺铜。[图与工程](ddr-mirror.md) · [坐标和截面](measurements/ddr-mirror.json)

### D07 Nordic WLCSP 与嘉立创EDA盲埋孔

- F1 固定在 nRF52840-CKAA 1.0。配准 var1–6 的 632 条钻孔记录。以 var1 叠查四层铜和 U1 的阻焊、锡膏，再对照 var5 的电源扇出与 NFC 元件孔。[球位和孔盘复盘](ckaa-hdi.md) · [坐标与制造输出读数](measurements/ckaa-hdi.json)
- F2 对应嘉立创EDA V3 的 VIA 字段。用命名规则追层对，按有孔盘的层审查转角。[盲埋孔](https://prodocs.lceda.cn/cn/pcb/place-blind-buried-via/) · [V3 文件说明](https://image.lceda.cn/files/lceda-pro-file-format-v3_2025.10.21.md)

### 嘉立创EDA / EasyEDA 官方文档

- PCB Design Rules — https://prodocs.easyeda.com/en/pcb/design-design-rule/index.html
- Check DRC — https://prodocs.easyeda.com/en/pcb/design-check-drc/index.html
- Net Class Manager — https://prodocs.easyeda.com/en/pcb/design-net-class-manager/index.html
- Differential Pair Manager — https://prodocs.easyeda.com/en/pcb/design-differential-pair-manager/index.html
- Equal Length Group Manager — https://prodocs.easyeda.com/en/pcb/design-equal-length-group-manager/index.html
- [信号时间等长](https://prodocs.lceda.cn/cn/pcb/design-time-equal-length/) · [引脚延迟管理器](https://prodocs.lceda.cn/cn/pcb/tool-pin-delay-manager/)
- Route Single Routing — https://prodocs.easyeda.com/en/pcb/route-single-routing/index.html
- Differential Pair Routing — https://prodocs.easyeda.com/en/pcb/route-differential-pair-routing/index.html
- Routing Width — https://prodocs.easyeda.com/en/pcb/route-routing-width/index.html
- Routing Corner — https://prodocs.easyeda.com/en/pcb/route-routing-corner/index.html
- Gerber export — https://prodocs.easyeda.com/en/pcb/export-pcb-fabrication-file-gerber/index.html
- Schematic design rules — https://prodocs.easyeda.com/en/schematic/design-design-rule/
- Schematic DRC — https://prodocs.easyeda.com/en/schematic/design-check-drc/
- Schematic to PCB — https://prodocs.easyeda.com/en/schematic/design-update-convert-schematic-to-pcb/
- Wire / net label / net flag / no-connect — https://prodocs.easyeda.com/en/schematic/place-wire/ , https://prodocs.easyeda.com/en/schematic/place-net-label/ , https://prodocs.easyeda.com/en/schematic/place-net-flag/ , https://prodocs.easyeda.com/en/schematic/place-no-connect/
- Annotate and footprint manager — https://prodocs.easyeda.com/en/schematic/design-annotate-designator/ , https://prodocs.easyeda.com/en/schematic/tools-footprint-manager/

### KiCad 官方资料

- Documentation landing page — https://docs.kicad.org/
- Getting Started — https://docs.kicad.org/10.0/en/getting_started_in_kicad/getting_started_in_kicad.html
- Schematic Editor — https://docs.kicad.org/10.0/en/eeschema/eeschema.html
- PCB Editor — https://docs.kicad.org/10.0/en/pcbnew/pcbnew.html
- PCB Calculator — https://docs.kicad.org/10.0/en/pcb_calculator/pcb_calculator.html
- Local PDFs — `research/pdf/kicad-getting-started-10.0.pdf`, `research/pdf/kicad-schematic-editor-10.0.pdf`, `research/pdf/kicad-pcb-editor-10.0.pdf`, `research/pdf/kicad-pcb-calculator-10.0.pdf`

### Altium 官方资料

- PCB design rules — https://resources.altium.com/p/pcb-design-rules

该页面覆盖 DFM、SI、EMI/EMC、RF、机械约束、线宽、间距、孔径、环宽、阻焊扩展、板边、阻抗、差分对、等长、过孔数量和器件间距，并明确说明通过 DRC 不等于已经证明电气性能、制造文件和装配全部正确。

### Cadence 官方资料

- PCB Design Rule Checks in OrCAD X — https://resources.academic.cadence.com/pcb-design-and-analysis-resources/2024-pcb-design-rule-checks-in-orcad-x

该页面确认 OrCAD X 的约束类别包括物理、电气、间距、制造、刚挠和 3D 间隙等。Constraint Manager 可从原理图和 PCB 阶段共同管理约束，实时 DRC 只负责指出偏差，设计者仍需判断和修复。

### Autodesk Fusion Electronics

- Autodesk PCB design overview — https://www.autodesk.com/solutions/pcb-design
- Autodesk Fusion Electronics support — https://www.autodesk.com/support/technical/article/caas/sfdcarticles/sfdcarticles/Autodesk-Fusion-Electronics.html

用于对照 ECAD/MCAD 协同、器件和外壳协同、制造输出及规则设置。页面内容随产品版本更新，具体菜单和约束字段以当前版本界面为准。

### Proteus

- Product overview — https://www.labcenter.com/
- PCB layout — https://www.labcenter.com/pcb-layout/
- Tutorials — https://www.labcenter.com/tutorials/

Proteus 适合学习原理图、仿真和 ARES PCB 的联动流程。其仿真能力不能替代高速信号完整性、PDN 或板厂 DFM 验证。

### DipTrace 官方资料

- Tutorials and docs — https://diptrace.com/support/tutorials/
- Local PDFs — `research/pdf/diptrace-tutorial.pdf`, `research/pdf/diptrace-trainings.pdf`

官方教程覆盖简单原理图、转换到 PCB、制造文件、器件/封装库以及软件功能。官方帮助还覆盖 Design Rules、Net Classes、实时 DRC、Gerber/ODB++、3D 预览和自动布线。

### JLCPCB 官方制造能力

- PCB Manufacturing & Assembly Capabilities — https://jlcpcb.com/capabilities/pcb-capabilities

该页面是本项目默认制造边界的第一来源。页面访问日期为 2026-12-25。原始表格内容已摘录到 `jlcpcb-capabilities.md`。

## 不下载的标准

IPC-2221、IPC-2152、IPC-7351、IPC-6011/6012 等标准可能需要购买或受许可限制。本项目不抓取未经授权的完整标准文本，只记录官方公开摘要和通过 KiCad/厂商资料可验证的工程映射。需要标准原文时，使用用户已有的合法版本或采购渠道。
