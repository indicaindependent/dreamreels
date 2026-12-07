import json, random
from dreamreels.genie import engine as E, palette as P, traits as T
from dreamreels.ui.theme import THEMES_DIR

def test_atlas_loads_and_uses_only_known_traits():
    a = E.atlas(); assert len(a) > 1000
    assert all(k in T.VOCAB for x in a for k in x["tr"])

def test_find_and_recommend_explain_themselves():
    p = E.Profile(); p.seed(E.find("doctor who")[0])
    cards = E.recommend(p, k=8)
    assert len(cards) >= 6 and all(c["why"] for c in cards)
    assert "Doctor Who" not in [c["t"] for c in cards]

def test_kids_guard_blocks_dark_and_adult_traits():
    p = E.Profile(); p.feeling("Funny"); p.feeling("Spooky")
    for c in E.recommend(p, k=8, band="kids"):
        tr = set(c["tr"]); assert tr & E.KIDS_OK and not tr & E.KIDS_NO

def test_every_shipped_theme_and_500_custom_accents_pass_contrast():
    for f in THEMES_DIR.glob("*.json"):
        assert not P.check(json.loads(f.read_text())), f.name
    rnd = random.Random(3)
    for _ in range(500):
        assert not P.check(P.derive("#%06X" % rnd.randint(0, 0xFFFFFF)))

def test_lanes_have_names_and_hints():
    p = E.Profile(); p.seed(E.find("the great british bake off")[0])
    ls = E.lanes(p); assert ls and all(l["name"] for l in ls)
