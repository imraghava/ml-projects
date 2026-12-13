#!/usr/bin/env python3
"""Stand-in for the C# scorer, for testing the Python app without .NET. NOT the real model:
it blocks a few fixed words, so tests can check the plumbing. CI also runs the real scorer."""
import json
import re
import sys

print(json.dumps({"ready": True, "threshold": 0.73}), flush=True)
for line in sys.stdin:
    text = json.loads(line)["text"]
    low = text.lower()
    label = "Abusive" if "idiot" in low else "Spam" if "prize" in low else "Safe"
    masked = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "[hidden]", text)
    print(json.dumps({
        "allowed": label == "Safe", "label": label, "risk": 0.0 if label == "Safe" else 0.99,
        "reason": None if label == "Safe" else f"blocked as {label}", "scores": {},
        "masked": masked, "hidden": masked != text,
    }), flush=True)
