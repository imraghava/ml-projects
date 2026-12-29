"""Waits for the live Space to be running and checks that it serves a story, without leaning or posting (so the
check never adds data to the real site)."""
import sys
import time

from huggingface_hub import HfApi
from playwright.sync_api import sync_playwright

SPACE, URL = "imraghava/middle-ground", "https://imraghava-middle-ground.hf.space/"
api = HfApi()
for i in range(60):
    stage = api.get_space_runtime(SPACE).stage
    print("stage:", stage)
    if stage == "RUNNING":
        break
    if stage in ("BUILD_ERROR", "RUNTIME_ERROR", "CONFIG_ERROR"):
        sys.exit(f"::error::the Space failed: {stage}")
    time.sleep(15)
else:
    sys.exit("::error::the Space did not start in 15 minutes")
time.sleep(20)
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page()
    pg.goto(URL)
    pg.get_by_role("button", name="I see both sides").wait_for(timeout=120_000)
    print(pg.locator(".mg-card h2").first.inner_text())
    pg.get_by_role("tab", name="Privacy and care").click()
    pg.get_by_text("What we keep.").wait_for()
    b.close()
print("live Space works")
