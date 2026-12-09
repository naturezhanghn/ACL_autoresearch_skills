# Before / after evidence

| Area | Before | After |
|---|---|---|
| Collection validation | `compileall` followed by validator was red because `_review/` and `__pycache__` were treated as distribution files | Default validator ignores review/archive/cache artifacts; `--require-clean` keeps the release check; compile + validate exit 0 |
| PDF boundaries | Four paper entry points had separate historical rules; smoke/single could differ | All four use `pdf_layout.inspect_pdf`; the 6-page fixture reports 6/4/5/6 consistently |
| Appendix detection | A References title beginning `A reader-context...` was a known false-positive class | Line-anchored, case-sensitive detector returns `appendix_start_page=None` for the fixture |
| Page targets | smoke/single defaulted to 8 and could not select a short target | All four entry points accept `--paper-type long|short`; short fixture targets 4 |
| Draft checks | Historical single-file `main.tex` could bypass abstract/introduction rules | `main.tex` and `intro.tex` with identical text produce identical warnings |
| Graphics | Extensionless `\includegraphics` and `\graphicspath` were fragile | `fig1.pdf` found through `\graphicspath{{figs/}}` |
| Dependencies | One undifferentiated requirements file | Core and optional lists separated; missing optional packages have explicit fallbacks/skips |
| Scale review | Scientific gate was the only scale view | Advisory `check_experiment_scale.py` reports WARNs; `--strict` promotes them; evidence-bound scientific gate remains blocking |
| Thresholds | Body/evidence/review numbers were scattered | Root `gates.yaml`; shared `body_page_target`/`gate_value` loader with standalone defaults |
| Data acquisition | Protocol-only guidance for single-file public releases | `acquire_snapshot.py` freezes bytes, licence, revision and SHA-256 |
| Test discovery | Writing/refinement commands pointed at absent directories | Both test directories exist and pass |
| README method image | Original generated architecture image | Redrawn with the supplied image endpoint, existing spec and style reference |

The final command-level evidence is in [verification.log](verification.log).
