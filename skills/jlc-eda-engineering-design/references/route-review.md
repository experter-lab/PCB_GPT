# 嘉立创EDA走线复核

在保存的副本上工作。从工程目录选择一个 `.epcb2`，或使用只包含一块 PCB 的工程 ZIP。也可读取上游 v1.0 的毫米 `board.json`。从仓库根执行，使用 Python 3.10+ 和 PyYAML。

```powershell
$tool = 'skills/jlc-eda-engineering-design/scripts/audit_routes.py'
$raw = python -X utf8 -B $tool 'board.epcb2'
$code = $LASTEXITCODE
if ($code -eq 2) { throw '请核对源文件和版本' }
$report = $raw | ConvertFrom-Json
$report.summary
$report.findings | Format-Table net, kind, layer, at_mm, turn_deg, ratio, count
$raw | Set-Content -Encoding utf8 'board-review.json'
```

退出 1 表示检测到直角或锐角折返候选。退出 0 表示这两类计数均为零。两者都要读取 `coverage`、`findings` 和 `nets`。退出 2 表示本次输入或读取失败。报告带原文件 SHA-256 和规则版本。为两版分别命名输出文件。

## 布线前和导出后核对端子

从原理图和料号脚表写出 `pin_checks`。每组有唯一的 `id`、`relation` 和至少两个不同的 `位号.脚号`。`same_net` 要求全部同网，`different_net` 要求任意两脚都异网。两侧隔着电阻、开关或放大器时，按裸板预期分组。触点状态、装配和实际铜连接分别回查。[Board2 条件文件](../../../research/notes/measurements/foc-board2-pins.json)

```powershell
$pins = 'skills/jlc-eda-engineering-design/scripts/audit_pins.py'
$data = 'research/notes/measurements'
python -X utf8 -B $pins 'board.epcb2' --checks 'my-pin-checks.json'
python -X utf8 -B $pins "$data/pca10056-rf.json"
python -X utf8 -B $pins "$data/vesc-gate-loops.json"
python -X utf8 -B $pins "$data/pixhawk-imu.json"
python -X utf8 -B $pins "$data/tida-010208-shunt.json"
python -X utf8 -B $tool "$data/tida-010208-shunt.json"
python -X utf8 -B $pins "$data/tida-050047-pd.json"
python -X utf8 -B $tool "$data/tida-050047-pd.json"
python -X utf8 -B $pins "$data/tipd120-adc.json"
python -X utf8 -B $tool "$data/tipd120-adc.json"
python -X utf8 -B $pins "$data/dc105a-adc.json"
python -X utf8 -B $pins "$data/tipd176-tia.json"
python -X utf8 -B $tool "$data/tipd176-tia.json"
python -X utf8 -B $pins "$data/tida-01350-tia.json"
python -X utf8 -B $pins "$data/pmp23380-phase.json"
python -X utf8 -B $tool "$data/pmp23380-phase.json"
python -X utf8 -B $pins "$data/pmp23392-phase.json"
python -X utf8 -B $tool "$data/pmp23392-phase.json"
python -X utf8 -B $pins "$data/bsr033a-flyback.json"
python -X utf8 -B $tool "$data/bsr033a-flyback.json"
python -X utf8 -B $pins "$data/bmc029a-flyback.json"
python -X utf8 -B $tool "$data/bmc029a-flyback.json"
python -X utf8 -B $pins "$data/esp32-adf-audio.json"
python -X utf8 -B $tool "$data/esp32-adf-audio.json"
python -X utf8 -B $pins "$data/tida-060026-audio.json"
python -X utf8 -B $tool "$data/tida-060026-audio.json"
python -X utf8 -B $pins 'research/upstream/lceda-layout-skill/cases/case4_foc_board2/input/FOC_LL_Board2.zip' --checks "$data/foc-board2-pins.json"
```

原生单板的条件通过 `--checks` 传入。脚本将有效 COMPONENT 与 ATTR 的 Designator 配对，按 PAD_NET 复合 ID 或正文的 padNum、padId 读取 padNet。可在首条铜线画出前运行。v1.0 快照从 `terminals` 读取 ref、pad、net，可内嵌 `pin_checks` 或使用单独的条件文件。位号和网名按原值核对。

