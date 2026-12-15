#!/usr/bin/env python3
"""Stand-in for the C# scorer so the Python host can be tested without .NET. NOT the real model:
it returns a fixed analysis. CI also runs the tests against the real scorer."""
import json
import sys

print(json.dumps({"ready": True}), flush=True)
for line in sys.stdin:
    req = json.loads(line)
    skills = [s for s in ["C#", "SQL", "Kubernetes", "Epic", "CDL"] if s.lower() in (req["title"] + " " + req["posting"]).lower()]
    have = [s for s in skills if s.lower() in req["resume"].lower()]
    print(json.dumps({
        "family": {"code": "15", "name": "Computer and Mathematical", "confidence": 0.91,
                   "alternatives": [{"code": "15", "name": "Computer and Mathematical", "confidence": 0.91},
                                    {"code": "17", "name": "Architecture and Engineering", "confidence": 0.05},
                                    {"code": "11", "name": "Management", "confidence": 0.02}]},
        "occupation": {"code": "15-1252.00", "title": "Software Developers", "similarity": 0.8, "matchedTitle": "Software Engineer",
                       "url": "https://www.onetonline.org/link/summary/15-1252.00",
                       "preparation": {"zone": "4", "name": "Job Zone Four: Considerable Preparation Needed",
                                       "education": "Most of these occupations require a four-year bachelor's degree, but some do not.",
                                       "experience": "A considerable amount of work-related skill is needed."}},
        "seniority": "Senior" if "senior" in req["title"].lower() else None, "workMode": "Remote", "employmentType": "Full-time",
        "yearsExperience": 5, "salary": {"min": 150000, "max": 180000, "period": "year", "text": "$150,000 - $180,000",
                                         "annualMin": 150000, "annualMax": 180000},
        "skills": skills,
        "match": ({"score": len(have) / len(skills), "matched": have, "missing": [s for s in skills if s not in have]}
                  if req["resume"] and skills else None),
    }), flush=True)
