"""Generate/check the maintained functional hierarchy and exact helper inventory."""
import argparse
import ast
from pathlib import Path
import yaml
ROOT=Path(__file__).resolve().parents[1]
GROUPS={
"acl-autoresearch": {
"研究状态与恢复": "acl_orchestrator init_idea_run run_state stage_gate research_agenda watchdog audit_snapshot",
"问题、数据与形式化": "check_idea_report ideascientist_bridge check_derivation check_math_verification math_check",
"实验与算力": "experiment_contract contract_lib experiment_integrity gpu_status gpu_plan metric_loop worktree_lab evals_analyzer scientific_regression",
"论文证据与就绪": "check_figure_spec check_claim_map check_citation_audit check_appendix check_acl_quality check_arr_readiness check_draft_style setup_acl_template",
"预算、接口和统计记录": "provider_probe budget_guard token_ledger record_stats"},
"acl-paper-figures": {
"统计与结果展示": "analyze_results render_data export_table",
"概念插图与端到端演示": "render_concept demo_figures"},
"acl-paper-writing": {
"材料、范例与写作检查": "intake_to_brief check_draft style_metrics check_figures"},
"acl-paper-refinement": {
"领域与交付检查": "check_paper_smoke check_single_pdf",
"兼容旧版图片封装": "wrap_gptimage_figure"},
"acl-data-collection": {}}

def render():
    entries=yaml.safe_load((ROOT/'SKILLS.yaml').read_text())['skills']
    lines=['# 功能层次与脚本索引','',
        '由 tools/build_function_map.py 生成；每个帮助脚本有唯一分支。统计/渲染归绘图技能，章节归写作，意见处理归精修，研究执行与gate归总控。','',
        '阶段输入、输出和返回路径见 [workflows.md](workflows.md)；取舍见 [integration.md](integration.md)。','']
    for e in entries:
        owner=e['name'];d=ROOT/owner;actual={p.stem for p in (d/'scripts').glob('*.py')};mapped=set()
        lines += ['## '+owner,'',f"入口：[SKILL.md](../{owner}/SKILL.md)；角色：{e['role']}；阶段：{e['stage']}。",'']
        for group,names in GROUPS[owner].items():
            lines += ['### '+group,'','| 实现 | 具体职责 |','|---|---|']
            for name in names.split():
                if name in mapped:raise ValueError('Duplicate script ownership: '+name)
                mapped.add(name);p=d/'scripts'/(name+'.py')
                doc=(ast.get_docstring(ast.parse(p.read_text()))or name).splitlines()[0].replace('|','/')
                lines.append(f'| [{name}](../{owner}/scripts/{name}.py) | {doc} |')
            lines.append('')
        if actual!=mapped:raise ValueError(f'Unmapped/missing helpers in {owner}: {actual^mapped}')
        if not actual:
            lines += ['采集合同 → 来源/Actor选择 → 小批schema与分页检查 → 全量快照 → 规范化/去重 → 划分与泄漏检查 → 数据卡。工具由已配置Apify环境提供，不内置商业采集流程。','']
        lines += ['### 按需参考分支','']
        for p in sorted((d/'references').rglob('*.md')):
            rel=p.relative_to(ROOT);label=str(p.relative_to(d/'references'))
            lines.append(f'- [{label}](../{rel})')
        schemas=sorted((d/'schemas').glob('*.json'))
        if schemas:
            lines += ['','### 机器可读协议','']
            for p in schemas:lines.append(f'- [{p.name}](../{p.relative_to(ROOT)})')
        lines.append('')
    return '\n'.join(lines)+'\n'

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',action='store_true');a=p.parse_args();target=ROOT/'docs/function-map.md';content=render()
    if a.check:
        if not target.exists()or target.read_text()!=content:raise SystemExit('Function map is stale; run tools/build_function_map.py')
        print('Function map covers every helper and reference branch.')
    else:target.write_text(content)
if __name__=='__main__':main()
