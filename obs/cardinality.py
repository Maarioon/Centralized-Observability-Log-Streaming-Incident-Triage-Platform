"""Keep label cardinality bounded."""
from __future__ import annotations

import re

ALLOWED = {"service", "env", "level", "route", "status", "region"}
UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.I)
NUM = re.compile(r"/\d+")


def normalise_route(path: str) -> str:
    path = path.split("?", 1)[0]
    path = UUID.sub(":id", path)
    return NUM.sub("/:id", path)


def clean_labels(labels: dict) -> dict:
    out = {k: v for k, v in labels.items() if k in ALLOWED}
    if "route" in out:
        out["route"] = normalise_route(str(out["route"]))
    return out
