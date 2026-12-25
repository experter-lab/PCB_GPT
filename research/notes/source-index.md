# PCB/原理图学习资料索引

2026-12-26 · v0.4.0 增补八个专业领域，新增 25 份 PDF、硬件包和原生设计文件的来源、定位与 SHA-256。原件保存在本机 `research/upstream/domains/`。研究表按子题记录进度，整板复盘按独立设计计数。[八专业方向与实板读图](domain-roadmap.md) · [专项原件清单](measurements/domain-sources.csv)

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

### 嘉立创EDA / EasyEDA 官方文档

- PCB Design Rules — https://prodocs.easyeda.com/en/pcb/design-design-rule/index.html
- Check DRC — https://prodocs.easyeda.com/en/pcb/design-check-drc/index.html
- Net Class Manager — https://prodocs.easyeda.com/en/pcb/design-net-class-manager/index.html
- Differential Pair Manager — https://prodocs.easyeda.com/en/pcb/design-differential-pair-manager/index.html
- Equal Length Group Manager — https://prodocs.easyeda.com/en/pcb/design-equal-length-group-manager/index.html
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
