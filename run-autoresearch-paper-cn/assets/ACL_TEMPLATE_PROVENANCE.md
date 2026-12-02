# 内置 ACL 模板来源

- 上游项目：`https://github.com/acl-org/acl-style-files`
- 归档记录的上游 commit：`d5adc823ff0f80f98c80405ca0ab66c68e684409`
- 源归档：`acl-style-files-master.zip`
- 源归档 SHA-256：`bead1eec1aa2c4de8596ddcdd5ac22917f38b2c8441b853ff13015c0b0b8b92e`
- 归档大小：36,949 bytes
- 文件数：15

完整归档保留为 `acl-style-files-master.zip`，并原样解压到
`acl-style-files-master/`，未修改官方文件。

内置文件是官方 ACL LaTeX 样式材料：

- `acl.sty`
- `acl_natbib.bst`
- `acl_latex.tex`
- `acl_lualatex.tex`
- `anthology.bib.txt`
- `custom.bib`
- `formatting.md`
- 上游 `README.md`
- regression test 和 workflow 文件

不要为单篇论文修改内置样式文件。用 `scripts/setup_acl_template.py` 把模板复制到论文目录，
只修改论文入口文件。提交前重新核对当前 ACL/ARR call for papers。
