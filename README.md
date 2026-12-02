# ACL AutoResearch Skills

`run-autoresearch-paper` 是一套以证据门禁驱动的 ACL 长文研究流程。它可以从完整 idea、粗略 idea 或只有主题开始，依次完成问题审查、相关工作、数据构建、数学形式化、方法、训练与实验、图表、论文写作、附录、引用审计和模拟审稿。

它不会把一篇语句通顺的草稿当作论文完成。每个数字、公式、图表和结论都必须回到保存的代码、数据、日志或文献证据。最终状态表示可以交给独立审计，不表示 ACL 已录用。

## 目录

```text
run-autoresearch-paper/
  SKILL.md                         入口和阶段编排
  references/                      详细合同、证据规则和写作规则
  scripts/                         可重复的门禁、审计和运行工具
  schemas/                         JSON/YAML 合同
  assets/                          ACL 模板和示例配置
```

## 输入方式

- **完整 idea**：提供一个包含 `idea.md` 或 `idea.txt` 的目录。流程仍会做相关工作、价值、数据、数学和可行性审查。
- **粗略 idea**：流程会保留研究意图，补全问题、缺口、机制、数据、指标、形式化和证伪实验。
- **只有主题**：流程可调用 IdeaScientist 生成 gap、跨领域机制、候选 idea 和对抗审查结果，再由本地 ACL 门禁选择唯一执行方向。

IdeaScientist 是候选生成器，不是新颖性证明器。候选必须重新经过至少六篇全文文献、最近工作碰撞检查、社区决策价值、数学形式化和最小证伪实验门禁。

## 最短运行路径

```bash
SKILL_ROOT=/path/to/ACL_autoresearch_skills/run-autoresearch-paper
IDEA_DIR=/path/to/my-idea

python3 "$SKILL_ROOT/scripts/init_idea_run.py" --idea-dir "$IDEA_DIR"
python3 "$SKILL_ROOT/scripts/setup_acl_template.py" --target "$IDEA_DIR/paper" --engine latex
```

随后按 [`run-autoresearch-paper/SKILL.md`](run-autoresearch-paper/SKILL.md) 的 Phase 0–6 执行。不要跳过 idea/data gate，也不要在测试集结果出来后倒推方法故事。

## 主题或粗 idea 的自动解析

准备一个配置文件，可参考 [`ideascientist-config.example.yaml`](run-autoresearch-paper/assets/ideascientist-config.example.yaml)，再运行：

```bash
python3 "$SKILL_ROOT/scripts/ideascientist_bridge.py" \
  --idea-dir "$IDEA_DIR" \
  --input "$IDEA_DIR/idea.md" \
  --config "$SKILL_ROOT/assets/ideascientist-config.example.yaml" \
  --repo /path/to/IdeaScientist
```

桥接结果位于 `IDEA_DIR/logs/idea_resolution/`。其中 `candidates.jsonl` 保留全部候选，`selected_candidate.json` 只有在候选结构完整时才会进入下一阶段。上游仓库使用 CC BY-NC 4.0 时，发布 artifact 前要重新检查许可和数据再分发条件。

## 质量硬门禁

最终交付至少需要：

- ACL 官方模板下 7–8 页正文，References 后至少 12 页实质附录
- 至少六篇带稳定标识和全文阅读记录的相关工作，且覆盖最近年份
- 与 ACL 主题匹配的非装饰性数学对象，包括假设、推导、反例或证伪条件
- 公式—代码—实验—正文/附录 claim 的完整映射
- 数据来源、许可、爬取/解析、结构化、去重、切分和泄漏审计
- 强基线、机制消融、决定性对照、不确定性和必要的多 seed 或滚动切分
- Teaser、框架图、结果图和表格都来自真实工件并通过视觉审计
- 逐条引用审计、至少两轮独立 mock review、匿名和 ARR 检查

最终检查：

```bash
python3 "$SKILL_ROOT/scripts/check_appendix.py" check \
  --map "$IDEA_DIR/logs/appendix_map.json" \
  --claim-map "$IDEA_DIR/logs/claim_map.yaml" \
  --root "$IDEA_DIR" \
  --pdf "$IDEA_DIR/paper/main.pdf" \
  --output "$IDEA_DIR/logs/appendix_gate.json"

python3 "$SKILL_ROOT/scripts/check_acl_quality.py" \
  --idea-dir "$IDEA_DIR" \
  --output "$IDEA_DIR/logs/acl_quality_gate.json"
```

任一硬门禁失败都保持 `BLOCKED` 或 `REVISE`，不会输出 `READY_FOR_SUPERVISOR_AUDIT`。

## 模型和 API

凭据只从运行时环境或本地配置读取，禁止写入 prompt、日志、论文或 Git。远程聊天、独立审稿、图像 API 和本地 embedding/reranker 的路由见 [`ideascientist-integration.md`](run-autoresearch-paper/references/ideascientist-integration.md)。本地权重必须先由 vLLM 或兼容服务暴露 endpoint，文件路径本身不是聊天 API。

## 运行模式

- `run`：从 idea/主题构建研究和论文，可运行数据与 GPU 实验。
- `audit`：只读检查已有论文、数据、结果、图表、引用和 artifact。
- `compare`：在冻结快照上比较多个已完成产物。
- `report`：根据快照和 gate receipt 生成审计报告。

## 测试

```bash
cd run-autoresearch-paper
python3 -m unittest discover -s tests -v
python3 -m py_compile scripts/*.py
```

测试通过只证明自动化工具可运行。论文是否达到 ACL 录用标准仍由真实证据、独立审稿和人工发布决定。
