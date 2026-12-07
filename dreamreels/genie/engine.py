"""The Taste Genie matcher. Deterministic, explainable, offline.

Profile = weighted trait vector. A typed seed title adds +1.5 x its traits, Love adds +1, Not for me adds -0.6.
Cards are ranked by cosine similarity with a diversity re-rank (maximal marginal relevance), and every card
carries the 2 or 3 shared traits that put it there. Lanes are named from the strongest trait pairs and turned
into archive.org search hints for the grower. The Atlas teaches taste; only verified library items ever play."""
from __future__ import annotations
import json, math, re, unicodedata
from functools import lru_cache
from pathlib import Path
from .traits import VOCAB, label, axis

HERE = Path(__file__).parent
SEED_W, LOVE_W, NOPE_W = 1.5, 1.0, -0.6
FEELINGS = {"Cosy": ["cozy", "gentle", "wholesome"], "Spooky": ["spooky", "supernatural", "horror"], "Funny": ["comedy", "witty"],
            "Thrilling": ["thriller", "tense", "action"], "Mysterious": ["mystery", "detectives"], "Heartwarming": ["heartfelt", "feelgood", "wholesome"],
            "Weird": ["weird", "scifi"], "Classic": ["1950s", "1960s", "1940s"]}
KIDS_OK = {"kids", "family", "puppets"}   # cartoon alone is not enough: adult animation exists
KIDS_NO = {"horror", "crime", "thriller", "dark", "gritty", "war", "zombies", "vampires", "soap"}

def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()

@lru_cache(maxsize=1)
def atlas() -> list[dict]:
    return json.loads((HERE / "atlas.json").read_text(encoding="utf-8"))["titles"]

def find(prefix: str, limit: int = 8) -> list[dict]:
    """Autocomplete: titles whose normalised name starts with (then contains) the typed text, most known first."""
    q = _norm(prefix)
    if len(q) < 2: return []
    starts = [a for a in atlas() if _norm(a["t"]).startswith(q)]
    contains = [a for a in atlas() if q in _norm(a["t"]) and a not in starts]
    return (sorted(starts, key=lambda a: -a["w"]) + sorted(contains, key=lambda a: -a["w"]))[:limit]

def _dot(a: dict, b: dict) -> float:
    return sum(v * b.get(k, 0.0) for k, v in a.items())

def _nrm(a: dict) -> float:
    return math.sqrt(sum(v * v for v in a.values())) or 1.0

def cosine(a: dict, b: dict) -> float:
    return _dot(a, b) / (_nrm(a) * _nrm(b))

class Profile:
    def __init__(self, traits: dict | None = None, loved=None, nope=None, seeds=None):
        self.traits: dict[str, float] = dict(traits or {}); self.loved = list(loved or []); self.nope = list(nope or []); self.seeds = list(seeds or [])
    def _add(self, tr: dict, w: float):
        for k, v in tr.items():
            if axis(k) == "era": v *= 0.5   # era nudges, it doesn't dominate
            self.traits[k] = self.traits.get(k, 0.0) + w * v
    def seed(self, item: dict): self._add(item["tr"], SEED_W); self.seeds.append(item["t"])
    def feeling(self, name: str): self._add({t: 1.0 for t in FEELINGS.get(name, [])}, LOVE_W)
    def love(self, item: dict): self._add(item["tr"], LOVE_W); self.loved.append(item["t"])
    def nah(self, item: dict): self._add(item["tr"], NOPE_W); self.nope.append(item["t"])
    def vector(self) -> dict: return {k: v for k, v in self.traits.items() if v > 0}
    def top(self, n=5, skip_era=True) -> list[str]:
        return [k for k, v in sorted(self.vector().items(), key=lambda kv: -kv[1]) if not (skip_era and axis(k) == "era")][:n]
    def to_json(self) -> dict:
        tot = sum(self.vector().values()) or 1.0
        return {"version": 1, "traits": {k: round(v / tot, 4) for k, v in sorted(self.vector().items(), key=lambda kv: -kv[1])},
                "seeds": self.seeds, "loved": self.loved, "not_for_me": self.nope}
    @classmethod
    def from_json(cls, d: dict): return cls(d.get("traits"), d.get("loved"), d.get("not_for_me"), d.get("seeds"))

