# 从任务定位到执行入口

README 用于选择技能。本页把各技能展开到可执行步骤。表中的脚本位于该技能的 scripts 目录，参数和子命令可用 `python3 -B <脚本路径> --help` 查看。

## 总控的研究阶段

| 分支 | 上一步留下的输入 | 执行入口及决定 | 产物与下一步 |
|---|---|---|---|
| 立项与恢复 | idea、已有研究目录或上次回执 | init_idea_run 初始化；acl_orchestrator 选阶段，run_state 恢复进度，stage_gate 核对阶段证据 | 当前阶段及待补证据 → 下一次行动 |
| 选题与筛选 | 主题、候选想法或历史方案 | ideascientist_bridge 按需扩展主题；对比相近工作、数据可得性和可证伪实验，用 check_idea_report 核对评议 | 接受的 idea → 数据与实验设计；失败项回到选题 |
| 数据准备 | 研究对象、来源与 split 单位 | 已有数据做许可、去重与泄漏检查；需要新采集时转数据专用分支 | 数据卡、split 清单与 pilot 样本 → 实验合同 |
| 形式化 | 方法假设、公式与实现 | check_derivation 核对推导合同，math_check 做定义域、边界、数值等适用检查，check_math_verification 核对文字报告 | 推导、实现与实验的对应关系 → Method 和实验设计 |
| 实验定义 | 问题、数据、指标与预算 | experiment_contract 校验合同；experiment_integrity 核验 gold 来源、结果文件与评估接线 | 可运行 pilot；发现泄漏或指标错误时返回数据或评估实现 |
| 调度与执行 | pilot、候选配置和设备状态 | gpu_status 取状态，gpu_plan 排任务，worktree_lab 隔离候选，metric_loop 按合同迭代 | 每次运行的配置、日志、预测与指标 → 分析 |
| 实验判读 | 多轮结果和参考配置 | evals_analyzer 定位停滞或失败模式，scientific_regression 比较候选与基线；结合消融、误差、切片判读 | 保留方案、重跑或收窄主张 → 图表与论文 |
| 证据归档 | 已核验的运行结果、方法与图计划 | check_figure_spec 核对图计划，check_claim_map 核对论文主张的证据路径；绘图技能生产实际图件 | 同一版表、图、证据映射 → 写作与精修 |
| 写作和整稿核验 | 草稿、证据映射与引用 | setup_acl_template 准备模板；check_draft_style 检查整稿措辞；check_citation_audit、check_appendix 检查引用与附录对应 | 修订与独立评审 → 制品验收 |
| 交付 | 已编译的正文、评审记录和清单 | check_acl_quality 检查研究制品；check_arr_readiness 给出项目的 ARR 就绪结论 | 指出修订项或交付唯一最终 PDF 和报告 |

### 贯穿阶段的运行支持

| 触发条件 | 支持功能 | 如何回到主流程 |
|---|---|---|
| 多会话、多候选或中断 | research_agenda 维护后续行动，watchdog 发现过期心跳，audit_snapshot 保存状态快照 | 恢复时读取阶段回执和实际产物 |
| 需要外部服务或有限预算 | provider_probe 检查运行能力，budget_guard 核对预算，token_ledger 记实际用量 | 能力或资源不足时调整运行计划 |
| 一次迭代结束 | record_stats 写入统计；共享的 contract_lib 供脚本读取与规范化合同 | 保留时间线用于下一轮或结项 |

## 四个专用分支的内部结构

| 分支 | 输入 → 操作 → 输出 | 细节与入口 |
|---|---|---|
| 采集 · 合同与选源 | 研究范围 → 来源、许可、发布范围与预算 → 采集合同 | [数据协议](../acl-data-collection/references/acl-dataset-protocol.md) |
| 采集 · 平台执行 | 采集合同 → 选模式与 Actor、小批验证 schema 和分页 → 原始快照及 run ID | [模式](../acl-data-collection/references/collection-patterns.md) · [Actor 索引](../acl-data-collection/references/apify/actor-index.md) · [执行细节](../acl-data-collection/references/apify/gotchas.md) |
| 采集 · 交付 | 快照 → 规范化、去重、划分、泄漏核验 → 数据卡和隔离记录交总控 | [采集步骤 5–7](../acl-data-collection/SKILL.md) |
| 绘图 · 概念 | 现象与真实对照 → teaser；方法与公式 → framework。render_concept 根据风格参考生成候选 → 视觉核验与图注 | [概念图风格](../acl-paper-figures/references/visual-style.md) |
| 绘图 · 分析与结果 | 数据行、预测或指标 → 按变量和比较问题选图 → render_data 接收已整理的表，输出矢量图及回执；定性分析按样本 ID 排列实例 | [六类图型与字段合同](../acl-paper-figures/references/data-plots.md) |
| 写作 · 接收与选路 | intake 表单或已有材料 → intake_to_brief 转换 → 确定贡献、叙述视角与证据强度 | [输入](../acl-paper-writing/references/intake-form.md) · [叙述路线](../acl-paper-writing/references/routing.md) · [主张校准](../acl-paper-writing/references/claim-calibration.md) |
| 写作 · 章节 | 证据映射 → 提纲，按需用 find_exemplars 检索范例 → 各章节与图注 | [摘要](../acl-paper-writing/references/abstract.md) · [引言](../acl-paper-writing/references/introduction.md) · [方法](../acl-paper-writing/references/method.md) · [实验](../acl-paper-writing/references/experiments.md) |
| 写作 · 检查与评测 | 草稿与实际图件 → check_draft、style_metrics、check_figures → 修正文稿和图文引用；维护写作技能时可运行 evals 中的任务评测 | [写作流程](../acl-paper-writing/SKILL.md) · [评测样例](../acl-paper-writing/evals/README.md) |
| 精修 · 分诊与对齐 | 审稿意见及当前稿 → 逐条核验、记录评分变化、绑定证据 → 待改主张和实验清单 | [分诊](../acl-paper-refinement/references/review-triage.md) · [评分记录](../acl-paper-refinement/references/review-score-evolution.md) · [证据账本](../acl-paper-refinement/references/evidence-ledger.md) · [实验对齐](../acl-paper-refinement/references/experiment-alignment.md) |
| 精修 · 领域判读 | 文化问答或选择性回答数据 → 应用领域规则，需要时执行 check_culture_qa_smoke → 有边界的结论 | [文化 QA](../acl-paper-refinement/references/domains/cultural-qa.md) · [选择性回答](../acl-paper-refinement/references/domains/selective-answering.md) |
| 精修 · 修改与打包 | 已核实的意见 → 重写、重新出图或替换；需要 3:1 裁切包装时使用 wrap_gptimage_figure → 编译后检查标签与页数，check_single_pdf 核验唯一 PDF | [章节修改](../acl-paper-refinement/references/rewrite-playbook.md) · [改图](../acl-paper-refinement/references/figures.md) · [打包](../acl-paper-refinement/references/gates-and-packaging.md) |

## 一条可追溯的交接路径

例如，审稿人要求按语言拆分结果。精修先将该意见关联到受影响的主张；总控确认预测记录包含语言、金标、模型版本和 split，再按相同分母计算各语言的指标与样本量。绘图接收这份表和区间定义，选择比较图或切片热图。写作更新图注与 Experiments，精修最后对照原表检查数字，并重新编译核对图件。任何一个切片缺少真实记录，都应在表和图注中说明覆盖范围。
