# Bundled ACL template provenance

- Upstream project: `https://github.com/acl-org/acl-style-files`
- Upstream commit recorded in the archive: `d5adc823ff0f80f98c80405ca0ab66c68e684409`
- Source archive: `acl-style-files-master.zip`
- Source archive SHA-256: `bead1eec1aa2c4de8596ddcdd5ac22917f38b2c8441b853ff13015c0b0b8b92e`
- Archive size: 36,949 bytes
- Archive entries: 15 (10 files and 5 directories)

The full archive is preserved as `acl-style-files-master.zip` and extracted into `acl-style-files-master/`. The local copy of
`tests/regression/run_tests.py` adds explicit UTF-8 decoding with replacement for subprocess output.
The other nine files, including the ACL style and bibliography style, match the archive byte for byte.

The bundled files are the official ACL LaTeX style materials:

- `acl.sty`
- `acl_natbib.bst`
- `acl_latex.tex`
- `acl_lualatex.tex`
- `anthology.bib.txt`
- `custom.bib`
- `formatting.md`
- upstream `README.md`
- regression test and workflow files

Do not edit the bundled style files for an individual paper. Copy the template
into the paper directory with `scripts/setup_acl_template.py` and edit the
paper entry point instead. Recheck the live ACL/ARR call for papers before
submission.