退出 0 表示指定关系全部匹配。退出 1 时查 `results` 中的 `mismatch` 和 `unresolved`。前者是网名关系与预期有差异，后者包括缺项、空网、位号歧义和同号多盘网络冲突。退出 2 表示读取输入或条件失败。报告保留每个指定脚的所有映射、输入文件和条件文件哈希。覆盖范围限已映射的焊盘和指定关系，继续用原理图同步检查、铜图与 DRC 查漏。

回归时，PCA10056 的 5 组匹配，J1.2 显示 4 个地盘。VESC 的 45 组中 `pull-down-L_B` 提出一处跨相参考复核，退出 1。Pixhawk 的五条网和独立性检查共 6 组匹配，装配选择另按三种组合检视。Board2 压缩包由本机资料库提供，11 组匹配。[射频原件复盘](../../../research/notes/pca10056-rf.md) · [功率级原件复盘](../../../research/notes/vesc-gate-loops.md) · [飞控装配路径](../../../research/notes/pixhawk-imu.md)

TIDA-010208 的 27 组端子覆盖分流、滤波、主功率管和预放。走线命令只读基线的 22 段线与 88 个局部载流孔。执行 `python -X utf8 -B -m unittest discover -s skills/jlc-eda-engineering-design/tests -p test_bms_evidence.py` 可复算 A–E 的关键几何量和取样路径。DRC 数字来自分析副本的实跑记录。[试摆与回读](../../../research/notes/bq76952-bms.md)

TIDA-050047 用历史板的原始并脚名。29 组端子匹配，几何命令对两条 CC 线报两处盘内直角，预期退出 1。运行 `python -X utf8 -B -m unittest discover -s skills/jlc-eda-engineering-design/tests -p test_pd_evidence.py` 复算九版路径、端点实宽和铜边距。比较 DRC 时先核同一对图元的距离变化，再看新增项。A 版沿用相同线段和地盘，净距从 0.1270 缩到 0.0794 mm。[落点与变宽位置](../../../research/notes/usb-c-pd.md)

PMP23380 和 PMP23392 各有 32、41 组端子。全板基线分别有 10、11 处直角和 6、12 处锐返，走线命令均预期退出 1。运行 `python -X utf8 -B -m unittest discover -s skills/jlc-eda-engineering-design/tests -p test_phase_evidence.py`，重放两板共十二版差异，按限定网段复核取样转角、孔边间距和两种检测增益。重铺后铜岛、参考层与 DRC 为保存读数。重开工程后用相同报告选项复查，并按实际孔表核总量。报告截断或图元顺序变化会影响逐项差异。[取样范围、读回与例外](../../../research/notes/multiphase.md)

BSR033A、BMC029A 原板分别有 18、26 组端子。几何命令读取原线，分别报三个直角、四个直角加一个锐角折返，预期均退出 1。执行 `python -X utf8 -B -m unittest discover -s skills/jlc-eda-engineering-design/tests -p test_flyback_evidence.py` 重放两板 A–H 的线段和移件。检查固定截面线长、孔内转角、取样路径及电气估算，依据保存的铜岛、最近点与 DRC 差异复核转换结果。[反激试改和记录范围](../../../research/notes/flyback.md)

TIPD120 原板 9 组端子，几何审查有 6 处直角，预期退出 1。DC105A 仅收录 68 个端子和 64 段选线，检查 20 组关系。执行 `python -X utf8 -B -m unittest discover -s skills/jlc-eda-engineering-design/tests -p test_adc_evidence.py` 重放 A–I 的线段与焊盘变化。F–I 铜几何相同，版本差异在丝印。铜连通和 DRC 用已存测量值复核。[量测方法与局限](../../../research/notes/adc-reference.md)

