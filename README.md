# ple-agent-harness

An open-source agent harness for [Physical-Engineering's Last Exam](https://ple-bench.com) (PLE), entered in the
[Google Agent Harness competition on Kaggle](https://www.kaggle.com/competitions/physical-engineerings-last-exam).
It turns a project folder of drawings, schedules, specifications and code excerpts into graded engineering
deliverables, on any of the Google-sponsored models (`submission.yaml` declares `google-cloud/gemini-4-neon`).

It is built on the `custom-openai` reference harness from
[google-research/ple](https://github.com/google-research/ple) (Apache-2.0), whose model plumbing it keeps, and adds
five things that engineering work needs.

| Addition | What it does | Switch |
|---|---|---|
| Workspace probe | Before the first model call, lists the task's files with sizes and the programs and Python modules the container has, so the first turns go to the task. | `HARNESS_PROBE` |
| `view_image` | Renders a PDF page or picture inside the task container (PyMuPDF, pypdfium2, poppler or Ghostscript; Pillow) and shows it to the model, with `dpi` and a fractional `crop` to zoom on a drawing callout. Only the newest 8 pictures stay in context. | `HARNESS_VISION` |
| Engineering method | A system prompt that makes the model keep a requirements ledger, reach a feasible design before optimizing it, compute everything in scripts, and run the task's stated checks on the files as delivered. | `HARNESS_GUIDE` |
| Blind checker | When the model says it is done, a second engineer checks the package: a fresh conversation that sees only the task, the files on disk and the builder's summary, never the builder's reasoning, so it cannot inherit its misreadings. It has read-only tools, recomputes key results from the inputs, and returns numbered findings with evidence. | `HARNESS_CHECKER` |
| Audit pass | The builder receives the checker's findings as claims to verify, not orders, re-reads the task, verifies every deliverable and constraint from disk, fixes what holds, then restates its summary. | `HARNESS_REVIEW_PASSES` |

Every switch is on by default; setting one to `0` in `submission.yaml`'s `env` turns that addition off, which is how
the ablations in the writeup were run. The harness never looks at which task it is running: the same prompt, tools
and loop serve every task.

## Files

| File | Purpose |
|---|---|
| `serve.py` | Entry point: the WebSocket server on `0.0.0.0:$PORT` |
| `harness.py` | The agent: prompt, tools, model calls, retries, context compaction, deadline handling, and the four additions |
| `taskbridge.py` | The serve protocol (from google-research/ple, unchanged) |
| `submission.yaml` | Model, build command, start command, switches |
| `requirements.txt` | Pinned `openai` and `websockets` |
| `tests/fake_run.py` | Offline end-to-end test with a scripted model and a stand-in evaluator |
| `artifacts/` | The dev-set outputs this harness produced, written by `eval/run.py` |
| `writeup/` | The Kaggle Writeup, its figures and the script that draws them |

## How a task runs

1. The evaluator connects and sends the task. The harness connects to the task's MCP servers and runs the probe.
2. The model works through `bash`, `read_file`, `write_file`, `edit_file`, `view_image` and the task's MCP tools.
   Every model call is streamed; `429`, `5xx`, dropped and stalled streams are retried with backoff; a `400` is
   read and the request adjusted (token-limit parameter, reasoning effort, output size, context, pictures) rather
   than repeated.
3. Each tool result ends with the minutes left. Old tool results are trimmed, and past `COMPACT_AT_TOKENS` the older
   turns are replaced by the model's own notes.
4. When the model answers without a tool call and at least ten minutes remain, the blind checker runs (up to a quarter of the time left, 30 minutes at most), then the audit pass. The answer after
   the audit is the final message.
5. Three minutes before the limit the harness stops tool use and asks for the summary, so a `done` frame is always
   sent.

## Reproduce

```bash
git clone https://github.com/google-research/ple && cd ple
git clone https://github.com/Shijas786/ple-agent-harness ../ple-agent-harness

# offline test of the harness itself (no model, no Docker)
pip install -r ../ple-agent-harness/requirements.txt aiohttp pillow pymupdf
python ../ple-agent-harness/tests/fake_run.py

# the competition kit: build, smoke task, MCP task
uv run python -m kit check ../ple-agent-harness --env-file local.env

# the 29 public dev tasks, then check the exported artifacts
uv run python eval/run.py ../ple-agent-harness --env-file local.env
uv run python -m kit artifacts ../ple-agent-harness
```

`local.env` holds the model and judge settings described in the kit's `eval/README.md`; no key is stored in this
repository. The writeup states which model and judge produced the committed `artifacts/`.

## License

Apache-2.0. `taskbridge.py` and the base of `harness.py` are Copyright Google LLC, from google-research/ple.
