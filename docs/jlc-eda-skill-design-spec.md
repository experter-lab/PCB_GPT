# 嘉立创EDA工程绘板 Skill 设计规格

版本 0.6.0 · 2026-12-31

v0.6.0 共 45 条规则、35 项领域原件。D02 按焊盘网名追到 LM5145 的四层铜，D06 核对隔离域、装配版本和测试条件。D03 新增 `DDR-BYTE-001`，按 AM335x 的数据字节、参考面和独立长度上限执行。BeagleBone Black 案例保留 22 网坐标、两种 U12 摆位和三处碎折试改。转换副本重铺铜后有 97 项未连接，原生约束、嘉立创EDA和实物验证待补。[研究路线](../research/notes/domain-roadmap.md) · [原件清单](../research/notes/measurements/domain-sources.csv) · [D03 复盘](../research/notes/beaglebone-ddr.md)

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
- `skills/jlc-eda-engineering-design/scripts/audit_routes.py` 与 `route_input.py` 读取铜线、按坐标定位转角、列出绕行和过孔复核项。[运行方法与适用范围](../skills/jlc-eda-engineering-design/references/route-review.md)
- `skills/jlc-eda-engineering-design/tests/test_routes.py` 覆盖转角、碎折两侧主线方向、分支、多层、记录版本、输入边界和实板回归。`tests/test_domain_evidence.py` 核对 D03 的料号、球位、过孔接入、字节预算和试改重放。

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

1. D03 对照双 x8 镜像与单 x16 的时钟和数据负载。缺配套叠层时先做 D07 的 CKAA 焊盘与钻孔配准。
2. 将 `conditional` 规则实例化为项目规则，运行嘉立创EDA原理图和 PCB 检查。
3. 对一个电源/混合信号案例和一个高速或 RF 案例进行回归，记录误报和漏报。目标板层、工艺、器件数据和实板工况须属于被验证的同一项目。
4. 逐条把经过真实工程验证的通用规则升格为 `verified`，其余保持 `provisional`。
5. 根据实际检查输出扩展离线审计器和嘉立创EDA API/CLI适配器。
