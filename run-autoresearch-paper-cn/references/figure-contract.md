# 图表契约

规划或绘制任何论文图前阅读。借鉴 `schematic-figure` 的规划纪律和 Best-Paper-Writing-Skill 的 figure plan，但不把它们设为硬依赖。

## 1. Brief、Facts、Spec

每张主图先写：

```text
docs/figure/brief.md
docs/figure/facts.md
docs/figure/spec.md
```

- `brief.md`：读者必须带走的一句话、读者、论文 claim、宽度、不能暗示什么。
- `facts.md`：每个对象、计数、方向、连接、标签和来源。
- `spec.md`：panels、components、relations、color roles、negative constraints。

机制事实未写清前不要画。未知机制画虚线或 placeholder，不用看似完整的框补上。

## 2. 每张图一个 claim

每张图只有一个主 claim，caption 第一句写出。

```yaml
figures:
  - id: fig1
    claim: "Prior methods fail under X; our mechanism removes the failure."
    type: diagnosis
    place: "page 1, full width"
    status: draw-now
    panels: ["prior failure", "our mechanism", "headline result"]
    materials: ["real prior output", "mechanism spec", "run_017 metric"]
    caption_takeaway: "..."
    source: "runs/run_017/metrics.json"
```

检查：

```bash
python3 scripts/check_figure_spec.py check \
  --spec docs/figure/spec.yaml --root . \
  --output logs/figure_gate.json
```

## 3. 图类型

| 类型 | 职责 |
| --- | --- |
| `figure1` | 论文视觉论点；可用 diagnosis/contrast/showcase/concept/plot/system |
| `method-overview` | 机制和数据流；盒子和方法小节/公式一致 |
| `results` | 主比较，共享坐标和不确定性 |
| `qualitative` | 同类示例，同 crop 和渲染 |
| `plot` | scaling、效率、敏感性或测量关系 |
| `concept` | 理解细节前必须懂的机制或现象 |
| `diagnosis` | 前人失败、原因、我们的修复和结果 |
| `showcase` | 能力或输出 gallery |
| `system` | task、data、model、outputs |
| `resource` | 数据规模和多样性 |
| `ablation` | 机制移除结果 |

## 4. 按贡献选择 Figure 1

- failure/diagnosis：前人失败 → 原因 → 修复 → 结果；
- cost/efficiency：旧机制 vs 新机制，成本写在图上；
- capability gap：真实输入/输出展示新能力；
- insight：消失的 pipeline 或假设；
- scaling/analysis：主曲线或测量现象；
- resource：gallery + 一个规模数字；
- theory/mechanism：概念 panel + 证据。

Figure 1 必须脱离论文也能理解。Panel 上写方法名，给一个视觉对比。

## 5. Method Overview

- 数据流左到右或上到下；
- 有真实输入/输出时使用；
- 模块名和符号与公式/正文一致；
- 复用/冻结部分灰色，新机制用 accent；
- 画 delta，不画通用 pipeline；
- 无无标签箭头。

## 6. 结果图

- 同方法、同顺序、同颜色、同 crop、同坐标和 metric definition；
- ours 视觉突出但不操纵；
- 有不确定性时报告；
- 没有保存数值不画曲线或 result map；
- 无结果数据时保持 `placeholder`，caption 写清计划。

## 7. 颜色与字体

- 一个实体/角色一个颜色，跨所有图一致；
- 背景用灰色，主角/结果用高饱和 accent；
- 文字水平、print-legible；
- 图和 plot 用 PDF/SVG 矢量；
- 标签命名对象，解释放 caption。

## 8. 3D 与外部渲染器

只有几何本身是 claim，或 hero object 需要空间形态时才用 3D。逻辑、算法和 plot 保持平面。

`schematic-figure` 是可选的外部 vector/Blender renderer。它的规划流程可借鉴：

```text
brief → spec/facts → concept → draw → gate → faithfulness check
```

不要把 Node/Chromium/Blender 变成 ACL skill 的硬依赖。可用时处理复杂 schematic；不用时输出 SVG/PDF 或精确 placeholder。

## 9. Placeholder 契约

Placeholder 不是空白承诺，必须写：

- 精确图尺寸和位置；
- planned panels；
- claim 和 caption takeaway；
- material needed；
- 预期 run ID 或 data source。

绝不用编造的结果图、曲线、柱或数字填充 placeholder。

## 10. 最终图门

- 每个主 claim 有 table 或 figure；
- 每张图一个 claim 和 caption takeaway；
- 图表数字使用同一 run；
- 方法标签与论文一致；
- 颜色和符号一致；
- 结果图有真实数据；
- placeholder 列在 `report.md`；
- `check_figure_spec.py` 无 `BLOCKED`。
