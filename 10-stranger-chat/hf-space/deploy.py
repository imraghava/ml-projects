"""Publishes the Space and the model to Hugging Face. Run by GitHub Actions with HF_TOKEN set.

    python deploy.py <space-folder> <model-folder>
"""
import os
import sys

from huggingface_hub import HfApi

SPACE = os.environ.get("HF_SPACE", "imraghava/stranger-chat")
MODEL = os.environ.get("HF_MODEL", "imraghava/stranger-chat-safety-model")

space_dir, model_dir = sys.argv[1], sys.argv[2]
api = HfApi(token=os.environ["HF_TOKEN"])
print("signed in as", api.whoami()["name"])

api.create_repo(MODEL, repo_type="model", exist_ok=True)
api.upload_folder(repo_id=MODEL, repo_type="model", folder_path=model_dir,
                  commit_message=f"Model from {os.environ.get('GITHUB_SHA', 'local')[:7]}")
print(f"model: https://huggingface.co/{MODEL}")

# Free accounts can run Gradio Spaces on ZeroGPU hardware.
api.create_repo(SPACE, repo_type="space", space_sdk="gradio", space_hardware="zero-a10g", exist_ok=True)
api.upload_folder(repo_id=SPACE, repo_type="space", folder_path=space_dir,
                  ignore_patterns=["tests/*", "deploy.py", "model-card.md", "__pycache__/*", "*.pyc"],
                  commit_message=f"Deploy from {os.environ.get('GITHUB_SHA', 'local')[:7]}")
print(f"space: https://huggingface.co/spaces/{SPACE}")
print("runtime:", api.get_space_runtime(SPACE))
