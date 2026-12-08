# Writing the ACL Method Section

The method section explains what the system or evaluation layer does, which inputs it uses, and why each operation addresses the paper's question. It is not a module catalogue.

## Shape

1. **Task definition and notation.** Define inputs, outputs, labels, and the unit of evaluation.
2. **Overview.** State the high-level mechanism and point to the framework figure.
3. **Components.** One subsection per component, each with the need, the operation, and the property it provides.
4. **Objective or decision rule.** Give the loss, estimator, threshold, or comparison rule that makes the method reproducible.
5. **Scope.** State assumptions or constraints that change interpretation.

## Writing Rules

- Introduce an equation before displaying it and explain its symbols after.
- Keep one canonical symbol for each object.
- Separate model input, training signal, reference label, and evaluation output.
- Explain why a component exists before naming its implementation.
- If the paper is an evaluation protocol, describe the measurement paths and denominators as the "method."
- Do not hide essential definitions in the appendix.

## ACL-Specific Checks

- The method section names the NLP task and the data unit.
- Prompts, labels, and scoring rules match the ACL artifact.
- The framework figure and method text use the same modules, arrows, and terms.
- Any LLM-as-judge or annotation step states its prompt, model, and validation.
- The method does not claim a causal mechanism that the experiments do not test.

## Framework Figure

The framework figure should show the real information flow: inputs, modules, outputs, evaluation signals, and any training/test boundary. Do not draw evaluation gold as an inference input. Cite the figure in the overview.
