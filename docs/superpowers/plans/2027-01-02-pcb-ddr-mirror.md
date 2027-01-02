# D03 镜像双 x8 分接复核实现计划

**目标**　接续[绘板规格](../../jlc-eda-skill-design-spec.md)与[研究路线](../../../research/notes/domain-roadmap.md)。检查用整网等长代替 A3 分段检查时会漏掉哪些错误。按装配面、分接层和实际回流决定试改。

**架构**　使用原有毫米快照、`DDR-CA-001`、`audit_pins.py` 和 `audit_routes.py`。原件在本机保留，试验板只承载独立绘制的局部通道。用 Python、PyYAML 复算路径，用 KiCad 重铺并回读铜层。

1. 复核 SPRR169 的 1.5A、1.6A 和 Starter Kit。验证两颗内存的 A1、行列方向、数据组以及同号球对应网络。缺镜像实板时明确试验边界。记录官方叠层、IBIS 封装模型和适用条件。
2. 先在 `skills/jlc-eda-engineering-design/tests/test_ddr_taps.py` 用现有 GP EVM 坐标核对 27 棵共享树，覆盖装配面冲突、断点和分接判据。在 `scripts/audit_ddr_taps.py` 按源到端接路径的公共前缀分段。验证两种装配的 A3 上限和跨度。
3. 在同一球阵上试走 CK、CKn、A10 和 A15。保存失败版本及选定版坐标、铺铜、邻线和过孔接入层。专项回归必须能从坐标重现整对端点齐平但 A3 超差的情形。按层距区分平面线长、使用孔长和空置孔段。
4. 记录到 `research/notes/ddr-mirror.md` 并更新 Skill、规则、来源、路线和规格。从仓库根按[上次 DDR 计划](2026-12-31-pcb-ddr-hdi.md)执行全量验证，另以 `python -X utf8 -B skills/jlc-eda-engineering-design/scripts/audit_ddr_taps.py research/notes/measurements/gp-evm-ddr-routes.json --loads U33 U34` 检查同面组，应报 24 条 A3 超长。
