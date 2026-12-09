# V4 到当前目标的差异定位

本文件对应阶段一，只记录差异与证据，不修改生产文件。输入来自：

- `_review/v4_ref/ACL_autoresearch_skills_v4/`
- `_review/eval_ref/ACL_autoresearch_skills评测/`
- 当前 `ACL_autoresearch_skills/`

## 1. 清点结果

```text
$ diff -rq --exclude=.git --exclude=_review --exclude=__pycache__ --exclude=*.pyc \
    _review/v4_ref/ACL_autoresearch_skills_v4 .
Only in .: acl-autoresearch
Only in v4: acl-core
Only in .: acl-data-collection
Only in v4: acl-figures
Only in .: acl-paper-figures
Only in .: acl-paper-refinement
Only in .: acl-paper-writing
Only in v4: acl-writing-refinement
Files ... README.md, SKILLS.yaml and requirements.txt differ
Only in v4: tests/test_v4_suite.py
```

这不是简单的目录缺失：当前目标把 V4 的三技能拆成用户已经确认的五技能调用面：

| V4 | 当前目标 | 说明 |
|---|---|---|
| `acl-core` | `acl-autoresearch` | 总控、科学门、ARR、实验运行与审计入口 |
| `acl-figures` | `acl-paper-figures` | teaser/framework、结果图、统计与导表 |
| `acl-writing-refinement` | `acl-paper-writing` + `acl-paper-refinement` | 写作与审稿修订拆成独立入口 |
| 无独立数据技能 | `acl-data-collection` | 增加数据快照、泄漏和盲评入口 |
| `tests/test_v4_suite.py` | `acl-autoresearch/tests/*` 等 | 当前回归覆盖已按模块拆分 |

因此，V4 的目录名和测试路径不能机械复制；V4 的价值在于行为和回归测试，而不是回到旧的三技能布局。

## 2. V4 已实现、当前目标也已有的能力

| 能力 | V4 位置 | 当前等价实现 | 当前验证 |
|---|---|---|---|
| 递归展开 `\input`/`\include` | `acl-writing-refinement/scripts/tex_utils.py` | `acl-paper-writing/scripts/manuscript.py`，并在 refinement/autoresearch 保持同内容副本 | `test_manuscript_audits.test_recursive_prose_graphics_and_comment_control` PASS |
| 单文件 `main.tex` 的摘要/引言切片 | V4 `check_draft.py` | `acl-paper-writing/scripts/check_draft.py:75-92` | 同一违规文本以 `main.tex`/`intro.tex` 运行均出现相同 WARN |
| 无扩展名图片与 `\graphicspath` | V4 `check_figures.py` | `acl-paper-writing/scripts/check_figures.py:41-62` | `fig1.pdf` + `\graphicspath{{figs/}}` 的 `fig1` fixture PASS |
| 统一 PDF 边界/末页检查 | V4 `pdf_layout.py` | 当前 `acl-autoresearch/scripts/pdf_layout.py`，refinement 副本字节一致 | 四入口 fixture 的 pages/body/ref/appendix 均为 6/4/5/6 |
| 附录行首匹配与误报修复 | V4 `pdf_layout.py` | 当前 `pdf_layout.py:158-189` | References 页含 `A reader-context...` 时 `appendix_start_page=null` |
| 两阶段 ARR 状态 | V4 `check_arr_readiness.py` | 当前 `check_arr_readiness.py`，有 page-only、first-delivery、existing-paper、review-triage | `test_manuscript_audits` 与 `test_manuscript_handoff` PASS |
| 人工盲评、RFC-4180、booktabs | V4 `human_audit_kit.py` | `acl-data-collection/scripts/human_audit_kit.py` | `acl-data-collection/tests` 4/4 OK |
| 科学规模与反造假 | V4 `check_scientific_scale.py` | 当前 `check_scientific_scale.py` 改为证据文件绑定，字段更严格 | `acl-autoresearch/tests/test_scientific_scale.py` 11/11 OK；总 61 tests OK |
| 36 分本地 rubric 天花板 | V4 `score_acl_rubric.py` | 当前 rubric 仅对通过科学门的项目计算，`total` 上限 36，且明确不是接受概率 | `test_verified_then_observably_stale` PASS |
| 五份独立审稿报告与 4/5 均值 | V4 审稿流程文档 | `review_feedback.py:13-51` + `SKILLS.yaml:22` + `test_manuscript_handoff` | 五份报告、PDF hash、分数不一致时失败 |

结论：V4 中与稿件正确性直接相关的 P0 修复，当前目标大体已经吸收；不能为了“有 V4”而重复复制旧实现。

## 3. V4 与当前目标的语义差异

### 3.1 科学门：当前目标比 V4 更严格

V4 的示例矩阵可以在无磁盘证据时以 `PASS` 方式用于演示；当前目标把“声明矩阵”和“已验证矩阵”分开：

