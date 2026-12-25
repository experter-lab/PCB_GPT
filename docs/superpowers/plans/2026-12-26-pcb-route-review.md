# 原理图与布线实证审查实现计划

> 工程维护者按下列顺序执行，每步留存可重现的证据。

**目标** 在嘉立创EDA绘板过程中提前发现直角、绕远及原理图意图丢失。

**结构** 在现有 Skill 内执行。原生记录和已有的毫米快照共用同一几何检查器，图例与证据另放在研究笔记。使用 Python 3.10+、PyYAML 和标准库。

1. 读取 `research/upstream/lceda-layout-skill/cases/case4_foc_board2` 的 PCB、五页原理图和层图。对照 Raspberry Pi、TI、乐鑫的原理图与 PCB，将端点、单位、版次和技术取舍记入 `research/notes/board-studies.md`。
2. 在 `skills/jlc-eda-engineering-design/tests/test_routes.py` 写出直角、锐角、跨层、分支、旧记录、绕行和空输入的回归样例。先运行下列第一条命令确认缺失的能力。用 `scripts/audit_routes.py` 读取单板，逐网、逐层汇总端点转角和几何绕行，加入原生记录读取器 `scripts/route_input.py`。重复测试，要求全部通过。
3. 同一工具跑 Case 1 的 `expected/board.json` 和 Case 4 的 `input/FOC_LL_Board2.zip`。核对线段数 1834 与 1352，抽检 LED_1、USB 和采样链。定位与上游口径不同的条目。用原始坐标制作读图对照。
4. 将判据写入 `rules/jlc-eda-rules.yaml`、`references/` 和 `SKILL.md`，核对来源及规则参数，更新 `docs/jlc-eda-skill-design-spec.md`。从仓库根执行下列检查，规则结果应为 `ok`，Skill 验证应通过。

```powershell
python -X utf8 -B -m unittest discover -s skills/jlc-eda-engineering-design/tests -v
python -X utf8 -B skills/jlc-eda-engineering-design/scripts/validate_rules.py skills/jlc-eda-engineering-design/rules/jlc-eda-rules.yaml
python -X utf8 -B "$env:USERPROFILE/.codex/skills/.system/skill-creator/scripts/quick_validate.py" skills/jlc-eda-engineering-design
git diff --check
```
