# 上游 lceda-layout-skill 审计记录

仓库：https://github.com/staystrongluo-eng/lceda-layout-skill
本地副本：`research/upstream/lceda-layout-skill`
检出提交：`71fc464178f9fe3c66599f47aceff1e68a116c31`
检出时间：2026-12-25

2026-12-26 已独立读取 Case 4 的 PCB、五页原理图和 Case 1 的毫米快照。直角与过孔、绕行、位号核对、三张局部重绘及复现命令见 [实板复盘](board-studies.md)。

## 已确认的内容

- 顶层 `SKILL.md` 采用 Phase 0→1→2→3→4 的布局布线闭环，并要求产出 receipts。
- 仓库提供原理图独立 Skill、可机读规则 YAML、CLI 桥接、DRC triage、Gerber gate、布局提取和测试工具。
- 参考资料覆盖叠层/电源、高速数字、RF、模拟/音频、电机/BMS、工业/汽车和 DFM/机械。
- 规则中包含几何偏好、返回路径、地过孔、DC-DC 环路、Via-in-Pad、天线 keepout 和原理图命名约束。
- `ACCEPTANCE.md` 自己标明 8 项中 7 项通过，真实 Case 1/2 原始输入不在公开仓库，不能独立重跑。

## 许可与使用边界

仓库顶层没有 `LICENSE` 文件。当前工程保留未经修改的上游副本用于审阅和对比，没有把上游文件直接改名后当作本项目成果发布。后续自有 Skill 只吸收已通过官方文档、板厂能力和本地测试验证的原则，并在每条规则中保留来源和状态。

## 需要谨慎对待的内容

上游规则中的固定数值、长斜线阈值、角度偏好、回流过孔距离和局部代价阈值属于特定工程的候选经验，不应自动升级为所有板卡的硬限制。与 JLCPCB 当前能力页冲突的数值优先标记为待确认，不能直接覆盖板厂能力。