TIPD176 的 7 组关系采用 TI 的脚号。原板 29 段直线有 1 处 C2.1 盘内直角，预期退出 1。TIDA-01350 从分层图书签提取端子，与原理图和手册给出的 22 组关系核对。运行 `python -X utf8 -B -m unittest discover -s skills/jlc-eda-engineering-design/tests -p test_tia_evidence.py` 重放反接、跨库重映射、换盘面积变化、孔位、退铜、反馈线长、噪声增益和输出参考。孔盘检查选 26 个表面焊盘，另用 NC 表复核通孔。各版 DRC 和铜并集取自已保存的试改读数。[测量口径与试改](../../../research/notes/photodiode-tia.md)

音频两板分别核 50 和 45 组端子。几何命令均预期退出 1，分别保留 6 直角、6 锐角和 8 直角、1 锐角候选。Olimex 快照选取音频网，TI 输出需另看铺铜记录。执行 `python -X utf8 -B -m unittest discover -s skills/jlc-eda-engineering-design/tests -p test_audio_evidence.py`，复算 6 版时钟改线和 14 版输出布局。导出铜与 DRC 为归档测量，重跑需配套工程参数。[位号、版本和量测窗口](../../../research/notes/audio-class-d.md)

## 定位与处理

| 输出 | 在嘉立创EDA中复核 |
|---|---|
| right / acute | 按网名、原始层 ID、毫米坐标与图元 ID 高亮。叠上焊盘、覆铜与邻线，确认是真实连续折点后回退到上一条干净直段，重新起线。 |
| via_junction / branch | 查同网过孔铜盘内的转弯和 T / 星形分支。看实际连接层、端接、回流与支路长度。时钟、差分、反馈优先检查。 |
| unresolved_via_rules | 按孔 ID 和规则名回读起止层。原生孔层对待定时报告标记 partial，保留该处连续转角，依赖该孔串接的绕行比暂缺。 |
| land_context | 有表面几何的快照会给直角和锐角候选补上同网焊盘。margin_mm 是折点至盘边距离减去两侧较大半线宽，负数提示线端圆伸出焊盘。原候选仍需逐点处理。 |
| surface_review | 核对参与的元件盘数、带层对和孔径的过孔数、逐孔逐盘交叠。按坐标叠阻焊和锡膏，分别检查同网装配风险与异网冲突。 |
| off_axis / short_jog | 查偏离 45° 倍数的方向和短于自身线宽、两端都转向的线段。带状大电流铜、匹配结构和微小扇出须在真实铜宽下复核。 |
| detour / many_vias | 对照两端、通道与相邻参考层。试移阻容、旋转可动器件、改扇出或改层。比较同一接口的完整路径和其他被挤占的线。 |
| curves / unassigned / partial | 逐项核实弧线、无网图元、覆铜、焊盘及快照缺失的上下文。对照原生工程的网络高亮和 DRC。 |

按物理板层名定位，内部 ID 不能按层序直接换算。例如 Board2 的 ID 2 是底层，16 为 Inner2。坐标以工程记录原点为准，显示原点可能已移动。图元 ID 会随重画改变。

## 逐层复核过孔

原生日志的 `VIA.ruleName` 指向定义层对的规则，`viaType` 区分普通或缝合过孔，`unusedInnerLayers` 列出隐藏焊盘的层。空规则名按通孔筛查并排除隐藏层。非空规则名需要当前工程的规则映射，脚本将这些孔列入 `unresolved_via_rules`。原生元件的完整焊盘几何仍在客户端复核。[嘉立创EDA操作](easyeda-execution.md)

### 毫米快照的可选字段

