# DDR 负载和盲埋孔复核实现计划

**目标**　在嘉立创EDA评审中，按实际接入的器件和铜层识别支线、过孔和连续转角。接续[绘板规格](../../jlc-eda-skill-design-spec.md)与[八领域路线](../../../research/notes/domain-roadmap.md)的 D03、D07。

**架构**　复用 `skills/jlc-eda-engineering-design/` 下的毫米快照和直线审查器。实板坐标与图放入 `research/notes/measurements/` 和 `research/notes/figures/`。用 Python 3.10+、PyYAML 和标准库回归。

1. 在 `tests/test_routes.py` 固定同网、同坐标的直角，只改变过孔层对。四层快照给出物理层序和 `span: [1, 2]`，L2 上应列孔内汇接，L4 上应报直角。嘉立创EDA V3 的 `VIA.ruleName` 若仍待解析，列出孔 ID 和规则名，保留转角候选，跳过依赖该孔的绕行比。先运行样例复现，再调整 `scripts/route_input.py` 与 `scripts/audit_routes.py`，检查普通通孔回归。

   ```powershell
   python -X utf8 -B -m unittest discover -s skills/jlc-eda-engineering-design/tests -p test_routes.py -v
   ```

2. 对照 TI GP EVM 3H0002 Rev 1.6A 和 BeagleBone Black。对齐原理图、BOM、双面装配、BRD 和设计表各自的版本。按球位校准单位，逐网重放 U2 到 U33、U34 和端接的共享主干、分支与路径，复核 R598 的接法。分别核实同面和镜像适用条件。保存 `gp-evm-ddr.md` 和 `measurements/gp-evm-ddr-routes.json`。
3. 用 F1 var1 的 104 个孔对齐 PcbDoc、钻孔和四层 Gerber，叠加顶层焊盘、阻焊与锡膏，检查变体。按每个孔的起止层判断实际穿过的表面，复核共心和偏心、填孔、盖镀及层间连接。在 `ckaa-hdi.md` 与 `measurements/ckaa-hdi.json` 保留读数和复查口径。
4. 在 `tests/test_domain_evidence.py` 和专项回归样例中从原始落点重算分支与孔盘关系。更新规则、Skill、资料索引和路线。按两份板级快照各跑一次直角审查，对有坐标的候选叠铜复查，保存具体理由。下面的全量测试、两项校验和差异检查均需通过。

```powershell
python -X utf8 -B -m unittest discover -s skills/jlc-eda-engineering-design/tests -v
python -X utf8 -B skills/jlc-eda-engineering-design/scripts/validate_rules.py skills/jlc-eda-engineering-design/rules/jlc-eda-rules.yaml
python -X utf8 -B "$env:USERPROFILE/.codex/skills/.system/skill-creator/scripts/quick_validate.py" skills/jlc-eda-engineering-design
git diff --check
```
