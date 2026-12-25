# 规则来源标识映射

规则文件使用短标识，具体含义如下。

| 标识 | 来源 |
|---|---|
| `easyeda-design-rules` | `research/notes/easyeda-official.md`，EasyEDA PCB Design Rules |
| `easyeda-check-drc` | `research/notes/easyeda-official.md`，EasyEDA Check DRC |
| `easyeda-net-class-manager` | `research/notes/easyeda-official.md`，Net Class Manager |
| `easyeda-differential-pair-manager` | `research/notes/easyeda-official.md`，Differential Pair Manager |
| `easyeda-differential-pair-routing` | `research/notes/easyeda-official.md`，Differential Pair Routing |
| `easyeda-equal-length-group-manager` | `research/notes/easyeda-official.md`，Equal Length Group Manager |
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
| `ti-tps61088` | TI SLVUAF2 图 2、3、7–10，SLVA790A 图 1–7，升压输出回路与偏压降容。[D02 · P4–P5](../../../research/notes/domain-roadmap.md) |
| `ti-isolation-evm` | TI SLUUBD5D §5.3、§5.8 和四层图，SLLU302 与 SLLU269A 接口选装。目标产品的适用标准、版本和测试证据由项目提供。[D06 · I1–I3](../../../research/notes/domain-roadmap.md) |
| `nordic-ckaa-drills` | nRF52840-CKAA v1.0 var1 的钻孔报告与三份孔坐标，压合与填孔工艺需板厂确认。[D07 · F1](../../../research/notes/domain-roadmap.md) |
| `nordic-nfc-flex` | Nordic PCA64110 v1.0.1 图纸第 1–3 页的柔板线圈与引出。弯折寿命和材料数据需另取证。[D07 · N1](../../../research/notes/domain-roadmap.md) |
| `route-review` | [项目几何审查口径](route-review.md) · 普通布线质量偏好与实板试用阈值 |
| `atlas-corners` | [B02、B15 局部试改](../../../research/notes/board-atlas.md) · [43 处转角坐标与焊盘距离](../../../research/notes/measurements/turns.csv) |
| `atlas-interfaces` | [B01–B04](../../../research/notes/board-atlas.md) · PCIe、串阻分段、USB 圆弧和以太网支路 |
| `atlas-placement` | [B05–B08](../../../research/notes/board-atlas.md) · 排针分支、背面 FPC 映射、PWM 扇出和并脚驱动 |
| `atlas-current` | [B09–B12](../../../research/notes/board-atlas.md) · 开关多边形、相电流、分流取样与 RTD 接法 |
| `atlas-analog` | [B13–B16](../../../research/notes/board-atlas.md) · 定时、运放反馈、DAC 分支和双电压域 |
| `atlas-branches` | [B17–B20](../../../research/notes/board-atlas.md) · 测试点、CAN 跳线、天线馈线和 NFC 线圈 |
| `operating-model` | `references/operating-model.md` |
| `upstream-layout-skill-audit` | `research/notes/upstream-lceda-layout-skill-audit.md` |