1. 在 `metadata.physical_layers` 按顶面到底面列出实际铜层。写入 `span` 时，快照中所有 `layer_id` 和孔层号一律使用从 1 开始的物理序号。先在导出端完成原生 ID 到物理层的映射。
2. 每个孔的 `span` 用两个不同的序号，允许顺序颠倒。例如四层板的 `[1,2]`、`[2,3]` 和 `[1,4]`。省略时沿用旧快照的全层孔盘假设。HDI 板逐孔填全。层间省盘时再填 `pad_layers`，值为层对范围内有铜盘的层序号，缺省时按范围内各层有盘筛查。`used` 记录实际走线接入层，供分支和残桩复算。
3. 按板面坐标准备好元件盘形后，将 `metadata.terminal_geometry` 设为 `axis_aligned_mm`。每个 `terminals` 对象给出 `ref`、`pad`、`net`、表面 `layer_id`、中心 `at_mm`、`shape`、`size_mm`。圆盘 C 写两次直径，轴对齐矩形 R 写旋转后沿 X、Y 的实际宽和高。其余形状单独按原生铜图审查。
4. 给过孔写 `drill_mm` 和 `diameter_mm`，分别是孔径和铜盘外径。脚本对同时有 `span` 与 `drill_mm` 的孔检查表面交叠。内层埋孔也纳入 `checked_vias` 的层对筛查，只有露出相应外层的孔才进入该面求交。缺表面盘形时 `surface_review` 为 `null`。

以下例子可直接保存为 `board.json` 练习。第 1 层有两个与通孔相交的焊盘。第 2 层省去了该孔铜盘，转角继续报告为直角。

```json
{
  "schema_version": "1.0",
  "metadata": {"physical_layers": ["TOP","G1","G2","BOT"], "terminal_geometry": "axis_aligned_mm"},
  "terminals": [
    {"ref":"U1","pad":"E7","net":"A","layer_id":1,"at_mm":[0,0],"shape":"C","size_mm":[0.2,0.2]},
    {"ref":"U1","pad":"E8","net":"A","layer_id":1,"at_mm":[0.35,0],"shape":"C","size_mm":[0.2,0.2]}
  ],
  "vias": [{"id":"v1","net":"A","span":[1,4],"pad_layers":[1,4],"x_mm":0.15,"y_mm":0,"drill_mm":0.25,"diameter_mm":0.43}],
  "lines": [
    {"id":"t1","net":"A","layer_id":2,"start_mm":[0.15,0],"end_mm":[0.15,1],"width_mm":0.1},
    {"id":"t2","net":"A","layer_id":2,"start_mm":[0.15,0],"end_mm":[1,0],"width_mm":0.1}
  ]
}
```

`surface_review.drill_pad_pairs` 列出所有严格相交的孔盘对。孔心到盘中心的距离为 `offset_mm`。孔心到盘边的有符号距离在盘内为负，减去钻孔半径得到 `edge_gap_mm`。恰相切、钻偏公差、阻焊与锡膏需要另外检查。退出码仍由直角和锐角候选决定。把下面的命令用于实板快照，可复算 104 个孔、136 个元件焊盘和 40 对交叠。[CKAA 三组生产图复查](../../../research/notes/ckaa-hdi.md)

```powershell
$report = python -X utf8 -B skills/jlc-eda-engineering-design/scripts/audit_routes.py research/notes/measurements/ckaa-hdi.json | ConvertFrom-Json
$report.surface_review.drill_pad_pairs | Format-Table via, pad, layer, via_net, pad_net, offset_mm, center_in_pad
```

## 直角和绕行的试改顺序

1. 定位候选所在层，叠加真实孔盘、铜宽和邻网。盘内汇接要记录连接脚和覆盖范围。普通直角先看两侧直段长度，极短碎段可试用相邻主干的延长线求交。长直角在两侧留足退距后试斜切或相切弧。退距由局部净空决定。
2. 固定选段两端、宽度与图层，记录改前后的转向、短折、异网边距和全网长度。检查相邻并行线、差分间距、孔盘与重铺铜后的净空。若局部清理只省一点长度而整束仍绕，回到器件朝向与过孔排。绕行比接近 1 的长线优先试移可动端点。
3. 需要比较时延时，按源焊盘到指定负载列出直线、圆弧、串联器件、独立过孔、通孔焊盘换层、各层参考和分叉位置。给测试点、端接、排针等支路单列长度。按项目层叠估算时延，在编辑器里交叉复核。

