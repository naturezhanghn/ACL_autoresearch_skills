# run-autoresearch-paper

入口文件是 [`SKILL.md`](SKILL.md)。它支持完整 idea、粗略 idea 和主题输入，并要求真实数据、数学推导、公式—代码—实验验证、ACL 正文和至少 12 页 claim-linked 附录。

## 运行前

1. 阅读 `SKILL.md` 和相关阶段 reference。
2. 为主题或粗 idea 准备 IdeaScientist checkout，参考 `references/ideascientist-integration.md`。
3. 为每个远程 API 或本地 checkpoint 配置运行时 endpoint，禁止把凭据写入文件。
4. 先通过 idea/data/math gate，再启动大规模训练。

## 最终检查

```bash
python3 scripts/check_appendix.py check \
  --map <idea-dir>/logs/appendix_map.json \
  --claim-map <idea-dir>/logs/claim_map.yaml \
  --root <idea-dir> \
  --pdf <idea-dir>/paper/main.pdf \
  --output <idea-dir>/logs/appendix_gate.json
python3 scripts/check_acl_quality.py \
  --idea-dir <idea-dir> \
  --output <idea-dir>/logs/acl_quality_gate.json
```

任一严格门禁失败时保留 `BLOCKED` 或 `REVISE`，不得把结构完整误报为 ACL 录用水平。
