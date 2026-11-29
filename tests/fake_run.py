"""Offline end-to-end test: a scripted model and a local stand-in evaluator.

Starts a fake OpenAI-compatible streaming endpoint whose replies are scripted,
starts serve.py against it, and plays the evaluator over the WebSocket with a
temporary directory as the task container. Checks the probe, view_image, the
audit pass and the final message. Needs: openai, websockets, aiohttp, and (in
the "container", i.e. this machine) python3 with Pillow and PyMuPDF.

  python tests/fake_run.py
"""

import asyncio
import base64
import json
import os
import pathlib
import subprocess
import sys
import tempfile

from aiohttp import web
import websockets

ROOT = pathlib.Path(__file__).resolve().parent.parent
requests = []


def call(name, **args):
  return {"tool": (name, args)}


SCRIPT = [
    call("bash", command="echo 42 > answer.txt && cat answer.txt"),
    call("view_image", path="plan.png"),
    call("view_image", path="sheet.pdf", page=1, dpi=80, crop=[0, 0, 0.5, 0.5]),
    call("view_image", path="missing.pdf"),
    {"text": "Delivered answer.txt with 42."},
] + ([
    call("read_file", path="answer.txt"),
    call("write_file", path="answer.txt", content="tampered"),
    call("bash", command="echo scratch > stray.txt"),
    {"text": "1. answer.txt checked out: 42."},
] if os.environ.get("CHECKER", "1") != "0" else []) + [
    call("read_file", path="answer.txt"),
    {"text": "Audited. answer.txt holds 42."},
]


async def completions(request):
  body = await request.json()
  requests.append(body)
  step = SCRIPT[min(len(requests) - 1, len(SCRIPT) - 1)]
  resp = web.StreamResponse(headers={"Content-Type": "text/event-stream"})
  await resp.prepare(request)

  async def chunk(delta, finish=None, usage=None):
    data = {
        "id": "c1",
        "object": "chat.completion.chunk",
        "model": body["model"],
        "choices": [{"index": 0, "delta": delta, "finish_reason": finish}],
    }
    if usage:
      data["usage"] = usage
    await resp.write(f"data: {json.dumps(data)}\n\n".encode())

  if "tool" in step:
    name, args = step["tool"]
    await chunk({
        "role": "assistant",
        "tool_calls": [{
            "index": 0,
            "id": f"call_{len(requests)}",
            "type": "function",
            "function": {"name": name, "arguments": json.dumps(args)},
        }],
    })
    await chunk({}, "tool_calls")
  else:
    await chunk({"role": "assistant", "content": step["text"]})
    await chunk({}, "stop")
  await chunk(
      {},
      usage={"prompt_tokens": 100, "completion_tokens": 10, "total_tokens": 110},
  )
  await resp.write(b"data: [DONE]\n\n")
  return resp


async def evaluator(port, workdir):
  logs = []
  async with websockets.connect(
      f"ws://127.0.0.1:{port}", max_size=16 * 2**20
  ) as ws:
    await ws.send(json.dumps({
        "type": "task",
        "instruction": "Write 42 to answer.txt.",
        "workdir": workdir,
        "limits": {"agent_timeout_sec": 3600, "exec_timeout_sec": 600},
        "mcp_servers": [],
    }))
    async for frame in ws:
      m = json.loads(frame)
      kind = m.get("type")
      if kind == "exec":
        p = subprocess.run(
            ["bash", "-c", m["command"]],
            cwd=workdir, capture_output=True, text=True,
            timeout=m.get("timeout_sec", 120),
        )
        out = {"exit_code": p.returncode, "output": p.stdout + p.stderr,
               "truncated": False, "timed_out": False}
      elif kind == "read_file":
        try:
          data = pathlib.Path(m["path"]).read_bytes()
          out = {"ok": True, "content_b64": base64.b64encode(data).decode(),
                 "size": len(data), "truncated": False}
        except OSError as e:
          out = {"ok": False, "error": str(e)}
      elif kind == "write_file":
        path = pathlib.Path(m["path"])
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "ab" if m.get("append") else "wb") as f:
          f.write(base64.b64decode(m["content_b64"]))
        out = {"ok": True, "size": path.stat().st_size}
      elif kind == "log":
        logs.append(m["text"])
        continue
      elif kind == "usage":
        continue
      elif kind in ("done", "error"):
        return m, logs
      else:
        out = {"ok": False, "error": f"unsupported {kind}"}
      await ws.send(json.dumps({"type": "result", "id": m["id"], **out}))
  return {"type": "closed"}, logs