可用 B02、B15 练习局部试改，B13 练习移动端点，B19 练习找通孔焊盘换层。[两处试改图](../../../research/notes/figures/atlas-corners.png) · [原始读数和候选坐标](../../../research/notes/measurements/turns.csv)

### 从短碎段定位主线

`short_jog` 的 `neighbor_ids` 给出两侧线段。沿路径方向计算两段主线的转向量 `outer_turn_deg`，按当前角度容差解释。

- 接近 0° 时检查横向错位。固定局部两端、层和线宽，分别从两侧延伸至下一条斜线，比较到邻线、孔盘和焊盘的实际边距。
- 接近 90° 时检查两次 45° 转弯之间的斜切长度和铜拐角。大于 90° 时优先排查连续折返。查看实际宽度、差分间距与调长依据后决定是否重新起线。
- 值为 `null` 表示至少一处转弯落在同网过孔盘内。按实际接入层复核。焊盘内的碎折仍需叠加焊盘确认。

[BeagleBone Black 试改](../../../research/notes/beaglebone-ddr.md)可直接复算。运行 `python -X utf8 -B skills/jlc-eda-engineering-design/scripts/audit_routes.py research/notes/measurements/beaglebone-ddr-routes.json`，三处同向碎折分别落在 D1、D2 和 D15。审查器保留 `short_jog` 的人工复核级别，退出码仍按单点直角和锐角候选计算。

嘉立创EDA原生 Board2 的 12 处短段有 10 处为两侧主线转向 90° 的短斜切，另 2 处为 5V 和 M1_SHUNT_A 上的同向错位。例子是 Inner2 的 `$3N945`，坐标 (5.6388, 24.3840) mm，宽 1.016 mm，斜段长 0.574736 mm。先叠出实际铜宽，再核相邻相线间距、窄颈和载流截面。结合 D2 的 BGA 例子，宽电流通道和细线错位各用自己的复查方法。[原生板复算命令](../../../research/notes/board-studies.md)

## 计算边界

- 原生日志按 DOCHEAD 选 PCB 文档，保留同类型同 ID 的最高 ticket，同票按较小 client 选择。处理删除记录。PCB 的坐标用 mil × 0.0254 转成 mm。毫米快照直接读坐标。用板框宽高做单位检查。
- 只计算有网名的铜层直线中心线。同一网、同一层、相同坐标的两个端点，用两条向外向量夹角的补角表示转向，直行为 0°，普通斜切为 45°。角度容差取规则的 0.1°。几何接近的端点保留原始间隙。
- 同层三个及以上线端汇合，或一条线端落在另一条线内部时，列为分支。孔内转角要求同网、有盘层且落在孔盘半径内。跨层分接另按源脚到各负载的共用路径核对。两个线段内部交叉、异形焊盘、实际孔跨、泪滴、铜皮连通、弧线切向与异网间距在编辑器中复核。[双负载路径与变宽处试改](../../../research/notes/gp-evm-ddr.md)
- 绕行比适用于有两条 PAD_NET 记录、无该网弧线或额外铜区、能串成一条单链的网络。过孔铜盘仅在恰好收纳两个不同层的唯一线端时用于串接。余下两端用坐标差的绝对值 a、b 计算空场基线 `max(a,b) + (√2 − 1) × min(a,b)`。绕行比为全部直线长度除以该基线。孔内长度、阻挡物和时间补偿另计。两端为线端，实际焊盘中心可能偏移。
- `review_detour_ratio` 为 1.5，`review_vias` 为 3，`short_jog_widths` 为 1，均为项目试用值。两焊盘网的过孔筛选独立执行。多端网从真实分叉点分支测量，差分线路逐段比对层、法向间距、宽度、参考网、换层和时延。当前工具对焊盘数与路径关系缺失的网络省略绕行比。
- 规则脚本 `validate_rules.py` 负责 YAML 字段校验。走线工具筛查 RTR-ANGLE-001、RTR-DIRECT-001，以及有表面几何快照时的 RTR-VIAPAD-001 交叠候选。验收还要看电气、回流、工艺与装配各项证据。

## 差分对分段复量

