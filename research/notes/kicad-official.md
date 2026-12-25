# KiCad 官方规则与流程摘要

检索日期：2026-12-25

## 工作流

官方 Getting Started 采用原理图 → ERC → 封装选择 → 更新 PCB → 板框和层叠 → 器件布局 → 交互布线 → DRC → Gerber/制造输出的闭环。

## 原理图

Eeschema 文档覆盖 ERC、网络类、层次化原理图、标签、No Connect、封装分配、正反向标注和 BOM。可迁移到嘉立创EDA的核心原则是先完成电气语义和封装映射，再进入板级布局。

## PCB

Pcbnew 文档覆盖 Board Setup、层叠、设计规则、脚本化规则、推挤/绕行交互布线、差分对、长度调谐、DRC、Gerber、IPC-2581、ODB++、3D 预览和封装库。

## 计算器

PCB Calculator 对线宽、电气间距、过孔、传输线和 IPC-2221 线宽估算提供计算入口。计算结果必须注明假设条件，不能把计算器输出当作板厂承诺。

## 本地资料

- `research/pdf/kicad-getting-started-10.0.pdf`
- `research/pdf/kicad-schematic-editor-10.0.pdf`
- `research/pdf/kicad-pcb-editor-10.0.pdf`
- `research/pdf/kicad-pcb-calculator-10.0.pdf`

这些 PDF 从 KiCad 官方文档站下载，用于本项目的离线学习和交叉核对。
