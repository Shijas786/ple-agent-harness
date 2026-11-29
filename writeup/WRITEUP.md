<!-- DRAFT. Every [[...]] is a value that comes from a real dev run; nothing
     here is a result yet. Limit: 2,000 words. Cover: cover.png. -->

# ple-agent-harness: the agent that checks its own drawings

Commit: `[[40-character SHA]]` · Repository: https://github.com/Shijas786/ple-agent-harness (Project Links)

**In one line:** a licensed engineer never stamps a calculation nobody checked, so this harness does not let the
model hand in a deliverable until a second engineer, a fresh model conversation that never saw the first one's
reasoning, has checked the files on disk.

## Who this is for

The checking engineer at a small practice: the person who receives a calculation package at 5 pm and has to decide
whether the beam schedule, the cable sizes and the report agree with the drawings. PLE tasks are that job. The
harness is built around what that person does, in this order (Fig. 1).

## What the harness adds

![Fig. 1](fig1_architecture.png)

1. **Probe.** Before the first model call the harness lists the project files with sizes and the tools the
   container has. [[turns and minutes saved, from the probe-off run]]
2. **Method prompt.** Requirements ledger, feasibility before optimization, every number from a script, the task's
   own checks run on the delivered files.
3. **`view_image`.** Renders a PDF page or picture in the task container and shows it to the model, with dpi and
   crop to read a callout. Uses Gemini's image input; no provider-hosted tool is used.
4. **Blind checker.** The finished package goes to a fresh conversation with read-only tools that sees only the task,
   the files and the summary, recomputes key results from the inputs, and returns findings with evidence. Shared
   context means shared mistakes; a checker that never saw the builder's reading of the drawings cannot share them.
   [[findings per task, share that were real, points recovered, from the checker-off run]]
5. **Audit pass.** The builder treats the findings as claims, verifies them, fixes what holds, re-checks every
   deliverable against the task.
6. **Deadline stop.** A summary is forced three minutes before the limit.

The base is the kit's `custom-openai` sample (streaming, retries, compaction). The harness never identifies a task.

## Results on the 29 dev tasks

| Run | Model | Judge | Mean score | Cost (USD) | Hours |
|---|---|---|---|---|---|
| Full harness | [[model A]] | [[judge]] | [[ ]] | [[ ]] | [[ ]] |
| Full harness | [[model B]] | [[judge]] | [[ ]] | [[ ]] | [[ ]] |
| Reference `custom-openai` | [[model A]] | [[judge]] | [[ ]] | [[ ]] | [[ ]] |

Artifacts in the repository were produced by [[model]] through [[endpoint]], judged by [[judge model and setup]].

## Insight and failure analysis

Ablations, one switch off at a time, same model: [[table: probe / vision / guide / audit, score and delta]].

![Fig. 3](fig3_failures.png)

[[What cost points on each failing task, grouped by cause, with the two most instructive failures described.]]

## Engineering reasoning: one task, start to finish

[[Walk through one dev task: what the model read, which drawing it zoomed on, the ledger, the first infeasible
design, what the audit caught, and how a licensed engineer would have done the same step.]]

## Cross-model behaviour

[[Where the two models differ per discipline; which additions transfer and which do not.]]

## Efficiency and scaling

![Fig. 2](fig2_score_cost.png)

[[Score against cost and against time limit; where it plateaus; what the audit pass costs per task.]]

## What did not work

[[Dropped ideas, with the run that showed it.]]

## Reproduce

`README.md` gives the three commands (offline test, `kit check`, `eval/run.py`).