先用 `audit_pins.py` 核对插向表和元件两侧裸板网。用 [audit_pairs.py](../scripts/audit_pairs.py) 在同一方向、物理含义相同的检查点计算累计 P−N，打开 [TIDA-00891 示例](../../../research/notes/measurements/tida-00891-usb3.json) 中的 `pair_checks` 查看九组定义。

```powershell
$pairs = 'skills/jlc-eda-engineering-design/scripts/audit_pairs.py'
python -X utf8 -B $pairs 'research/notes/measurements/tida-00891-usb3.json'
python -X utf8 -B $pairs 'board.epcb2' --checks 'my-pairs.json'
```

`--checks` 可配单板 ZIP、原生 PCB 或毫米快照。快照可直接内嵌以下字段，坐标按实际图元填写。

```json
{"pair_checks":[{"id":"RX1","stations":["launch","break","port"],
"P":{"net":"RX_P","nodes":[[1,1,1],[1,3,1],[1,5,1]]},
"N":{"net":"RX_N","nodes":[[1,1,1.254],[1,3,1.254],[1,5,1.254]]}}]}
```

- 每臂一张裸板网。每点为 [层号, x_mm, y_mm]，使用走线实际端点，原生层号按记录值，mil 坐标乘 0.0254 后保留精度。穿电容分两组，保留同一物理臂和方向，按装配合并。检查点要落在分段后的端点，分接、换层需显式分段，孔心与两层线端重合。
- `cumulative_mm` 给出主路累计平面长度，`p_minus_n_mm` 给出各站有符号差，`peak_station` 只在所列站点中取绝对值最大者。检查 `off_path_ids` 的支线归属和 `transitions` 的层对。遇到弧线、缺失孔跨层依据、断网、环或顺序错误时回编辑器核查。退出 2 为输入或图结构错误，0 为复量完成。
- 先在源板核实端点树与实际铜连通，特别检查线中交叉、通孔器件、焊盘内搭接和铺铜旁路。工具只按 LINE 端点与可识别过孔建树。中间区间的峰值需增设检查点。阻抗、孔长、回流和延时按叠层与工况单独审查。[实板反例与操作顺序](../../../research/notes/usb3-routing.md)

## AM335x 双颗 x8 的 A3 分段审查

取 v1.0 毫米快照，使用 `metadata.physical_layers` 的一基物理顺序和 `terminal_geometry: axis_aligned_mm`。按实装填 `metadata.topology` 为 `two_same_side_x8` 或 `two_mirrored_x8`。在 `paths` 中逐网给出 `net`、`net_class`（CK 或 ADDR_CTRL）、`source` 与 `tail_pad`（位号.焊盘）。核对所有组员与实际末端，包括空置电阻焊盘。每个接收器每网一个球，`--loads` 可按任意顺序输入两个位号。

```powershell
$taps = 'skills/jlc-eda-engineering-design/scripts/audit_ddr_taps.py'
python -X utf8 -B $taps research/notes/measurements/gp-evm-ddr-routes.json --loads U33 U34
python -X utf8 -B $taps research/notes/measurements/ddr-mirror.json --loads U34 U33
```

快照内两颗负载共用且含线段的网都要在 `paths` 中声明类别。复位等组外网可单列 `reset` 等类别，仅 CK 和 ADDR_CTRL 进入 A3 计算。检查 CK 时同时提供正负两极。快照本身漏掉整条网的情形需另与原理图核对。

退出 0 表示所列网的 A3 平面长度与跨度在限值内，1 表示有超长或跨度超限，2 表示输入或拓扑需查。先核 `nets` 的范围、负载顺序及分接层，再复查 `sections_mm`、`to_pad_mm` 和 `a3`。上面两个例子依次返回 1、0。[同面板 27 网](../../../research/notes/gp-evm-ddr.md) · [镜像试板 4 网](../../../research/notes/ddr-mirror.md)

