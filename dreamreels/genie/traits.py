"""Taste trait vocabulary (v1). Six axes. IDs are stable: profiles, the Atlas and lanes all store these IDs.
Labels are what the user sees ("Because you like Doctor Who: British, sci-fi, time travel")."""
from __future__ import annotations

VOCAB: dict[str, tuple[str, str]] = {}
def _add(axis, pairs):
    for k, v in pairs: VOCAB[k] = (axis, v)

_add("genre", [("scifi", "sci-fi"), ("fantasy", "fantasy"), ("horror", "horror"), ("mystery", "mystery"), ("crime", "crime"),
    ("thriller", "thriller"), ("comedy", "comedy"), ("drama", "drama"), ("romance", "romance"), ("action", "action"),
    ("adventure", "adventure"), ("western", "western"), ("war", "war"), ("musical", "music and musicals"), ("documentary", "documentary"),
    ("history", "history"), ("superhero", "superheroes"), ("family", "family"), ("kids", "for kids"), ("sports", "sports"),
    ("satire", "satire"), ("supernatural", "supernatural"), ("medical", "medical"), ("legal", "legal"), ("political", "political"),
    ("soap", "soap and telenovela"), ("news", "news and talk")])
_add("tone", [("cozy", "cosy"), ("dark", "dark"), ("campy", "campy"), ("tense", "tense"), ("wholesome", "wholesome"),
    ("witty", "witty"), ("weird", "weird"), ("epic", "epic"), ("gentle", "gentle"), ("feelgood", "feel-good"), ("spooky", "spooky"),
    ("heartfelt", "heartfelt"), ("gritty", "gritty")])
_add("format", [("serial", "serial drama"), ("sitcom", "sitcom"), ("anthology", "anthology"), ("competition", "competition"),
    ("reality", "reality"), ("gameshow", "game show"), ("panel", "panel show"), ("sketch", "sketch comedy"), ("cartoon", "cartoon"),
    ("anime", "anime"), ("procedural", "procedural"), ("miniseries", "miniseries"), ("film", "film"), ("variety", "variety"),
    ("puppets", "puppets"), ("talkshow", "talk show")])
_add("era", [(f"{d}s", f"{d}s") for d in range(1900, 2030, 10)])
_add("setting", [("british", "British"), ("american", "American"), ("canadian", "Canadian"), ("japanese", "Japanese"),
    ("korean", "Korean"), ("french", "French"), ("german", "German"), ("nordic", "Nordic"), ("latin", "Latin American"),
    ("spanish", "Spanish"), ("italian", "Italian"), ("indian", "Indian"), ("turkish", "Turkish"), ("australian", "Australian"),
    ("chinese", "Chinese"), ("irish", "Irish"), ("space", "outer space"), ("smalltown", "small town"), ("school", "school and campus"),
    ("kitchen", "kitchens and food"), ("sea", "the sea"), ("bigcity", "big city")])
_add("theme", [("timetravel", "time travel"), ("detectives", "detectives"), ("monsters", "monsters"), ("baking", "baking and cooking"),
    ("craft", "making and craft"), ("fashion", "fashion and drag"), ("comingofage", "coming of age"), ("foundfamily", "found family"),
    ("robots", "robots and AI"), ("heist", "heists"), ("spies", "spies"), ("vampires", "vampires"), ("zombies", "zombies"),
    ("dystopia", "dystopia"), ("queer", "LGBTQ+ stories"), ("travel", "travel"), ("nature", "nature"), ("pirates", "pirates"),
    ("magic", "magic"), ("aliens", "aliens"), ("cars", "cars"), ("music", "music"), ("talent", "talent shows"), ("steampunk", "steampunk"),
    ("fairytale", "fairy tales")])

def label(tid: str) -> str:
    return VOCAB.get(tid, ("", tid))[1]

def axis(tid: str) -> str:
    return VOCAB.get(tid, ("", ""))[0]

