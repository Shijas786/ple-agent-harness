"""Draws the writeup's figures. Run: python writeup/figures.py

The architecture diagram and the cover need no data. The score-vs-cost plot and
the failure breakdown are drawn from writeup/results.json, which is written
from eval/run.py's own run summaries, and are skipped while it is absent.
"""

import json
import pathlib

import matplotlib

matplotlib.use("Agg")
from matplotlib import patches
import matplotlib.pyplot as plt

HERE = pathlib.Path(__file__).resolve().parent
INK, PAPER, GRID = "#12233b", "#f4f1e8", "#c9d3df"
BLUE, AMBER, RED, GREEN = "#1f5fa8", "#e08a00", "#c0392b", "#2e8b57"
plt.rcParams.update({"font.family": "DejaVu Sans Mono", "text.color": INK})


def sheet(w, h):
  """Returns a figure styled as a drawing sheet with a faint grid."""
  fig = plt.figure(figsize=(w, h), facecolor=PAPER)
  ax = fig.add_axes([0, 0, 1, 1])
  ax.set_xlim(0, w * 10)
  ax.set_ylim(0, h * 10)
  ax.axis("off")
  for x in range(0, int(w * 10) + 1, 5):
    ax.axvline(x, color=GRID, lw=0.4, zorder=0)
  for y in range(0, int(h * 10) + 1, 5):
    ax.axhline(y, color=GRID, lw=0.4, zorder=0)
  ax.add_patch(patches.Rectangle(
      (1.5, 1.5), w * 10 - 3, h * 10 - 3, fill=False, ec=INK, lw=2))
  return fig, ax


def box(ax, x, y, w, h, title, lines=(), color=BLUE, fill="white"):
  ax.add_patch(patches.FancyBboxPatch(
      (x, y), w, h, boxstyle="round,pad=0.2,rounding_size=1.2",
      fc=fill, ec=color, lw=2, zorder=2))
  ax.text(x + w / 2, y + h - 2.6, title, ha="center", va="center",
          fontsize=11, fontweight="bold", color=color, zorder=3)
  for i, line in enumerate(lines):
    ax.text(x + 1.8, y + h - 6.4 - 3.1 * i, line, fontsize=8.2, va="center",
            zorder=3)


