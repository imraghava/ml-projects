"""Publishes the Space. Run by GitHub Actions with HF_TOKEN set, from the project folder."""
import os
import shutil
import tempfile
from pathlib import Path

from huggingface_hub import HfApi

SPACE = "imraghava/evidence-analyst"
root = Path(__file__).resolve().parents[1]
out = Path(tempfile.mkdtemp())
for p in ["app.py", "requirements.txt"]:
    shutil.copy(root / p, out / p)
for d in ["evidence_analyst", "case"]:
    shutil.copytree(root / d, out / d, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "make_case.py"))
(out / "reports").mkdir()
for f in ["results.json", "RESULTS.md"]:
    shutil.copy(root / "reports" / f, out / "reports" / f)
shutil.copy(root / "hf" / "space-README.md", out / "README.md")

api = HfApi(token=os.environ["HF_TOKEN"].strip())
print("signed in as", api.whoami()["name"])
api.create_repo(SPACE, repo_type="space", space_sdk="gradio", space_hardware="zero-a10g", exist_ok=True)
api.upload_folder(repo_id=SPACE, repo_type="space", folder_path=str(out),
                  commit_message=f"Deploy {os.environ.get('GITHUB_SHA', 'local')[:7]} from GitHub")
print(f"space: https://huggingface.co/spaces/{SPACE}")
print("runtime:", api.get_space_runtime(SPACE))
