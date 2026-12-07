"""Palette maths: WCAG contrast and 'Make it mine' (derive a full, contrast-checked theme from one accent)."""
from __future__ import annotations
import colorsys

def _lin(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def luminance(hex_: str) -> float:
    h = hex_.lstrip("#"); r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)

def contrast(a: str, b: str) -> float:
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)

def _hex(r: float, g: float, b: float) -> str:
    return "#%02X%02X%02X" % tuple(max(0, min(255, round(x * 255))) for x in (r, g, b))

def _hls(hex_: str):
    h = hex_.lstrip("#"); return colorsys.rgb_to_hls(*(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)))

def _from_hls(h, l, s) -> str:
    return _hex(*colorsys.hls_to_rgb(h, max(0.0, min(1.0, l)), max(0.0, min(1.0, s))))

# Floors used by the tests and by derive(): body text, muted text, accent on background
TEXT_MIN, MUTED_MIN, ACCENT_MIN = 12.0, 7.0, 4.0

def check(t: dict) -> list[str]:
    """Return the failed checks for a theme dict (empty list = passes)."""
    bad = []
    if contrast(t["text"], t["bg"]) < TEXT_MIN: bad.append(f"text/bg {contrast(t['text'], t['bg']):.1f}")
    if contrast(t["text"], t["surface"]) < TEXT_MIN - 2: bad.append(f"text/surface {contrast(t['text'], t['surface']):.1f}")
    if contrast(t["muted"], t["bg"]) < MUTED_MIN: bad.append(f"muted/bg {contrast(t['muted'], t['bg']):.1f}")
    if contrast(t["accent"], t["bg"]) < ACCENT_MIN: bad.append(f"accent/bg {contrast(t['accent'], t['bg']):.1f}")
    if contrast(t["focus"], t["bg"]) < 3.0: bad.append(f"focus/bg {contrast(t['focus'], t['bg']):.1f}")
    return bad

def derive(accent: str, name: str = "custom", label: str = "My colours") -> dict:
    """Build a whole theme from one accent. Dark base unless the accent is very dark. The accent's lightness
    is nudged until it clears ACCENT_MIN on the chosen background, so every result passes check()."""
    h, l, s = _hls(accent)
    dark = l >= 0.30
    if dark:
        bg = _from_hls(h, 0.06, min(s, 0.35)); surface = _from_hls(h, 0.10, min(s, 0.30)); surface2 = _from_hls(h, 0.15, min(s, 0.28))
        text = _from_hls(h, 0.97, 0.20); muted = _from_hls(h, 0.78, 0.15)
    else:
        bg = _from_hls(h, 0.97, min(s, 0.25)); surface = "#FFFFFF"; surface2 = _from_hls(h, 0.92, min(s, 0.25))
        text = _from_hls(h, 0.08, 0.15); muted = _from_hls(h, 0.28, 0.12)
    acc = accent.upper(); step = 0.03 if dark else -0.03
    for _ in range(30):
        if contrast(acc, bg) >= ACCENT_MIN + 0.2: break
        h2, l2, s2 = _hls(acc); acc = _from_hls(h2, l2 + step, s2)
    acc2 = _from_hls((h + 0.5) % 1.0, 0.70 if dark else 0.35, max(0.45, s))
    t = {"name": name, "label": label, "mood": "Built from your colour",
         "bg": bg, "surface": surface, "surface2": surface2, "text": text, "muted": muted, "accent": acc, "accent2": acc2,
         "focus": acc, "focusInner": bg, "danger": "#F87171" if dark else "#B42318", "ok": "#34D399" if dark else "#15803D",
         "fontDisplay": "Outfit", "fontBody": "Inter", "radius": 12, "focusScale": 1.06, "glow": False, "heroGradient": dark}
    return t

def calm(t: dict) -> dict:
    """'Calm' motion: no glow, no hero gradient, minimal zoom on focus."""
    t = dict(t); t.update({"glow": False, "heroGradient": False, "focusScale": 1.02}); return t
