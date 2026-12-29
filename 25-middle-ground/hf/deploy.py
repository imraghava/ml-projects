"""Publishes the Space and its private data store. Run by GitHub Actions from the project folder, with HF_TOKEN set
to create the repos, and MG_HF_TOKEN: a narrow fine-grained token, write access to the data set and inference only,
which is the only token the Space is given)."""
import os
import shutil
import tempfile
from pathlib import Path

from huggingface_hub import HfApi

SPACE = "imraghava/middle-ground"
DATASET = "imraghava/middle-ground-data"
root = Path(__file__).resolve().parents[1]
out = Path(tempfile.mkdtemp())
for p in ["app.py", "requirements.txt"]:
    shutil.copy(root / p, out / p)
shutil.copytree(root / "middle_ground", out / "middle_ground", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
shutil.copy(root / "hf" / "space-README.md", out / "README.md")

api = HfApi(token=os.environ["HF_TOKEN"].strip())
print("signed in as", api.whoami()["name"])
api.create_repo(SPACE, repo_type="space", space_sdk="gradio", exist_ok=True)
# The Space only ever gets the narrow MG_HF_TOKEN, never the deployment token.
space_token = os.environ.get("MG_HF_TOKEN", "").strip()
if space_token:
    try:  # stories and leans, never public; private repos can need a paid plan on Hugging Face
        api.create_repo(DATASET, repo_type="dataset", private=True, exist_ok=True)
    except Exception as e:
        print(f"::warning::could not create the private dataset {DATASET} ({e}); stories will last until a restart")
        space_token = ""
if space_token:
    api.add_space_secret(SPACE, "HF_TOKEN", space_token)
    api.add_space_variable(SPACE, "MG_DATASET", DATASET)
else:
    print("::warning::No MG_HF_TOKEN secret: the Space runs with template reads and keeps stories only until it restarts.")
api.add_space_variable(SPACE, "MG_ADMINS", "imraghava")
api.upload_folder(repo_id=SPACE, repo_type="space", folder_path=str(out),
                  commit_message=f"Deploy {os.environ.get('GITHUB_SHA', 'local')[:7]} from GitHub")
print(f"space: https://huggingface.co/spaces/{SPACE}  (Space token set: {bool(space_token)})")
