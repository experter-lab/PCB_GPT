# 嘉立创EDA执行入口

## 原理图阶段

- 使用原理图设计规则和 DRC 检查图纸外对象、不在网格的引脚、网络冲突和未连接状态。
- 使用批量标注保持位号稳定。
- 使用 Footprint Manager 检查符号引脚与封装焊盘映射。
- 使用 Schematic-to-PCB 更新工程，记录每次同步前后的器件、网络和飞线差异。

## PCB阶段

- 在 Design Rules 中设置全局间距、线宽、过孔、阻焊/锡膏扩展和区域规则。
- 用 Net Class 分配普通信号、电源、时钟、差分和高速网络的规则。
- 用 Differential Pair Manager 建立差分对，用 Equal Length Group Manager 表达确有时序要求的等长组。
- 在布线转角菜单选 45°。官方手册给出的布线中切换键为 `L`，切换后看预览确认实际模式。斜向转另一斜向也要检查转向量。[Routing Corner](https://prodocs.easyeda.com/en/pcb/route-routing-corner/index.html)
- 布线中按规则选择线宽和过孔，跨层前检查过孔尺寸、孔到孔、孔到铜和板层能力。
- 完成关键走线后铺铜并重新运行 DRC。实时 DRC 是辅助反馈，离线 DRC 才是交付记录的一部分。
- 保存源工程，按 [几何审查](route-review.md) 复核同一版本的 PCB。重新布线后保存、回读、重铺铜并记录新的检查结果。

## 输出阶段

- 输出 Gerber、NC Drill、板框和装配所需文件。
- 检查飞线、层映射、钻孔、板框尺寸、阻焊、丝印、极性、3D预览和板厂配置。
- 记录嘉立创EDA版本、规则版本、板层/板厚/铜厚和输出文件哈希。

## API和自动化

需要通过嘉立创EDA API或 CLI 修改工程时，先读取本地 EasyEDA API Skill 中对应类、方法和枚举的签名，再操作。不能凭猜测调用对象或字段。每次写操作后读取工程状态并运行对应检查。

原生记录读取依据为 [嘉立创EDA专业版 V3 文件说明](https://image.lceda.cn/files/lceda-pro-file-format-v3_2025.10.21.md) 与 Board2 样本。DOCHEAD 控制文档范围。CANVAS 的显示单位可切换，PCB 坐标与原理图坐标独立处理。Board2 板框实测 2440.94 × 1653.54 mil，对应约 62 × 42 mm。
