"""JobPilot on Hugging Face: the same tracker page and the same ML.NET model as the C# app.

  /              a Gradio page that shows the tracker full-size, plus a quick analyzer
  /tracker/      the tracker itself (wwwroot/, copied from src/JobPilot.Web/wwwroot at deploy time)
  /api/analyze   POST {title, posting, resume} -> analysis, answered by the C# scorer
"""

from __future__ import annotations

import json
import os
from pathlib import Path

try:  # import spaces first: on ZeroGPU it patches Gradio and must see the GPU function at import time
    import spaces
except ImportError:
    spaces = None

import gradio as gr
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from scorer_client import Scorer

HERE = Path(__file__).resolve().parent
WWW = Path(os.environ.get("JOBPILOT_WWW", HERE / "wwwroot"))
MAX_LENGTH = 20_000


def gpu_probe() -> str:
    """JobPilot needs no GPU: the ML.NET model runs on CPU in milliseconds. ZeroGPU Spaces must still
    declare a GPU function wired to a Gradio event, so this one sits behind a hidden button."""
    return "ok"


if spaces is not None:
    gpu_probe = spaces.GPU(duration=5)(gpu_probe)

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


app.mount("/tracker", StaticFiles(directory=WWW, html=True), name="tracker")


def quick(title: str, posting: str) -> str:
    if not (title.strip() or posting.strip()):
        return "Type a job title or paste a posting."
    return json.dumps(scorer.analyze(title, posting), indent=2)


TRACKER = ('<iframe src="/tracker/" title="JobPilot job tracker" '
           'style="width:100%;height:1000px;border:0;border-radius:12px;background:#f5f6fa"></iframe>'
           '<p style="font-size:13px;margin:6px 2px">Prefer a full page? Open '
           '<a href="/tracker/" target="_blank">the tracker in its own tab</a>.</p>')

with gr.Blocks(title="JobPilot job tracker") as demo:
    gr.HTML(TRACKER)
    with gr.Accordion("Quick analyzer: see the raw ML.NET result", open=False):
        t = gr.Textbox(label="Job title")
        p = gr.Textbox(label="Job posting", lines=6)
        out = gr.Code(language="json", label="Analysis")
        gr.Button("Analyze with ML.NET", variant="primary").click(quick, [t, p], out)
    probe = gr.Button(visible=False)
    probe.click(gpu_probe, outputs=gr.Textbox(visible=False))

# Gradio is the main app at "/" (what ZeroGPU expects); the API and tracker routes above are matched first.
# ssr_mode=False: Gradio's server-side rendering would start its own Node server on port 7860.
app = gr.mount_gradio_app(app, demo, path="/", ssr_mode=False)

if __name__ == "__main__":
    uvicorn.run(app, host=os.environ.get("HOST", "0.0.0.0"), port=int(os.environ.get("PORT", "7860")))
