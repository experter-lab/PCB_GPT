# 规则来源标识映射

规则文件使用短标识，具体含义如下。

| 标识 | 来源 |
|---|---|
| `ti-usb3-ports` | H14–H27，TIDA-00890/891 的图纸、装配、ODB++、IPC、钻孔、功能步骤与两款 EVM 说明。[两板端子与局部复量](../../../research/notes/usb3-routing.md) |
| `ti-usb3-mux` | H28、H29，HD3SS3220 脚表、§6.3.4、表 7-3 与 SLLA481 表 1。H32 仅用于导通通道四端口计算。[资料定位](../../../research/notes/measurements/domain-sources.csv) |
| `ti-usb3-esd` | H30，TPD4E05U06 DQA 表 4-2 与 TPD6E05U06 RVZ 表 4-3，§7.4 的保护路径。[数据手册](https://www.ti.com/lit/ds/symlink/tpd4e05u06.pdf) |
| `ti-usb3-layout` | H31，SLLA414A §2.2、3.3、4.5、4.8、4.9，配合 H28 §9.1 核对对内匹配与孔桩。[布局指南](https://www.ti.com/lit/pdf/SLLA414) |
| `easyeda-xnet` | 嘉立创EDA专业版设计菜单中的 xNet 分析、预览、组内长度和 DRC。[官方操作说明](https://prodocs.lceda.cn/cn/pcb/design-xsignals/) |
| `ti-adc-rtd` | A13–A17，TIPD120 Rev A 设计指南、原理图、BOM、原生工程与 ADS1247 手册表 49。核电流交换、采样落点与比率误差。[试改与误差预算](../../../research/notes/adc-reference.md) |
| `ti-adc-wideband` | A18–A19，SBAU351 和 DC105 A 001 原理图、物料、IPC、加工图、四层铜与孔。按实装件追 R35/R56 选装支路。[逐段测量](../../../research/notes/measurements/dc105a-adc.json) |
| `ti-adc-reference` | A20 §8.3.2–3、§9.4 和 A21 图 52、61。核调制时钟、预充电、REFN 返回、输出电容稳定区与反馈接点。[手册定位](../../../research/notes/measurements/domain-sources.csv) |
| `sfh213-pad-map` | A2 图纸 PD1 符号、PcbDoc 和 NC 钻孔。A12 第 9–10 页阴极标记和推荐焊盘。跨库按 A/K 核查脚号和孔径。[SFH 213 映射](../../../research/notes/photodiode-tia.md) |
| `ti-tia-amplifiers` | A5 OPA320 §8.1.1 输入和反馈电容、§10 布局。A11 LMH5401 §5 反馈输出与信号输出、§11.1 输入输出脚下的完整地层。[原件定位](../../../research/notes/measurements/domain-sources.csv) |
| `ti-tia-pair` | A1–A4 单端与差分指南、TIPD176 Rev 1 铜图与 BOM。A6–A9 的 E2 001 原理图、BOM、加工图及六层图。A10 仅查包内容。[两板及八版试改](../../../research/notes/photodiode-tia.md) |
| `easyeda-design-rules` | `research/notes/easyeda-official.md`，EasyEDA PCB Design Rules |
| `easyeda-check-drc` | `research/notes/easyeda-official.md`，EasyEDA Check DRC |
| `easyeda-net-class-manager` | `research/notes/easyeda-official.md`，Net Class Manager |
| `easyeda-differential-pair-manager` | `research/notes/easyeda-official.md`，Differential Pair Manager |
| `easyeda-differential-pair-routing` | `research/notes/easyeda-official.md`，Differential Pair Routing |
| `easyeda-equal-length-group-manager` | `research/notes/easyeda-official.md`，Equal Length Group Manager |
| `easyeda-time-matching` | 嘉立创EDA专业版的焊盘对、延迟模式、引脚数据与过孔传播延迟属性。[焊盘对组管理器](https://prodocs.lceda.cn/cn/pcb/design-pad-pair-group-manager/) · [信号时间等长](https://prodocs.lceda.cn/cn/pcb/design-time-equal-length/) · [引脚延迟管理器](https://prodocs.lceda.cn/cn/pcb/tool-pin-delay-manager/) |
| `easyeda-blind-vias` | 嘉立创EDA多层板的命名规则、起止层与放置方式。F2 记录 V3 VIA 的 ruleName、viaType 和 unusedInnerLayers。[盲埋孔](https://prodocs.lceda.cn/cn/pcb/place-blind-buried-via/) · [V3 文件说明](https://image.lceda.cn/files/lceda-pro-file-format-v3_2025.10.21.md) |
| `easyeda-pad-net` | F2 的 COMPONENT、ATTR、PAD_NET 定义及 Board2 的复合 ID 实例。端子映射、同号多盘和空网处理。[V3 文件说明](https://image.lceda.cn/files/lceda-pro-file-format-v3_2025.10.21.md) · [Board2 复核](route-review.md) |
| `easyeda-prohibited-region` | 嘉立创EDA 禁止区域的图层和对象选择，铺铜与内电层分别复核。[操作手册](https://prodocs.lceda.cn/cn/pcb/place-prohibited-region/) |
| `easyeda-routing-corner` | `research/notes/easyeda-official.md`，Routing Corner |
| `easyeda-gerber-export` | `research/notes/easyeda-official.md`，Gerber export |
| `easyeda-schematic-drc` | `research/notes/easyeda-official.md`，Schematic DRC |
| `easyeda-schematic-wire` | `research/notes/easyeda-official.md`，Place Wire |
| `easyeda-schematic-net-label` | `research/notes/easyeda-official.md`，Place Net Label |
| `easyeda-schematic-no-connect` | `research/notes/easyeda-official.md`，Place No Connect |
| `easyeda-schematic-to-pcb` | `research/notes/easyeda-official.md`，Schematic to PCB |
| `easyeda-footprint-manager` | `research/notes/easyeda-official.md`，Footprint Manager |
| `easyeda-annotate-designator` | `research/notes/easyeda-official.md`，Annotate Designator |
| `kicad-getting-started` | `research/notes/kicad-official.md` and local KiCad Getting Started PDF |
| `kicad-pcb-editor` | `research/notes/kicad-official.md` and local KiCad PCB Editor PDF |
| `kicad-pcb-calculator` | `research/notes/kicad-official.md` and local KiCad PCB Calculator PDF |
| `altium-pcb-design-rules` | `research/notes/altium-official.md` |
| `cadence-orcad-drc` | `research/notes/cadence-official.md` |
| `jlcpcb-capabilities` | `research/notes/jlcpcb-capabilities.md` |
| `component-datasheet-required` | 项目提供的器件官方数据手册、参考设计和 Layout Guidelines。未提供时规则保持条件化。 |
| `foc-board2` | [案例 1、3](../../../research/notes/board-studies.md) · 上游 Case 1 毫米快照、Case 4 原生 PCB 和五页原理图 |
| `rp2040-minimal` | [案例 2](../../../research/notes/board-studies.md) · Raspberry Pi R3-S1，硬件手册图 5–11 与实际铜段 |
| `esp32s3-devkitc` | [案例 4](../../../research/notes/board-studies.md) · 乐鑫 V1.1 原理图与 PCB |
| `ti-tps54302` | [案例 3](../../../research/notes/board-studies.md) · TI SLVSDG6C 表 4-1、§7.4 与 SLVUAP9B 图 3-1、3-2、4-1 |
| `ti-ina181` | [案例 3](../../../research/notes/board-studies.md) · TI SBOS793H 表 5-1 与图 8-11 |
| `ti-lm5145` | TI SNVSAI4B 图 11-1、SNVU545A 图 19–25，降压换流与驱动回路。[D02 · P1–P3](../../../research/notes/domain-roadmap.md) |
| `lm5145-evm-ipc-gerber-topology` | TI SNVR500 Rev A 的原理图、IPC-D-356A、GTL/G1/G2/GBL 和钻孔资料配准。用于分开记录电容输入滤波位置、焊盘边缘间距与逐层铜连接。[D02 · P2](../../../research/notes/domain-roadmap.md) |
| `ti-tps61088` | TI SLVUAF2 图 2、3、7–10，SLVA790A 图 1–7，升压输出回路与偏压降容。[D02 · P4–P5](../../../research/notes/domain-roadmap.md) |
| `ti-flyback-rcd` | P6–P10。SNVU629 表 1、2 和图 7–9、28，BMC029A 变体 001 与 PCB，SNVA866A 图 3-2、4-6，SSZTCV6 图 2，LM5155x 保护选项。核 RCD、反馈注入与实装偏置。[原理图和试改](../../../research/notes/flyback.md) |
| `ti-flyback-psr` | P13–P15。SNVU592D 图 8–9、16–21，BSR033A 001 设计包与铜、钻孔，LM5180-Q1 §7.3.3、7.3.8、8.2.1.2.5、10.1。核采样时机、串联钳位和网类间距。[逐层读数](../../../research/notes/measurements/bsr033a-flyback.json) |
| `flyback-magnetics` | P6、P8 和 Würth 750317933 线上图纸 00、6A 的绕组、漏感夹具和绝缘声明。P16 第 1–2 页 YA8779 工作并脚、偏置电感及推荐焊盘。[图纸链接及交叉核对](../../../research/notes/flyback.md) |
| `flyback-semiconductors` | P11、P12、P17–P19。CSD19533Q5A 第 3 页和图 5 的输出电荷与电容，SS10P4 和 FSV340AF 反压，DFLZ24 测试电流，CMDD4448 重复和单脉冲限值。[原件定位](../../../research/notes/measurements/domain-sources.csv) |
| `ti-phase-dcr` | P20–P25、P35。PMP23380 与 PMP23187A 母板，LM5143-Q1 §8.3.14.2、§8.3.17.2、§11.1。核实装 RC、两相反馈和输入旁路同层铜路。[DCR 快照](../../../research/notes/measurements/pmp23380-phase.json) |
| `ti-phase-shunt` | P26–P32、P36。PMP23392 两个资料版本、LM5148-Q1 §7.3.12、§7.3.16、§8.4.1、LMG3100R017 端子表。核相间同步、预留铜、分流、专用间距和地孔。[分流快照](../../../research/notes/measurements/pmp23392-phase.json) |
| `ti-phase-measurement` | P24、P30 的热工况，P33 第 17–18 页铜阻温度系数，P34 图 7–9 双 LM5145 的逐相电流和阶跃窗口。[均流复查](../../../research/notes/multiphase.md) |
| `beaglebone-black-ddr3l` | BeagleBoard 固定提交 `c7bbdb9676c0cacc8dd9a2f656ee2dab34d98fca`。H1 原理图 D1，H2/H3 原件标记 RevD_250403，H6 BOM 标记 RevD_250421。H3 经 KiCad 10.0.9 导入，保存 22 网逐段坐标、摆位比较和局部试改。[D03 实板记录](../../../research/notes/beaglebone-ddr.md) |
| `ti-am335x-ddr3-routing` | TI SPRS717L Rev L §7.7.2.3 第 170–188 页，表 7-59、7-61/62、7-66–69，图 7-67。AM335x DDR3/DDR3L 的配置、参考面、回流旁路、分组与上限。[H4 原件](../../../research/notes/measurements/domain-sources.csv) |
| `ti-am335x-gpevm-16a` | H8、H9 中 3H0002 Rev 1.6A 的原理图、BOM、双面装配图、BRD 与设计表。按 50 网几何重建两颗同面 x8 的数据组和共享组。[工程复盘](../../../research/notes/gp-evm-ddr.md) |
| `ti-am335x-zcz-ibis` | H12 SPRM552C 的 ZCZ 封装模型，按 50 个球位对照 DDR 功能。模型备注及矩阵使用条件见[分接研究](../../../research/notes/ddr-mirror.md)。 |
| `jlc-six-layer-example` | H13 阻抗页的 JLC06161H-3313 叠层与材料表，用于局部截面估算。[资料登记](../../../research/notes/measurements/domain-sources.csv) |
| `ddr-mirror-window` | H8/H9 球阵派生的四网试板，A–K 十一版。两面球图、分接孔层、地岛截面和两次 DRC 为工程试验，阈值按 H4 与目标制造条件复核。[局部试板](../../../research/notes/ddr-mirror.md) |
| `ti-am335x-ddr-checklist` | H10，SPRABN2A 第 4 页 §2.6.2。VTT 主动放电对 CKE 的影响，RESET、CK 端接和参考电压。[TI 原文](https://www.ti.com/lit/pdf/sprabn2) |
| `ti-ddr-rule-timing` | TI SPRAAV0A 第 3、5 页，按时钟域分析飞行时延、最长曼哈顿距离与偏斜，芯片专用约束以 H4 为准。[H7 原件](../../../research/notes/measurements/domain-sources.csv) |
| `kingston-ddr3l-d2516ec` | Kingston 2023 MKF-944.2 第 2 页列出 D2516ECMDXGJD 的 DDR3/3L、4Gb、256M×16、96-ball FBGA 信息。它不能证明目标板实际装配批次。[D03 · H5](../../../research/notes/domain-roadmap.md) |
| `agni-orcad-reader-v0.21.1` | 一次性只读解析器，用于核对 Capture `.DSN` 中的网名和连接端点。对这份源仅采纳与 PDF 相符的 `DDR_CSN` 和 `DDR_D0..7` 连接。其解析把 DQM0 与 DQS0 端点合并，故不据其输出判定这两类网。[D03 · 解析边界](../../../research/notes/domain-roadmap.md) |
| `ti-isolation-evm` | TI SLUUBD5D §5.3、§5.8 和四层图，SLLU302 与 SLLU269A 接口选装。目标产品的适用标准、版本和测试证据由项目提供。[D06 · I1–I3](../../../research/notes/domain-roadmap.md) |
| `ti-pmp22682-e2-documents` | TIDM931 Rev E2 原理图、TIDM932 Rev E2 BOM 和 TIDM933 Rev E2 装配图。板图标题虽标 PCB Rev E3，不代表这三份材料中的 BOM/装配已升级为 E3。[D06 · I4–I6](../../../research/notes/domain-roadmap.md) |
| `ti-pmp22682-e3-fabrication` | TIDM934 的 Rev E3 逐层铜图，及 TIDM935 工程包内 E3 PcbDoc、IPC-D-356A、NC Drill 和 ODB++。当前公开导出中的 Gerber 有顶层和底层铜，四个内层以 E3 PDF 层图核对。[D06 · I7、I9](../../../research/notes/domain-roadmap.md) |
| `ti-pmp22682-e2-test` | TIDT232 报告中的四路 UCC12050 辐射 EMI 量测。照片标识为 PMP22682E2；其工况和量测只归于报告所示样机，不外推到 Rev E3 层图或用户产品。[D06 · I8](../../../research/notes/domain-roadmap.md) |
| `iec-insulation-catalog-2026-12-28` | IEC 官方目录截至 2026-12-28 的版次记录。60664-1:2020+AMD1:2025 CSV 为 3.1 版，TR 60664-2-1:2026 为 3.0 版，62368-1:2023 为 4.0 版且目录列有 2025-08 corrigendum。标准适用性、具体条款和本地采纳版本由产品项目确认。[D06 · 标准版本核对](../../../research/notes/domain-roadmap.md) |
| `nordic-ckaa-drills` | F1，nRF52840-CKAA 1.0 六种装配变体的 PcbDoc、孔表和逐层生产图。var1 的孔盘与开窗、var5 的供电扇出及元件孔。压合与填孔工艺需板厂确认。[D07 复盘](../../../research/notes/ckaa-hdi.md) |
| `nordic-dk-rf` | N1，PCA10056 3.0.3 第 2 页、400236 叠层与阻抗标记、贴片和生产铜图。接入状态与探头损耗按原厂指南。[D04 复盘](../../../research/notes/pca10056-rf.md) · [Nordic RF measurements](https://docs.nordicsemi.com/r/bundle/ug_nrf52840_dk/page/ug/dk/hw_rf_measure.html) |
| `murata-swf` | N2，O30E 目录 PDF 第 7、8、23 页。MM8130-2600 开关座、探头和座下布铜建议。[目录与哈希](../../../research/notes/measurements/domain-sources.csv) |
| `vesc-4-gates` | M1–M4 的 DRV8302 端子、六路栅阻、源极参考、R36 下拉和 R53/R54 取样。两种收折位置的实宽边距与重铺检查。[D05 复盘](../../../research/notes/vesc-gate-loops.md) |
| `ti-drv-gate` | M6 的分轨与三路采样，M7 DRV8302 的 SLx、SPx、SNx 和采样公式，M8 DRV8353R 第 78 页驱动环，M9 第 16–17 页走线图。[原件、页码和哈希](../../../research/notes/measurements/domain-sources.csv) |
| `ti-bq76952` | M10 §7.15、7.26、10.3、18.1，M11 §4.12、5.2.3 和过流保护表，M12 §2.6。采样极性、比较器与数字通道、体二极管控制和校准字段。[版本及交叉核对](../../../research/notes/bq76952-bms.md) |
| `ti-bms-pair` | M5 BMS029 的串联装配、四层图和 J2/J17 外接地。M13–M17 TIDA-010208 的分流、预放、双面铜图、原生 PCB 与室温放电测量。[端子与五版试摆](../../../research/notes/measurements/tida-010208-shunt.json) |
| `pixhawk-fmu-v2` | E1 第 1、5、12 页与 E2 的五网端子、六层板和三种装配状态。转换副本保留重铺与未连接项差异。[D08 装配与扇出](../../../research/notes/pixhawk-imu.md) |
| `ti-tps25750d` | E4 表 6-1、§7.3.1、7.4、9.3.3–5、9.4.1、12.1，E5 §9.3.9，E6 表 6-1 与 §9.4.1。D 版电源开关、启动与 CC 电容，BQ25731 OTG 条件及 TVS 接地。[原件定位](../../../research/notes/measurements/domain-sources.csv) |
| `ti-pd-port-pair` | E3 图 2-2、6-1 至 6-6 与 BOM。E7 的 A1 历史 PCB、四层铜和钻孔。E8–E9 核 B 版换料，E10 图 3-13、3-14 核指南 C 的换向，E11 §2.4.4 核独立充电器测试方法。[版本与实宽试改](../../../research/notes/usb-c-pd.md) |
| `nordic-nfc-flex` | PCA64110 v1.0.1。400148 的 GM4 补强、GM5/6 覆盖层、GTS、两面铜和两孔。[N1 截面](../../../research/notes/measurements/pca64110-flex.json) |
| `ti-flex-pair` | TIDA-060034 A 的双 TMP117、TIDA-01528 E1 的六指和空网名 OUT。按 CAD 与分层图复测。[F3–F14](../../../research/notes/flex-bend.md) |
| `jlc-flex-process` | 嘉立创柔板铜厚、开窗、补强和弯折工艺。按实际下单规格复核。[F17–F18](../../../research/notes/jlcpcb-capabilities.md) |
| `easyeda-flex` | 嘉立创EDA的补强图元、厚度字段、层号、外壳基线和铺铜。[F20–F25 操作](easyeda-execution.md) |
| `flex-coupon` | Altium 设计书第 19–25 页和网格地分析，配合局部试板对照。对位和应变为假设敏感度。[F15、F19 与 A–J](../../../research/notes/flex-bend.md) |
| `flex-endurance` | IPC-TM-650 2.4.3 F 的材料试样、回转行程及电气断续判据。[F16 原件定位](../../../research/notes/measurements/domain-sources.csv) |
| `olimex-adf-c` | E12–E22、E34。Rev.C 双麦、Codec、MCLK 重合段、音量分压、四层铜与钻孔。[端子和铜图](../../../research/notes/measurements/esp32-adf-audio.json) |
| `diodes-pam8003` | E23 第 2、4、7–9 页和 E24 第 2、4、5 页。输出极性、参考、旁路、磁珠和测量条件。[共板案例](../../../research/notes/audio-class-d.md) |
| `ti-amps078a` | E25–E30。TIDA-060026 装配 001、J9 两种输入、J4 极性、逐层铜图与带载扫频。[端子与截面](../../../research/notes/measurements/tida-060026-audio.json) |
| `ti-audio-bridge` | E31 §10.4、E32 引脚表和第 42 页、E33 §1.3.5。各电源组、VREF_N 返回和 BTL 对称差模模型。[工况复算](../../../research/notes/measurements/audio-class-d.json) |
| `route-review` | [项目几何审查口径](route-review.md) · 普通布线质量偏好与实板试用阈值 |
| `atlas-corners` | [B02、B15 局部试改](../../../research/notes/board-atlas.md) · [43 处转角坐标与焊盘距离](../../../research/notes/measurements/turns.csv) |
| `atlas-interfaces` | [B01–B04](../../../research/notes/board-atlas.md) · PCIe、串阻分段、USB 圆弧和以太网支路 |
| `atlas-placement` | [B05–B08](../../../research/notes/board-atlas.md) · 排针分支、背面 FPC 映射、PWM 扇出和并脚驱动 |
| `atlas-current` | [B09–B12](../../../research/notes/board-atlas.md) · 开关多边形、相电流、分流取样与 RTD 接法 |
| `atlas-analog` | [B13–B16](../../../research/notes/board-atlas.md) · 定时、运放反馈、DAC 分支和双电压域 |
| `atlas-branches` | [B17–B20](../../../research/notes/board-atlas.md) · 测试点、CAN 跳线、天线馈线和 NFC 线圈 |
| `operating-model` | `references/operating-model.md` |
| `upstream-layout-skill-audit` | `research/notes/upstream-lceda-layout-skill-audit.md` |
