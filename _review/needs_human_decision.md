# Decisions kept explicit

These are not blockers for the V5 implementation, but they are decisions the
maintainer should review before publishing the repository:

- **Five public skills vs. the V4 three-skill layout.** The five names are
  retained because they are the published invocation surface and are required
  by the current README. Do not merge them without changing user-facing
  commands and installation units.
- **Concept-image branch.** `render_concept.py`, `wrap_gptimage_figure.py` and
  the style-reference PNGs are retained. They are optional and fail with a
  clear dependency message. Removing them would conflict with the request to
  keep the README introduction figure and teaser/framework style workflow.
- **Hard scientific evidence gate vs. advisory scale check.**
  `check_scientific_scale.py` remains the evidence-bound blocking handoff;
  `check_experiment_scale.py` is the default-advisory planning view and has an
  explicit `--strict` promotion. This avoids treating a planning matrix as
  measured evidence.
- **Optional dependency versions.** `requirements-optional.txt` lists only
  packages already used by the source: `pypdf`, `jsonschema`, `sympy`, and the
  optional OpenAI SDK. No new runtime dependency was introduced.
- **ARR boundary.** The repository reports readiness only. It does not upload,
  submit, or contact OpenReview/ARR. Keep this boundary unless the maintainer
  separately authorizes an external submission integration.
- **Model-generated figure review.** The refreshed README image was generated
  with the supplied endpoint and existing prompt; a human should inspect the
  final pixels at README display width before publishing if visual brand
  approval is required.
