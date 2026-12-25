# Cadence OrCAD X 官方规则摘要

检索日期：2026-12-25
来源：https://resources.academic.cadence.com/pcb-design-and-analysis-resources/2024-pcb-design-rule-checks-in-orcad-x

Cadence 页面把 DRC 类型分为 PDN完整性、电气错误、网络连通性、载流能力、信号完整性、器件间距、引脚/过孔间距、线宽、细间距器件、Via-in-Pad、盲/埋/微孔、环宽和浮空节点等。

OrCAD X 的约束类别还包括物理、电气、间距、制造、刚挠和 3D 清间距。Constraint Manager 同时服务原理图和 PCB，允许将物理约束集分配给指定网络。实时反馈可以在布线中指出偏离规则的对象，但修复和工程判断仍由设计者负责。

本项目采用其约束分层思想，但不会直接复制 Cadence 专有字段或界面名称到嘉立创EDA规则文件。
