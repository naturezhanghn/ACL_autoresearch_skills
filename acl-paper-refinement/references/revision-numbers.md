# Checking numerical claims in an existing manuscript

Use this check when a manuscript already has saved JSON results and a PDF. It traces selected phrases to exact result fields. Keep the original study checks if that project also has a registered experiment matrix. Never create a retrospective study receipt to fill a missing record.

## Work from the analysis to the page

1. Choose a claim that affects the abstract or conclusion. State the population, split, method, scoring rule, unit and denominator in the [evidence ledger](evidence-ledger.md). Recompute it from the original outputs if possible.
2. Find the field by following the evaluation code. Searching for a rounded number can select the wrong experiment. A menu baseline and a model may both round to 0.232. Two release policies may answer the same number of development questions.
3. Save the result and PDF digests before constructing the mapping. Retain a copy of the mapping with its digest. After a change inspect the diff against those records first. Updating a digest alone can conceal a newly introduced error.
4. Replace the numbers you intend to verify in a short literal passage with named fields. Include the method or comparison in the surrounding words. Map counts, denominators, signs and both endpoints of intervals separately. A hardcoded literal outside a field is only a text anchor.
5. Run [the checker](../scripts/check_revision_numbers.py) on the final PDF. Open the rendered page to verify the label, unit, direction, uncertainty and the nearby alternatives. Check tables, captions and other occurrences separately.

From the refinement skill directory with Python 3.10 or later and PyMuPDF installed, run

~~~bash
python scripts/check_revision_numbers.py --root "$PROJECT" --manifest review/numbers.json
~~~

The manifest, PDF and JSON files must sit inside the root. Use relative paths, regular files and no symlinks. The command reads them twice to detect changes. It prints JSON to standard output and leaves the inputs untouched. Exit status 0 means every selected phrase occurred exactly once on the specified page. Exit status 3 indicates a missing, repeated or invalid match, unreadable input or a changed digest. Check the unresolved IDs and inspect the PDF before editing the manuscript.

## Runnable example

This small fixture deliberately puts a count and a percentage in one sentence. Run it from the refinement skill directory. It creates all inputs in a temporary directory and checks the physical first page.

~~~python
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import pymupdf

with tempfile.TemporaryDirectory() as work:
    root = Path(work)
    (root / "results.json").write_bytes(b'{"test":{"released":80,"hits":61}}')
    with pymupdf.open() as doc:
        page = doc.new_page()
        page.insert_text((50, 75), "The gate matched 61 of 80 released answers (76.25%).")
        doc.save(root / "paper.pdf")

    def record(name):
        return {"path": name, "sha256": sha256((root / name).read_bytes()).hexdigest()}

    a, b = ["test", "hits"], ["test", "released"]
    manifest = {
        "pdf": record("paper.pdf"),
        "sources": {"gate": record("results.json")},
        "claims": [{
            "id": "heldout",
            "page": 1,
            "phrase": "The gate matched {hits} of {total} released answers ({rate}%).",
            "values": {
                "hits": {"source": "gate", "paths": [a]},
                "total": {"source": "gate", "paths": [b]},
                "rate": {"source": "gate", "paths": [a, b], "operation": "ratio",
                         "scale": 100, "places": 2}
            }
        }]
    }
    (root / "numbers.json").write_text(json.dumps(manifest), encoding="utf-8")
    result = subprocess.check_output([
        sys.executable, "scripts/check_revision_numbers.py", "--root", root,
        "--manifest", "numbers.json"
    ])
    assert json.loads(result)["selected_values"] == 3
~~~

## Field definitions

| Field | Meaning |
|---|---|
| page | Physical PDF page starting at 1, including front matter. Map a second occurrence on its own page. |
| phrase | Literal prose on that page with each named field used once. A name starts with a letter and can contain letters, digits and underscores. Include at least two words with eight letters in total. |
| source | Name of a file in the manifest's sources. Every listed file must be used. |
| paths | Array of paths within the selected JSON document. Each path uses string keys and zero-based integer array indices. A key printed as a number is still a string in an object. |
| operation | The default is value. Use length for the size of one array, sum for 2 to 12 terms, difference for the first minus the second or ratio for the first divided by the second. For reduction, supply the new value first and the positive baseline second. The result is one minus their ratio. |
| scale | 1 by default or 100 for percentages and percentage-point conversions. Keep the unit in the phrase. |
| places | 0 to 8 decimal places, default 0. The checker treats decimal tokens and rational strings as exact fractions, then rounds once with ties to even. |
| style | fixed by default. signed adds a plus sign for nonnegative results. grouped adds thousands separators. fraction uses the reduced rational form. words spells out integers from zero to twelve. |

JSON strings such as "69/4" support exact arithmetic. Booleans, duplicate keys, nonfinite numbers, invalid indices and zero denominators fail the check. Fields used in one operation must belong to the same source. For more complex computations, save the derived value together with the derivation in a separate reproducible analysis.

## Interpretation

LOCATED is a text-layer check for the selected fields. It cannot tell whether the chosen population or source is appropriate, whether the evidence is independent or whether the prose overstates it. It does not evaluate unseen claims or grant scientific, human or submission approval.

The reader removes isolated ACL review line numbers near the page margins, normalizes whitespace, ligatures, curly apostrophes and Unicode minus signs, and joins English words split at line endings. A hyphenated technical name at a line break or a multi-column table may extract in a different order. Use a shorter distinctive passage or record a visual check. Keep failures visible when PDF extraction cannot establish the link. Do not normalize away the sign or substitute a nearby value.
