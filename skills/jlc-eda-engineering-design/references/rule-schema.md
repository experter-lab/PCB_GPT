# 规则字段定义

`rules/jlc-eda-rules.yaml` 是机器可读规则集。每条规则必须包含以下字段。

```yaml
- id: SCH-FOOTPRINT-001
  domain: schematic
  scope: project
  severity: block
  status: verified
  evidence:
    level: official
    source_refs:
      - easyeda-schematic-footprint-manager
  rationale: "符号引脚必须与封装焊盘编号一致"
  check:
    type: schematic_footprint_pin_pad_match
  parameters: {}
  remediation: "在 Footprint Manager 中修正映射后重新运行原理图检查"
```

## 字段约定

- `id`：稳定的唯一标识。升级规则时保留原 ID，除非语义完全改变。
- `domain`：`schematic`、`placement`、`stackup`、`routing`、`power`、`high_speed`、`analog`、`rf`、`thermal`、`dfm` 或 `verification`。
- `scope`：`project`、`board`、`netclass`、`net`、`component`、`region` 或 `process`。
- `severity`：`block`、`error`、`warning` 或 `advisory`。
- `status`：`verified`、`provisional`、`conditional`、`experimental` 或 `blocked_until_context`。
- `evidence.level`：`official`、`fabricator`、`datasheet`、`cross-platform` 或 `engineering-heuristic`。
- `source_refs`：指向 `research/notes` 中的来源标识或规则所在文档。没有来源的规则不能标为 `verified`。
- `check.type`：稳定的检查器类型，后续可映射到嘉立创EDA API、CLI或离线解析器。
- `parameters`：阈值、单位、条件和计算假设。数值必须带单位或清楚说明无单位。
- `remediation`：发现违规后可执行的修复方向。

## 数值规则

- `minimum` 表示不能低于的值，只有在证据明确且适用条件完整时才使用 `severity: block`。
- `recommended` 表示目标值，不能当作板厂绝对下限。
- `fabricator_floor` 表示板厂能力页的下限，使用前必须绑定工艺、层数、铜厚和表面处理。
- `calculated` 表示由线宽、电流、阻抗、温升或传播延迟计算得到的值，必须保留计算输入。
- `datasheet_required: true` 表示必须读取具体器件手册，通用规则不能替代器件建议。

## 证据升格

- `provisional` 规则经过来源交叉核对后进入工程试用。
- 在一个真实工程中通过检查并完成一次人工审阅后，可以保持 `provisional` 或升格为 `verified`，具体取决于是否具有通用性。
- 误报或漏报必须在 `research/notes` 或变更记录中写明案例、修复和回归结果。
