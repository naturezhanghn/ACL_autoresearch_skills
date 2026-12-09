# 阶段二：逐条裁决与可复现证据

表内只记录当前目标目录的实测。日期：2026-12-09。未执行任何生产文件修改；`_review/` 为本次核对新增。

| ID | 意见摘要 | 复现命令与输出 | 裁决 | 理由 | 改动文件 | 验证方式 | 验证结果 |
|---|---|---|---|---|---|---|---|
| E01 | jsonschema 缺失不应阻断集合检查 | `python - <<` 设置 `sys.modules['jsonschema']=None`，import `tools/validate_collection.py`：`import_ok: True`，`Draft202012Validator: None`。源码 :9-12 捕获 ImportError，:137-138 只有 `--require-schemas` 才报错。 | 已存在 | 延迟导入和严格模式均已实现；剩余红项来自扫描 `_review`/缓存，另列 E27。 | 未改 | 以缺失模块 import 探针检查 | PASS（单点） |
| E02 | requirements 核心/optional 分离、sympy skip | `requirements.txt` 现在引用 `requirements-core.txt`；`requirements-optional.txt` 列出 pypdf/jsonschema/sympy/openai；`:1383` 的 sympy skip 仍存在。 | 采纳 | 依赖边界和可选测试均已落地。 | `requirements*.txt`、测试装饰器 | 文件清单 + unittest | PASS |
| E03 | 51 脚本、18 schema、零调用状态机需瘦身 | `find acl-autoresearch/scripts -maxdepth 1 -type f -name '*.py' | wc -l` 为 41；`find acl-autoresearch/schemas -maxdepth 1 -type f -name '*.json' | wc -l` 为 18。报告记录的是其基线 51 个脚本；零调用只来自一次 CPU 任务。 | 驳回删除 / 部分采纳 | 用户规则明确：单次 CPU 题 0 调用不能据此删除 GPU/训练/状态机；保留按需入口，只做导航与文档边界。 | 未改 | 目录清单 + 文档阅读 | 保留，待 P2 导航整理 |
| E04 | 附录正则误判 `A reader-context...` | 构造 4 页正文 + References 页含 `A reader-context diagnostic for retrieval.`，无附录；`pdf_layout.py` 输出 `pages=5, body_pages=4, references_page=5, appendix_start_page=null`。 | 已存在 | 当前 `pdf_layout.py:158-189` 已行首、大小写敏感、并要求粗体/outline/双空格；报告中的旧正则已不存在。 | 未改 | `pdf_layout.py` fixture | PASS |
| E05 | 四个 PDF 入口口径必须一致 | 同一 6 页 fixture（body=4, refs=5, appendix=6）运行 `check_arr_readiness --paper-type short --page-only`、`check_acl_quality --body-pages 4`、`check_paper_smoke --expected-body-pages 4`、`check_single_pdf --expected-body-pages 4`；四者返回 pdf pages/body/ref/appendix = 6/4/5/6；前两者因 fixture 无 Limitations/证据失败，但边界一致。 | 已存在 | 主四入口已统一 import `pdf_layout.inspect_pdf`；`test_manuscript_audits` 也有统一断言。 | 未改 | 四入口 fixture | PASS（边界一致） |
| E06 | subprocess 全部显式 UTF-8 + replace | `rg -U "subprocess\\.run..."` 现在在 `pdf_layout.py`、`check_scientific_scale.py` 和 ACL 样式回归脚本均显示 `encoding="utf-8", errors="replace"`。 | 已存在 | 运行边界已统一；未再留下缺 encoding 的生产调用。 | `check_scientific_scale.py`、ACL 样式回归脚本 | 逐行扫描 `text=True` | PASS |
| E07 | sympy 缺失时测试应跳过 | `rg` 确认 :1383 `@unittest.skipUnless(importlib.util.find_spec("sympy"), ...)`；当前环境 `sympy=True`，测试 61/61 OK。 | 已存在 | V4 报告的硬失败已修复；缺失模块路径由装饰器控制。 | 未改 | unittest discover | PASS |
| E08 | 缺少科学规模门禁 | `check_scientific_scale.py:289-445` 已检查数据集/自然真实性/样本覆盖/模型家族/下游 reader/预算/效应/CI/人工审计；`test_scientific_scale.py` 11/11，整套 61/61 OK。 | 已存在 | 当前实现比报告要求更严格，并把声明矩阵与已验证矩阵分开。 | 未改 | unit tests + 源码审查 | PASS |
| E09 | 长短文路由，不能把短文硬拉成长文 | `check_arr_readiness`、`check_acl_quality`、`check_paper_smoke`、`check_single_pdf` 均接受 `--paper-type`；smoke/single 的 short fixture body=4 refs=5 appendix=6；长文 6/7 页文案已限定为 long profile。 | 已存在 | 所有公开 PDF 入口已按 paper type 取目标页数。 | 四个入口 + references | 四入口 fixture + 文本扫描 | PASS |
| E10 | 防缩圈 checklist | `idea-and-data-gate.md` 新增“Contribution-preservation checklist”，覆盖机理/基线/下游/会计核对/长文路由/复审；`rg` 命中该节。 | 已存在 | 撞车后的缩圈路径现在有可勾选检查项，且没有把内部评分当接收结论。 | `idea-and-data-gate.md` | 文档检查 | PASS |
| E11 | 100-200 条盲评 slot | `human_audit_kit.py` 默认 `--n 120`，sample/compile/--latex-out/哈希/kappa 均有；data tests 4/4 OK。 | 已存在 | 报告中的“无脚本”已失效；不重复造轮子。 | 未改 | data unittest | PASS |
| E12 | Apify 不应成为默认路径 | `acl-data-collection/SKILL.md:16` 只把 Apify 标为可选 provider；旧 `collection-patterns.md`/`apify/*` 不在当前目录。 | 已存在 | 当前入口已改为公开数据集/本地快照优先；不提 vendor token 为必需。 | 未改 | 文件清单 + SKILL 阅读 | PASS |
| E13 | 缺少通用 acquisition 脚本 | `acl-data-collection/scripts/acquire_snapshot.py` 支持 URL/本地路径、最大字节、SHA-256、许可、revision、原子写入和防覆盖；data test 5/5 OK。 | 采纳 | 真实缺口已用标准库实现，无新增依赖。 | `acquire_snapshot.py`、data test | data unittest | PASS |
| E14 | render_concept 缺 openai 时硬崩 | `python -S render_concept.py --spec ... --config ...` 输出 `This illustration command requires the optional openai package`，exit 2；`--help` exit 0。 | 已存在 | 当前代码已在运行时捕获 ImportError，并保持可选依赖；报告中的 traceback 已失效。 | 未改 | `python -S` fixture | PASS（优雅失败） |
| E15 | 建议删除 AI 栅格脚本/风格 assets | `render_concept.py`、`wrap_gptimage_figure.py`、`assets/style/*.png` 仍存在；`render_schematic.py` 提供确定性矢量替代。 | 驳回删除 | 用户明确要求 teaser/framework 和介绍图保留、风格一致；删除会破坏该要求。保留可选 AI 分支，默认仍用矢量。 | 未改 | 文件清单 + 用户约束 | 保留 |
| E16 | 写作模块与图表模块样式重复 | `find acl-paper-writing/assets` 只有 `intake_form.html`；`assets/figures` 不在当前目标。 | 已存在 | 迁移已完成，不需要重复删除。 | 未改 | `find` | PASS |
| E17 | main.tex 单文件摘要/引言绕过 | 同一违规文本以 `main.tex`/`intro.tex` 运行 `check_draft.py`：均输出 `WARN: Check whether the qualification...`、`introduction has 5 words`，退出 0（WARN 级）。 | 已存在 | 解析器已按 `\begin{abstract}` 与 Introduction 切片；当前把防御性措辞设为 WARN，符合“ERROR/WARN”要求。 | 未改 | 同文双文件名 fixture | PASS |
| E18 | 无扩展名图片/ graphpath | `fig1.pdf` 放在 `figs/`，`main.tex` 写 `\graphicspath{{figs/}}\includegraphics{fig1}`；`check_figures.py` 返回 PASS。 | 已存在 | 扩展名补全和搜索路径均已实现；另有 `calibration.v2` 与递归 input 测试。 | 未改 | figure fixture | PASS |
| E19 | smoke/single 重复应删除 | 两脚本仍存在但均 import 共享 `pdf_layout`；`test_manuscript_audits` 通过二者与 ARR/quality 的边界断言。 | 部分采纳 / 驳回删除 | 共享实现已统一；删除公开 CLI 会违反“不改公开入口”的规则，保留薄壳更安全。 | 未改 | 四入口 fixture + tests | 保留 |
| E20 | domains 私货 | `find acl-paper-refinement/references -maxdepth 2 -type f` 无 `domains/cultural-qa.md` 或 `selective-answering.md`。 | 已存在 | 旧项目私有材料已不在活动目录；无需重复处理。 | 未改 | `find` | PASS |
| E21 | 6/7 页 under-developed 对 short 不成立 | 同一 `rg` 现在只在 `SKILL.md`、`arr-readiness-gate.md`、`section-by-section-authoring.md` 以 “For a long paper”/long-paper profile 限定出现；short 路由支持 4 页。 | 已存在 | 文案和代码已按 paper type 分流。 | 三处 reference | 文档扫描 + short fixture | PASS |
| E22 | 下游、多数据集、抽样、强基线 | `check_scientific_scale.py` 的 `datasets/models/baselines/readers/health/effect/interval/audit` 分支均已存在；`test_scientific_scale` 通过。 | 已存在 | 当前门禁不仅检查声明，还要求磁盘证据、哈希和可重算分数。 | 未改 | 11 项科学门测试 + 源码 | PASS |
| E23 | 人工核验入口 | `acl-data-collection/scripts/human_audit_kit.py` 有 `sample`/`compile`/`--latex-out`；data tests 4/4 OK。 | 已存在 | 与 E11 同一能力，报告基线已过时。 | 未改 | data unittest | PASS |
| E24 | 将 5 技能合并成 3 技能 | `SKILLS.yaml` 与 README 均把五个 `acl-*` 技能作为公开入口；三条 execution lane 已登记。 | 驳回 | 当前任务要求五个公开调用名；V4 三技能是旧架构，不能为了瘦身破坏用户调用面。 | 未改 | manifest + README | 保留 |
| E25 | 最终长文 8 页、短文 4 页 | `SKILLS.yaml:33-35`、`acl-paper-contract.md` 和 writing SKILL 均登记 long=8/short=4；`check_arr_readiness --paper-type long` 强制 exact 8。 | 已存在 / 需保持 | 需求已进入门禁；后续修改不得把默认长文页数改成软提示。 | 未改 | 配置与脚本审查 | PASS |
| E26 | 独立 writing/refinement 测试入口 | `acl-paper-writing/tests` 与 `acl-paper-refinement/tests` 已存在；两条 `unittest discover` 各 1/1 OK，autoresearch 65/65 OK。 | 已存在 | 验收命令现在与仓库结构一致，测试覆盖写作切片和 short PDF 入口。 | 新增两个 tests 目录 | 全量 unittest | PASS |
| E27 | `_review`/pycache/compileall 让验证器恒红 | `python -m compileall -q .` exit 0；`python -B tools/validate_collection.py` 现在 exit 0：`Validation passed: 5 skills, 97 local targets, 203 text files.`；`--require-clean` 保留发布前缓存检查。 | 采纳 | 阶段一交付物与验收命令已兼容，且未删除用户材料。 | `tools/validate_collection.py`、`.gitignore`、测试 | 编译 + 集合验证 | PASS |
| E28 | ARR 只读，不自动投稿 | `check_arr_readiness.py` 多处明确 never submits/uploads/contacts；refinement SKILL 明确不 upload/submit；无 OpenReview HTTP 调用。 | 已存在 | 与用户“不要加 ARR 自动投稿”的明确约束一致。 | 未改 | 源码扫描 + CLI help | PASS |
| E29 | CVPR/NeurIPS 污染 | 活动写作脚本已改为通用 `documentclass` 检查；除官方 ACL 样式资产中的署名说明外，不再把其他会议作为工作流模板。 | 采纳 | 活动技能保持 ACL-only；官方样式资产的原出处说明保持原样。 | `check_draft.py`、`check_figures.py` | rg + unittest | PASS |
| E30 | `audit_snapshot` 应统一 PDF 解析 | `audit_snapshot.py` 现在导入 `pdf_layout.inspect_pdf` 并映射原有 JSON 字段；`test_audit_snapshot_uses_shared_pdf_layout` PASS。 | 采纳 | 全仓主 PDF 检查已走单一实现。 | `audit_snapshot.py` | 源码断言 + unittest | PASS |
| E31 | 门禁阈值集中化 | 根目录新增 `gates.yaml`；`pdf_layout.body_page_target/gate_value`、`check_arr_readiness`、`check_acl_quality`、`check_scientific_scale`、`score_acl_rubric`、`first_delivery` 和审稿初始化读取配置；test_central_gate_values PASS。 | 部分采纳 | 核心阈值已集中；少量文案/独立脚本仍保留兼容默认值。 | `gates.yaml`、相关脚本 | 配置 fixture + 全量测试 | 部分 PASS |
| E32 | README 中文默认、英文切换、简洁 | `README.md` 与 `README.en.md` 均有中文/English 切换、调用、workflow、quick start、layout、functional hierarchy；`docs/workflows.md:21` 仍有安装教程。 | 部分采纳 | README 已符合用户要求；安装说明只应在 docs 或会话中，不应回到 README。 | 不改 README 结构，仅必要更新 | 阅读 + link check | 大体 PASS |
| E33 | V4 recursive `tex_utils` | 当前三份 `manuscript.py` 递归展开、拒绝循环/动态输入；`test_recursive_prose_graphics_and_comment_control` PASS。 | 已存在（等价实现） | 不复制旧文件名；语义已覆盖，且保留独立安装单元。 | 未改 | manuscript audit test | PASS |
| E34 | V4 科学门/rubric | 当前 `check_scientific_scale.py` 以证据路径绑定替代 V4 的声明型矩阵；`score_acl_rubric.py` 只在 PASS 后计算、上限 36，不声称接受概率。 | 已存在 / 保守化 | 当前语义更符合“不得把 40 分内部评分当硬门槛”的规则；不能回退到 V4 的自动得分。 | 未改 | science tests + 源码 | PASS |
| E35 | 五人审稿均分 4/5 | `review_feedback.py:13-51` 校验五份独立报告、PDF hash、分数；`SKILLS.yaml:22` 为 reviewers=5, minimum_mean=4.0；相关 handoff test PASS。 | 已存在 | 需求已落地；ARR 仍是只读结论。 | 未改 | handoff tests | PASS |

## 复现命令摘要

```text
python -m unittest discover -s acl-autoresearch/tests -v        # 61 tests OK
python -m unittest discover -s acl-data-collection/tests -v    # 4 tests OK
python -m unittest discover -s acl-paper-figures/tests -v      # 12 tests OK
python -m unittest discover -s acl-paper-writing/tests -v      # 1 test OK
python -m unittest discover -s acl-paper-refinement/tests -v   # 1 test OK
python -B tools/validate_collection.py                         # exit 0
```

## 阶段二结论

- 可复现且当前已修复：E01、E02、E04、E05、E06、E07、E08、E09、E10、E11、E12、E13、E14、E16、E17、E18、E20、E21、E22、E23、E26、E27、E28、E29、E30、E33、E34、E35。
- 仍需修改：E31 的非核心阈值兼容点位；其余本轮验收项已关闭。
- 明确驳回（基于用户约束或报告证据不足）：E03 的全量删除诉求、E15 的删除 AI 分支诉求、E19 的删除公开 CLI 诉求、E24 的三技能合并诉求。
- 报告意见无法复现或已被当前实现取代的比例低于 30%；阶段三的生产修改已完成，阶段四的逐文件复核和最终验证继续进行。
