"""Splits sql/dashboard.sql into named queries ("-- name: x" lines)."""

from __future__ import annotations

import re


def parse(sql: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for block in re.split(r"^-- name: ", sql, flags=re.M)[1:]:
        name, body = block.split("\n", 1)
        out[name.strip()] = body.strip().rstrip(";")
    return out