def guard_ok(item: dict, band: str) -> bool:
    if band not in ("kids", "family"): return True
    tr = set(item["tr"]); return bool(tr & KIDS_OK) and not (tr & KIDS_NO)

def reason(profile: Profile, item: dict, n: int = 3) -> list[str]:
    v = profile.vector(); shared = sorted(((v.get(k, 0) * w, k) for k, w in item["tr"].items() if v.get(k, 0) > 0), reverse=True)
    return [label(k) for _, k in shared[:n]]

def recommend(profile: Profile, k: int = 8, band: str = "grownups", exclude=(), pool=None, lam: float = 0.72) -> list[dict]:
    """k cards: MMR over cosine(profile, item) with a small popularity prior. The last card is a 'Surprise me':
    an item sharing at least one strong trait but otherwise far from the profile, so taste never collapses."""
    pool = pool if pool is not None else atlas()
    v = profile.vector(); seen = set(exclude) | set(profile.loved) | set(profile.nope) | set(profile.seeds)
    cands = [(cosine(v, a["tr"]) + 0.08 * a.get("w", 0), a) for a in pool if a["t"] not in seen and guard_ok(a, band)]
    cands = [c for c in cands if c[0] > 0.05]; cands.sort(key=lambda c: -c[0]); cands = cands[:300]
    picked: list[dict] = []
    while cands and len(picked) < k - 1:
        best = max(cands, key=lambda c: lam * c[0] - (1 - lam) * max((cosine(c[1]["tr"], p["tr"]) for p in picked), default=0))
        picked.append(best[1]); cands.remove(best)
    top = set(profile.top(3))
    wild = [a for _, a in cands if set(a["tr"]) & top and cosine(v, a["tr"]) < 0.35]
    if wild: picked.append(dict(max(wild, key=lambda a: a.get("w", 0)), surprise=True))
    return [dict(a, why=reason(profile, a)) for a in picked]

LANE_NOUN = {"genre": "", "format": "", "setting": "", "theme": "", "tone": ""}
def lanes(profile: Profile, n: int = 6) -> list[dict]:
    """Named channels from the strongest non-era traits, paired so each lane has a flavour and a subject,
    e.g. 'Cosy Baking and Cooking', 'British Sci-Fi'. Each lane carries archive.org query hints."""
    top = profile.top(14)
    flav = [t for t in top if axis(t) in ("tone", "setting")]; subj = [t for t in top if axis(t) in ("genre", "theme", "format")]
    out, uses = [], {}
    for s in subj:
        if len(out) >= n: break
        f = next((f for f in flav if uses.get(f, 0) < 2), None)   # spread flavours: each tone or setting names at most 2 lanes
        if f: uses[f] = uses.get(f, 0) + 1
        name = f"{label(f).title()} {label(s).title()}" if f else label(s).title()
        name = name.replace("Lgbtq+", "LGBTQ+").replace("Sci-Fi", "Sci-Fi")
        out.append({"name": name, "traits": [x for x in (f, s) if x], "query_hints": hints([x for x in (f, s) if x])})
    return out

IA_SUBJECT = {"scifi": "science fiction", "fantasy": "fantasy", "horror": "horror", "mystery": "mystery", "crime": "crime", "thriller": "thriller",
    "comedy": "comedy", "drama": "drama", "romance": "romance", "western": "western", "war": "war", "musical": "musical", "documentary": "documentary",
    "kids": "children", "family": "family", "cartoon": "cartoons", "anthology": "anthology", "serial": "serial", "gameshow": "game show",
    "baking": "cooking", "kitchen": "cooking", "detectives": "detective", "monsters": "monster", "space": "space", "timetravel": "time travel",
    "aliens": "aliens", "spies": "spy", "sitcom": "sitcom", "variety": "variety", "british": "british", "spooky": "horror", "supernatural": "supernatural",
    "history": "history", "nature": "nature", "travel": "travel", "music": "music", "adventure": "adventure", "action": "action", "pirates": "pirates"}
def hints(traits: list[str]) -> list[str]:
    return [IA_SUBJECT[t] for t in traits if t in IA_SUBJECT]

def preset(name: str) -> dict:
    return json.loads((HERE / "presets" / f"{name}.json").read_text(encoding="utf-8"))
