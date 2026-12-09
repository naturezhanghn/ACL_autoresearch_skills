# Concept Figure Workflow

1. Check the current method, equations, claims, and caption. Every module and arrow must correspond to a real mechanism. Evaluation labels never enter the inference path; training, validation, test, and diagnostic branches stay separate.
2. Use the reference images in `assets/style/` or a new user reference for visual language only. Generate separate teaser (problem/evidence contrast) and framework (computation/information flow) figures; a system schematic uses the framework branch.
3. Save the JSON under `figures/source/<revision>/`. The top-level `teaser` / `framework` object contains `reference`, `prompt`, and `size`. Resolve relative references against the spec file and keep released specs portable by using relative paths. The prompt must specify labels, connections, symbols, sources, forbidden readings, and print width.
4. Call `scripts/render_concept.py --spec <spec.json> --kind framework --config <private-config.txt> --output <new.png>`. Set `model` in the spec or pass `--model` when the endpoint needs a different image-model identifier; `size` defaults to `1536x1024`. The config contains the compatible endpoint URL and key and must stay out of version control. The script refuses to overwrite and reports only error type/status. It writes generation metadata.
5. Inspect the image and check every label, symbol, number, arrow, gold boundary, color meaning, and small type size. Use a new candidate on failure. If two redraws do not improve the same problem, simplify the layout or switch to a deterministic vector implementation instead of consuming the endpoint indefinitely.
6. Judge readability at the actual column width, not the canvas size. Raster output should be at least 300 dpi; labels should be 9-11 pt. A raster wrapped in PDF must be labeled as a raster wrapper, not native vector.

For a composite teaser with measured results, render the statistical panel separately from real data; the image model handles only the mechanism/illustration region. Never ask an image model to redraw a numeric curve. A style reference is not a reusable scientific result or a licensed asset library.

For a diagram specified as stages, boundaries and arrows, render the vector specification directly with `scripts/render_schematic.py`. See [schema and example commands](cluster-inference-and-macros.md).

Generation succeeds after the returned file decodes as a complete PNG at the requested dimensions and the image and its metadata are published together. Visual and scientific review follows publication of the candidate.