def era_of(year) -> str | None:
    try: y = int(year)
    except Exception: return None
    d = max(1900, min(2020, y // 10 * 10)); return f"{d}s"

# Rules that turn a Wikidata genre label into traits (substring, lower-case). First matches all apply.
GENRE_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("science fiction", ("scifi",)), ("space opera", ("scifi", "space", "epic")), ("space western", ("scifi", "space", "western")),
    ("cyberpunk", ("scifi", "dystopia", "robots")), ("time-travel", ("scifi", "timetravel")), ("time travel", ("scifi", "timetravel")),
    ("dystopia", ("dystopia", "dark")), ("post-apocalyptic", ("dystopia", "dark")), ("steampunk", ("steampunk", "fantasy")),
    ("dark fantasy", ("fantasy", "dark")), ("fantasy", ("fantasy",)), ("fairy tale", ("fairytale", "fantasy", "gentle")), ("isekai", ("fantasy", "anime")),
    ("horror", ("horror", "spooky")), ("vampire", ("vampires", "supernatural", "spooky")), ("werewolf", ("monsters", "supernatural", "spooky")),
    ("zombie", ("zombies", "horror")), ("supernatural", ("supernatural", "spooky")), ("paranormal", ("supernatural", "spooky")), ("occult", ("supernatural", "spooky")),
    ("detective", ("detectives", "mystery")), ("mystery", ("mystery",)), ("noir", ("crime", "dark")), ("police", ("crime", "procedural")),
    ("procedural", ("procedural",)), ("crime", ("crime",)), ("true crime", ("crime", "documentary", "gritty")), ("thriller", ("thriller", "tense")),
    ("suspense", ("thriller", "tense")), ("spy", ("spies", "thriller")), ("espionage", ("spies", "thriller")), ("heist", ("heist", "crime")),
    ("sitcom", ("sitcom", "comedy")), ("sketch", ("sketch", "comedy")), ("satir", ("satire", "comedy", "witty")), ("parody", ("comedy", "campy")),
    ("black comedy", ("comedy", "dark")), ("surreal", ("weird", "comedy")), ("mockumentary", ("comedy", "witty")), ("slapstick", ("comedy",)),
    ("raunchy", ("comedy",)), ("comedy drama", ("comedy", "drama", "heartfelt")), ("comedy", ("comedy",)), ("humor", ("comedy",)),
    ("romantic comedy", ("romance", "comedy", "feelgood")), ("romance", ("romance",)), ("romantic", ("romance",)), ("love triangle", ("romance",)),
    ("melodrama", ("drama", "soap")), ("soap opera", ("soap", "drama")), ("telenovela", ("soap", "drama", "latin")), ("drama", ("drama",)),
    ("medical", ("medical", "drama")), ("legal", ("legal", "drama")), ("political", ("political",)), ("historical", ("history",)), ("period drama", ("history", "drama")),
    ("war film", ("war",)), ("war television", ("war",)), ("war fiction", ("war",)), ("anti-war", ("war",)), ("military", ("war",)), ("western", ("western",)),
    ("action", ("action",)), ("adventure", ("adventure",)), ("superhero", ("superhero", "action")), ("pirate", ("pirates", "adventure")),
    ("martial arts", ("action",)), ("girls with guns", ("action",)),
    ("coming-of-age", ("comingofage",)), ("coming of age", ("comingofage",)), ("teen", ("comingofage", "school")), ("youth", ("comingofage",)),
    ("school", ("school",)), ("college", ("school", "comingofage")), ("slice of life", ("gentle", "cozy")), ("cute girls", ("gentle", "cozy", "anime")),
    ("lgbt", ("queer",)), ("queer", ("queer",)),
    ("children", ("kids", "family")), ("family", ("family",)), ("educational", ("kids", "documentary")), ("puppet", ("puppets", "kids")),
    ("animated", ("cartoon",)), ("animation", ("cartoon",)), ("anime", ("anime", "cartoon")),
    ("anthology", ("anthology",)), ("miniseries", ("miniseries",)), ("serial", ("serial",)),
    ("cooking", ("baking", "kitchen", "cozy", "reality")), ("food", ("baking", "kitchen")), ("reality competition", ("competition", "reality")),
    ("reality", ("reality",)), ("talent show", ("talent", "competition")), ("singing", ("talent", "music", "competition")), ("game show", ("gameshow", "competition")),
    ("quiz", ("gameshow",)), ("panel", ("panel", "comedy")), ("variety", ("variety",)), ("talk show", ("talkshow", "news")),
    ("documentary", ("documentary",)), ("factual", ("documentary",)), ("nature", ("nature", "documentary")), ("popular science", ("documentary",)),
    ("news", ("news",)), ("current affairs", ("news",)), ("musical", ("musical", "music")), ("music", ("music",)),
    ("sport", ("sports",)), ("wrestling", ("sports", "campy")), ("automotive", ("cars",)), ("travel", ("travel",)),
    ("fashion", ("fashion",)), ("drag", ("fashion", "queer", "campy")), ("robot", ("robots",)), ("alien", ("aliens", "scifi")),
    ("magic", ("magic", "fantasy")), ("tragedy", ("drama", "dark")), ("psychological", ("tense", "dark")), ("revenge", ("tense", "dark")),
]

COUNTRY_RULES = {"United Kingdom": "british", "England": "british", "Scotland": "british", "Wales": "british", "United States": "american",
    "Canada": "canadian", "Japan": "japanese", "South Korea": "korean", "France": "french", "Germany": "german", "Denmark": "nordic",
    "Sweden": "nordic", "Norway": "nordic", "Finland": "nordic", "Iceland": "nordic", "Mexico": "latin", "Brazil": "latin", "Argentina": "latin",
    "Colombia": "latin", "Chile": "latin", "Spain": "spanish", "Italy": "italian", "India": "indian", "Turkey": "turkish", "Australia": "australian",
    "New Zealand": "australian", "People's Republic of China": "chinese", "Taiwan": "chinese", "Hong Kong": "chinese", "Ireland": "irish"}

def from_wikidata(genres: list[str], countries: list[str], types: list[str], year) -> dict[str, float]:
    tr: dict[str, float] = {}
    def bump(t, w=1.0): tr[t] = max(tr.get(t, 0.0), w)
    for g in genres:
        gl = g.lower()
        for key, ts in GENRE_RULES:
            if key == "travel" and "time" in gl: continue          # "time-travel" is not travel
            if key == "action" and "live action" in gl: continue   # "live action/animated" is a format, not action
            if key == "sport" and "transport" in gl: continue
            if key in gl:
                for t in ts: bump(t)
    for c in countries:
        if c in COUNTRY_RULES: bump(COUNTRY_RULES[c], 0.8)
    for ty in types:
        tl = ty.lower()
        if "anime" in tl: bump("anime"); bump("cartoon")
        elif "animated" in tl: bump("cartoon")
    e = era_of(year)
    if e: bump(e, 0.6)
    return tr