async def main():
  app = web.Application(client_max_size=64 * 2**20)
  app.router.add_post("/v1/chat/completions", completions)
  runner = web.AppRunner(app)
  await runner.setup()
  await web.TCPSite(runner, "127.0.0.1", 18081).start()

  with tempfile.TemporaryDirectory() as workdir:
    from PIL import Image
    import fitz
    Image.new("RGB", (3000, 2000), (200, 220, 255)).save(f"{workdir}/plan.png")
    doc = fitz.open()
    doc.new_page().insert_text((72, 72), "SHEET S-101  GRID A/1")
    doc.save(f"{workdir}/sheet.pdf")

    env = dict(
        os.environ, HARNESS_CHECKER=os.environ.get("CHECKER", "1"), PORT="18082", MODEL_NAME="fake-model",
        MODEL_BASE_URL="http://127.0.0.1:18081/v1", MODEL_API_KEY="x",
        NO_PROXY="127.0.0.1", **dict(a.split("=", 1) for a in sys.argv[1:]),
    )
    server = subprocess.Popen([sys.executable, str(ROOT / "serve.py")], env=env)
    try:
      for _ in range(100):
        try:
          final, logs = await evaluator(18082, workdir)
          break
        except OSError:
          await asyncio.sleep(0.1)
    finally:
      server.terminate()
    answer = pathlib.Path(workdir, "answer.txt").read_text()
  await runner.cleanup()

  first = requests[0]["messages"]
  def texts(msgs):
    return json.dumps([
        m["content"] if isinstance(m["content"], str)
        else [p.get("text", "<image>") for p in m["content"]]
        for m in msgs if m.get("content")
    ])
  pictures = [
      p for m in requests[-1]["messages"] if isinstance(m.get("content"), list)
      for p in m["content"] if p["type"] == "image_url"
  ]
  checks = {
      "done frame": final.get("type") == "done",
      "final message is the audited answer":
          final.get("final_message") == "Audited. answer.txt holds 42.",
      "file written in the container": answer.strip() == "42",
      "probe listed files": "plan.png" in first[1]["content"]
          and "Python" in first[1]["content"],
      "view_image offered": any(
          t["function"]["name"] == "view_image" for t in requests[0]["tools"]),
      "two pictures sent (png, pdf crop)": len(pictures) == 2
          and all(p["image_url"]["url"].startswith("data:image/png;base64,iVBOR")
                  for p in pictures),
      "missing file is an error result": "no such file" in texts(
          requests[-1]["messages"]),
      "audit prompt sent once": texts(requests[-1]["messages"]).count(
          "audit your work as an independent") == 1,
      "checker saw no builder reasoning": os.environ.get("CHECKER") == "0"
          or any("checking engineer. Another engineer" in r["messages"][0]["content"]
                 and len(r["messages"]) == 2 for r in requests),
      "checker is read-only": os.environ.get("CHECKER") == "0" or all(
          "write_file" not in [t["function"]["name"] for t in r["tools"]]
          for r in requests if "Another engineer" in r["messages"][0]["content"]),
      "checker blocked from writing": os.environ.get("CHECKER") == "0"
          or "the checker has no tool named write_file" in texts(
              next(r for r in reversed(requests)
                   if "Another engineer" in r["messages"][0]["content"])["messages"]),
      "checker edit flagged to the builder": os.environ.get("CHECKER") == "0"
          or "stray.txt" in texts(requests[-1]["messages"]).split(
              "checker changed files")[-1],
      "findings reached the builder": os.environ.get("CHECKER") == "0"
          or "answer.txt checked out: 42." in texts(requests[-1]["messages"]),
      "model calls": len(requests) == len(SCRIPT),
  }
  if os.environ.get("EXPECT"):
    checks = {k: v for k, v in checks.items() if k in os.environ["EXPECT"]}
  for name, ok in checks.items():
    print("PASS" if ok else "FAIL", name)
  if not all(checks.values()):
    print(final, *logs, sep="\n")
    print(texts(requests[-1]["messages"])[:3000])
    sys.exit(1)


asyncio.run(main())