只用于直线中心线树。在球心、孔中心、各分支和同层相交处预先拆段，使端点精确相接。核实各孔层对与接入层。程序以同网端点建图，以主干公共前缀求分接，过孔仅连接层，平面长度计零。弧线、偏心入盘、区块铜、悬空支线、共点双负载、未显式分段的搭接及装配识别交回原工程。手工复核其余分段限值、总线成员、参考铜和时序。

## 双层柔板的直线弯折带

从仓库根运行。第一条命令用于已有的嘉立创EDA工程，后三条可直接复核试板。[J 版输入与 A–J 测量](../../../research/notes/measurements/flex-bend.json) · [母本和量法](../../../research/notes/flex-bend.md)

```powershell
$scripts = 'skills/jlc-eda-engineering-design/scripts'
$coupon = 'research/notes/measurements/flex-bend.json'
python -X utf8 -B "$scripts/audit_flex.py" "board.epcb2"
python -X utf8 -B "$scripts/audit_flex.py" $coupon
python -X utf8 -B "$scripts/audit_pins.py" $coupon
python -X utf8 -B "$scripts/audit_routes.py" $coupon
```

- `.epcb2` 或单板 ZIP 输出 `inventory_only`，退出 1。按最新记录列出 PCB 文档内的补强层、材质、原始厚度、独立子路径数及空网名 LINE 候选。辅助层也可能有空网名。结合客户端显示、库内图元和加工图补齐边界。[操作与单位](easyeda-execution.md)
- 几何复核使用已配准的 v1 快照。填写两层物理顺序、`terminal_geometry: axis_aligned_mm`、实际直线、孔盘、矩形或圆形表贴盘。未分网段保留在 `lines` 或同结构的 `unnamed_copper`。同一坐标系内的 `flex.axis_mm` 两点定义中性弧段的中心轴。工具将轴延伸成无限长直带，分叉软排线须选取目标带，另查旁支与局部弧线。
- `inner_radius_mm` 取内表面半径，`angle_deg` 取 0 到 180° 之间的正转角，含 180°。`neutral_mm` 和两层 `copper_depth_mm` 的两个铜面深度均从内表面起算。给出 `thickness_mm`、`duty`（static 或 dynamic）、`cycles`、每侧余量 `margin_mm` 与每侧法向行程 `travel_each_way_mm`。非对称行程可改用行程中点与半跨度。动态还需单独校核曲率变化和寿命。
- `stiffeners`、`openings` 分别录入两面补强和开窗外接框列表，每项为 [xmin, ymin, xmax, ymax]。保留填写依据与图层。按实际横截面逐条填写 `crossings`，并行地线按根数重复。同网同层等宽共线的相接片段合并。检查方向、全段覆盖、计数与边界干涉，另核端点、线序、分支和真实铺铜。
- 退出 2 表示输入错误，1 表示有复核项，0 表示所给几何未触发筛查项。`edge_margin_mm` 为物体最近边到展开带的有符号距离，零或负值需复核。补强、开窗外接框可能高估干涉。曲线、面铜、局部应力和材料疲劳需另取证。

## 每次迭代保留一行复盘

| 版本与哈希 | 起止脚及网络 | 初始路径和问题坐标 | 已试方案 | 选用理由及复测 | 需再核实 |
|---|---|---|---|---|---|
| Case 1 → Board2 | SW4.1 至顶层过孔，KEY_1 | 8.586 mm，(35.8292, 7.5997) 直角 | 斜向出线 | 7.989 mm，局部直角消除 | 全网仍为 3.30 倍，回看底层 |
| [M4 与两份副本](../../../research/notes/measurements/vesc-gate-loops.json) | U3.40 至 V5773，M_L2 | 四段，水平碎折 0.040794 mm | A 固定孔，B 移孔 0.0254 mm | A 新增间距项，B 线到 U3.41 为 0.191701 mm，重铺无新增项 | L4 至 V_SUPPLY 余 0.225406 mm，原有 31 项板边错误待核 |

遇到误报保留最小可公开坐标样例，先复现再修规则，保留原工程回归。案例图、输入版本和执行命令见 [四组读图记录](../../../research/notes/board-studies.md)。
