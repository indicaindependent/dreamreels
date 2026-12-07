"""Where the Genie's result lives: DATA_DIR/taste.json, on this PC only. Nothing is uploaded and there is no account.
{version, band, profile:{traits,seeds,loved,not_for_me}, lanes:[{name,traits,query_hints}], edition}"""
from __future__ import annotations
import json
from ..core.paths import DATA_DIR

FILE = DATA_DIR / "taste.json"

def load() -> dict:
    try: return json.loads(FILE.read_text(encoding="utf-8"))
    except Exception: return {}

def save(d: dict) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True); tmp = FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8"); tmp.replace(FILE)

def forget() -> None:
    try: FILE.unlink()
    except FileNotFoundError: pass

def lane_hints(limit: int = 6) -> list[str]:
    out = []
    for ln in load().get("lanes") or []:
        for h in ln.get("query_hints") or []:
            if h not in out: out.append(h)
    return out[:limit]