- `check --spec MATRIX` 只给 `DECLARED_ONLY`，不把计划当证据；
- 只有 `--verify-dir PROJECT` 且数据集、模型健康、评分器、区间、人工审计等文件全部匹配时才是 `PASS`；
- `score_acl_rubric.py` 只有在科学门 `PASS` 后才给本地 rubric 分。

这是当前目标优于 V4 的地方，不能回退到“填 YAML 就能得分”。

### 3.2 当前目标仍有两类未完成项

1. **验收接口不完整**：任务要求的 `acl-paper-writing/tests`、`acl-paper-refinement/tests` 目录不存在；当前测试集中在 `acl-autoresearch/tests`、`acl-data-collection/tests`、`acl-paper-figures/tests`。
2. **阈值与文案仍散射**：`check_scientific_scale.py`、`check_arr_readiness.py`、`check_acl_quality.py`、smoke/single 以及多个 reference 仍有 8/4、2%、90%、2000、1%、2% 等阈值和长文措辞，缺少单一 `gates.yaml`，short 文案也未完全分流。

### 3.3 当前目标独有的缺口

| 缺口 | 证据 | 影响 |
|---|---|---|
| `audit_snapshot.py` 仍自写 PDF 边界/附录正则 | `audit_snapshot.py:65-123` | 与统一 `pdf_layout.py` 可能再次产生口径漂移 |
| `check_scientific_scale.py:242` 只有 `encoding`，没有 `errors="replace"` | 逐行扫描 `text=True` | 非 UTF-8 provider 输出仍可能解码失败 |
| 验证器扫描 `_review/` 和 `__pycache__` | `python -m compileall -q .` 后 `python -B tools/validate_collection.py` exit 1 | 阶段一交付物与验收命令互相冲突 |
| `requirements.txt` 未拆 core/optional | 当前只有单文件；`docs/workflows.md` 另行提到可选包 | 开箱安装边界不清，且与“不引入新依赖”规则不匹配 |
| `render_concept.py` 仍保留 AI 栅格分支 | `render_concept.py` 在缺 SDK 时已优雅退出，但 `assets/style/*` 仍存在 | 这是用户要求保留介绍图/风格的可选分支，不应按评测报告直接删除 |
| V4 的三技能目录不在当前目标 | `diff -rq` | 当前五技能是用户要求的公开调用面，不应回退 |

## 4. 不应从 V4 搬回的旧项

- 不把 `acl-core`、`acl-figures`、`acl-writing-refinement` 目录名覆盖到当前五技能。
- 不把 V4 的 `check --spec` 直接当证据通过；当前目标的 artifact-bound 验证更强。
- 不复制 V4 的 `__pycache__`、`.pyc` 或旧测试中的 Windows 绝对路径。
- 不按“单次 CPU 题 0 调用”删除 GPU/训练/状态机脚本；这些脚本按需启用并在文档中标注。
- 不删除 `render_concept.py`、`wrap_gptimage_figure.py` 或风格图片，因为用户要求 teaser/framework 和介绍图保留；只做依赖降级、文档边界和可选分支标记。

## 5. 阶段二之后的修改映射

待用户确认后，计划按以下顺序处理：

1. 修复 `_review`/缓存/compileall 与验证器的冲突；
2. 修复 `check_scientific_scale.py` 的 `errors="replace"` 和 `audit_snapshot.py` 的统一 PDF 调用；
3. 补 `check_paper_smoke.py`/`check_single_pdf.py` 的 paper-type 入口或明确 long-only 边界；
4. 新增 `requirements-core.txt` / `requirements-optional.txt` 或等价的清晰依赖清单；
5. 集中门禁阈值到单一配置，并让脚本读取；
6. 在 writing/refinement 增加可发现的测试入口，验证 acceptance 命令；
7. 逐文件清理长文硬编码、重复说明、旧流程残留和非 ACL 模板误读；
8. 以分层人工核验、review panel、页数/单 PDF 门禁和可复现证据完成端到端验收。

## 6. 当前未改动的证明

阶段一没有修改生产文件；`_review/` 是新增核对产物。基线提交为 `023e243 baseline before V5`，回滚快照为同级 `ACL_autoresearch_skills.bak.20261209_035530`。生产代码的修复需在用户确认 traceability 后进入阶段三。

## 7. 阶段三后的相位说明

上面第 3.2/3.3 节记录的是阶段一看到的初始缺口，不是当前最终状态。完成后的映射如下：

- `acl-paper-writing/tests`、`acl-paper-refinement/tests` 已补齐并通过 discover。
- `_review`/缓存冲突已由验证器排除规则和 `--require-clean` 处理。
- `audit_snapshot.py` 已改用统一 `pdf_layout.py`。
- 阈值和页数已集中到根 `gates.yaml`，脚本保留独立安装默认值。
- 短文入口已覆盖 ARR、quality、smoke 和 single-PDF 四个入口。
- 公开数据入口已增加 `acquire_snapshot.py`。
- 长文 6/7 页文案已限定为 long profile；短文目标为 4 页。