def arrow(ax, a, b, text="", color=INK, rad=0.0, dy=1.6):
  ax.add_patch(patches.FancyArrowPatch(
      a, b, arrowstyle="-|>", mutation_scale=14, lw=1.6, color=color,
      connectionstyle=f"arc3,rad={rad}", zorder=4))
  if text:
    ax.text((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + dy, text, ha="center",
            fontsize=7.6, color=color, zorder=5,
            bbox=dict(fc=PAPER, ec="none", pad=0.6))


def architecture():
  fig, ax = sheet(14, 7.6)
  ax.text(5, 70.5, "FIG. 1  ple-agent-harness: one task, start to done frame",
          fontsize=13, fontweight="bold")
  box(ax, 5, 44, 26, 20, "EVALUATOR", [
      "task: instruction,", "workdir, 6 h limit,", "MCP servers"], INK)
  box(ax, 5, 8, 26, 30, "TASK CONTAINER", [
      "drawings, schedules,", "specs, code excerpts", "", "bash / files / MCP",
      "PDF + image render", "deliverables written", "here and graded"], INK)
  box(ax, 40, 8, 58, 56, "HARNESS  (serve container, 2 CPU, 4 GB)", [], BLUE,
      "#eaf1f9")
  box(ax, 43, 44, 24, 14, "1 PROBE", [
      "file list + sizes,", "programs, py modules"], GREEN)
  box(ax, 71, 44, 24, 14, "2 METHOD PROMPT", [
      "ledger, feasible first,", "compute in scripts"], GREEN)
  box(ax, 43, 12, 24, 27, "3 AGENT LOOP", [
      "bash, read/write/edit,", "view_image (dpi, crop),", "MCP tools",
      "minutes left on every", "result; trim + compact", "old context"], BLUE)
  box(ax, 71, 25, 24, 14, "4 BLIND CHECK + AUDIT", [
      "fresh read-only checker,", "then builder verifies, fixes"], AMBER)
  box(ax, 71, 12, 24, 9, "5 DEADLINE STOP", ["summary at T-3 min"], RED)
  box(ax, 107, 30, 28, 22, "SPONSORED MODEL", [
      "Chat Completions,", "streamed; 429/5xx", "retried, 400 read", "and adapted"],
      INK)
  arrow(ax, (31, 54), (43, 52), "task frame")
  arrow(ax, (67, 51), (71, 51))
  arrow(ax, (83, 44), (60, 39), rad=-0.15)
  arrow(ax, (43, 26), (31, 26), "exec / file / http", dy=1.8)
  arrow(ax, (31, 20), (43, 20), "results, pictures", dy=-3.6)
  arrow(ax, (67, 34), (71, 33), "answer", AMBER, dy=1.6)
  arrow(ax, (71, 28), (67, 24), "findings", AMBER, rad=-0.3, dy=-4.2)
  arrow(ax, (67, 16), (71, 16), color=RED)
  arrow(ax, (98, 44), (107, 44), "messages + tools")
  arrow(ax, (107, 36), (98, 36), "tool calls, text", dy=-3.6)
  ax.text(69, 4.2, "green: before the first model call   blue: every turn"
          "   amber: once, on the finished answer   red: time limit",
          ha="center", fontsize=8)
  fig.savefig(HERE / "fig1_architecture.png", dpi=170)


def cover():
  fig, ax = sheet(12, 6.3)
  ax.text(8, 44, "ple-agent-harness", fontsize=40, fontweight="bold")
  ax.text(8, 35, "The agent that checks its own drawings.", fontsize=19,
          color=BLUE)
  ax.text(8, 24, "probe  >  method  >  build  >  blind check  >  deliver",
          fontsize=14, color=AMBER, fontweight="bold")
  ax.text(8, 12, "Physical-Engineering's Last Exam  |  Google Agent Harness",
          fontsize=11)
  # A small beam-and-load sketch as the mark.
  ax.plot([82, 112], [52, 52], color=INK, lw=5, solid_capstyle="butt")
  for x in (84, 110):
    ax.add_patch(patches.Polygon(
        [(x, 51.4), (x - 2.2, 47), (x + 2.2, 47)], fc=PAPER, ec=INK, lw=2))
  for x in range(86, 110, 4):
    ax.add_patch(patches.FancyArrowPatch(
        (x, 59), (x, 53), arrowstyle="-|>", mutation_scale=10, color=RED,
        lw=1.4))
  ax.plot([86, 106], [59, 59], color=RED, lw=1.4)
  ax.add_patch(patches.Circle((97, 52), 6.5, fill=False, ec=GREEN, lw=2.5))
  ax.plot([101.6, 106], [47.4, 43], color=GREEN, lw=3.5)
  fig.savefig(HERE / "cover.png", dpi=170)


def from_results():
  path = HERE / "results.json"
  if not path.exists():
    print("no results.json yet: fig2 and fig3 not drawn")
    return
  data = json.loads(path.read_text())
  # runs: [{label, model, score, cost_usd}], tasks: [{task, score, cause}]
  fig, ax = plt.subplots(figsize=(8, 5), facecolor=PAPER)
  ax.set_facecolor("white")
  for i, r in enumerate(data["runs"]):
    ax.scatter(r["cost_usd"], r["score"], s=90,
               color=[BLUE, AMBER, GREEN, RED][i % 4], zorder=3)
    ax.annotate(r["label"], (r["cost_usd"], r["score"]),
                textcoords="offset points", xytext=(8, 6), fontsize=8)
  ax.set_xlabel("model cost for the 29 dev tasks (USD)")
  ax.set_ylabel("mean dev score")
  ax.set_title("FIG. 2  Score against cost, one point per run", loc="left")
  ax.grid(color=GRID)
  fig.tight_layout()
  fig.savefig(HERE / "fig2_score_cost.png", dpi=170)

  tasks = sorted(data["tasks"], key=lambda t: t["score"])
  causes = sorted({t["cause"] for t in tasks})
  colors = dict(zip(causes, [GREEN, BLUE, AMBER, RED, "#7d5ba6", "#777777"]))
  fig, ax = plt.subplots(figsize=(8, 8), facecolor=PAPER)
  ax.set_facecolor("white")
  ax.barh([t["task"] for t in tasks], [t["score"] for t in tasks],
          color=[colors[t["cause"]] for t in tasks])
  ax.legend(handles=[patches.Patch(color=c, label=k)
                     for k, c in colors.items()], fontsize=8, loc="lower right")
  ax.set_xlabel("score")
  ax.set_xlim(0, 1)
  ax.set_title("FIG. 3  The 29 dev tasks: score and what cost the points",
               loc="left")
  ax.tick_params(axis="y", labelsize=7)
  fig.tight_layout()
  fig.savefig(HERE / "fig3_failures.png", dpi=170)


if __name__ == "__main__":
  architecture()
  cover()
  from_results()
