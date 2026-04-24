from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Any


def get_resource_root() -> Path:
    env_root = os.environ.get("HBZZ_RESOURCE_DIR")
    if env_root:
        return Path(env_root)
    return Path(__file__).resolve().parent.parent


def get_appdata_root() -> Path:
    env_root = os.environ.get("HBZZ_APPDATA_DIR")
    if env_root:
        return Path(env_root)
    return Path.home() / "AppData" / "Roaming" / "HBZZStarter"


@lru_cache(maxsize=1)
def load_catalog() -> dict[str, list[str]]:
    merged_path = get_resource_root() / "merged.json"
    with merged_path.open("r", encoding="utf8") as handle:
        raw = json.load(handle)
    return {
        "competitors": list(raw.get("竞争对手", [])),
        "affixes": list(raw.get("敌人词缀", [])),
        "environments": list(raw.get("投资环境", [])),
    }


@lru_cache(maxsize=1)
def load_template_manifest() -> dict[str, Any]:
    manifest_path = get_resource_root() / "assets" / "template-manifest.json"
    with manifest_path.open("r", encoding="utf8") as handle:
        return json.load(handle)

