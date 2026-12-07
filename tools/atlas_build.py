"""Build dreamreels/genie/atlas.json from Wikidata (CC0) query results plus atlas_curated.json.
Usage: python tools/atlas_build.py raw_tv.json [raw_film.json ...]   (results of tools/atlas/query_*.rq)
The shipped file holds only titles, years, a popularity weight and trait weights. No descriptions."""
from __future__ import annotations
import json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dreamreels.genie.traits import from_wikidata, VOCAB

def main(paths):
    out = {}
    for p in paths:
        for b in json.loads(Path(p).read_text())["results"]["bindings"]:
            t = b["itemLabel"]["value"].strip(); links = int(b["links"]["value"])
            if not t or t.startswith("Q") and t[1:].isdigit(): continue
            sp = lambda k: [s for s in b.get(k, {}).get("value", "").split("|") if s]
            tr = from_wikidata(sp("genres"), sp("countries"), sp("types") or (["film"] if "film" in p else []), b.get("year", {}).get("value"))
            if "film" in Path(p).name: tr["film"] = 1.0
            if len([k for k in tr if VOCAB[k][0] != "era"]) < 2: continue
            key = t.lower()
            if key not in out or out[key]["links"] < links:
                y = b.get("year", {}).get("value"); out[key] = {"t": t, "y": int(y) if y else None, "links": links, "tr": tr}
    cur = json.loads((Path(__file__).resolve().parents[1] / "dreamreels/genie/atlas_curated.json").read_text())["entries"]
    for e in cur:
        bad = [x for x in e["tr"] if x not in VOCAB]; assert not bad, (e["t"], bad)
        key = e["t"].lower(); row = out.get(key) or {"t": e["t"], "y": e.get("y"), "links": 40, "tr": {}}
        for x in e["tr"]: row["tr"][x] = 1.0
        if e.get("y") and not row.get("y"): row["y"] = e["y"]
        out[key] = row
    rows = sorted(out.values(), key=lambda r: -r["links"])
    mx = max(r["links"] for r in rows)
    atlas = [{"id": i, "t": r["t"], "y": r["y"], "w": round(math.log1p(r["links"]) / math.log1p(mx), 3),
              "tr": {k: round(v, 2) for k, v in sorted(r["tr"].items())}} for i, r in enumerate(rows)]
    dest = Path(__file__).resolve().parents[1] / "dreamreels/genie/atlas.json"
    dest.write_text(json.dumps({"version": 1, "source": "Wikidata (CC0) + curated", "count": len(atlas), "titles": atlas}, separators=(",", ":"), ensure_ascii=False))
    print(dest, len(atlas), dest.stat().st_size, "bytes")

if __name__ == "__main__":
    main(sys.argv[1:])
