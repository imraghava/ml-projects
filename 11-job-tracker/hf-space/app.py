"""JobPilot on Hugging Face: the same tracker page and the same ML.NET model as the C# app.

  /              the tracker (wwwroot/, copied from src/JobPilot.Web/wwwroot at deploy time)
  /api/analyze   POST {title, posting, resume} -> analysis, answered by the C# scorer
  /gradio        a quick analyzer without the tracker
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import gradio as gr
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from scorer_client import Scorer

try:  # ZeroGPU Spaces must declare a GPU function. JobPilot needs no GPU: the model runs on CPU in milliseconds.
    import spaces

    @spaces.GPU(duration=5)
    def _gpu_not_needed() -> bool:
        return True
except ImportError:
    pass

HERE = Path(__file__).resolve().parent
WWW = Path(os.environ.get("JOBPILOT_WWW", HERE / "wwwroot"))
MAX_LENGTH = 20_000

scorer = Scorer()
app = FastAPI(title="JobPilot", docs_url=None, redoc_url=None)


class AnalyzeRequest(BaseModel):
    title: str | None = None
    posting: str | None = None
    resume: str | None = None


@app.post("/api/analyze")
def analyze(request: AnalyzeRequest) -> dict:
    title, posting, resume = (x or "" for x in (request.title, request.posting, request.resume))
    if not (title.strip() or posting.strip()):
        raise HTTPException(400, "Send a job title, a posting, or both.")
    return scorer.analyze(title[:MAX_LENGTH], posting[:MAX_LENGTH], resume[:MAX_LENGTH])


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


def quick(title: str, posting: str) -> str:
    if not (title.strip() or posting.strip()):
        return "Type a job title or paste a posting."
    return json.dumps(scorer.analyze(title, posting), indent=2)


with gr.Blocks(title="JobPilot quick analyzer") as demo:
    gr.Markdown("# 🧭 JobPilot quick analyzer\nThe full tracker is at [the main page](../). This page shows the raw analysis.")
    t = gr.Textbox(label="Job title")
    p = gr.Textbox(label="Job posting", lines=8)
    out = gr.Code(language="json", label="Analysis")
    gr.Button("Analyze with ML.NET", variant="primary").click(quick, [t, p], out)

# ssr_mode=False: on Spaces, Gradio's server-side rendering would start its own Node server on port 7860,
# the port this app's uvicorn server needs.
app = gr.mount_gradio_app(app, demo, path="/gradio", ssr_mode=False)
app.mount("/", StaticFiles(directory=WWW, html=True), name="tracker")

if __name__ == "__main__":
    # On ZeroGPU, an app that starts its own server (instead of demo.launch) must tell the ZeroGPU
    # client first; without this the Space fails at startup with "address already in use".
    if "spaces" in globals():
        try:
            spaces.zero.startup()
        except Exception as exc:  # not running on ZeroGPU (e.g. locally): nothing to start
            print(f"ZeroGPU startup skipped: {exc}")
    uvicorn.run(app, host=os.environ.get("HOST", "0.0.0.0"), port=int(os.environ.get("PORT", "7860")))
