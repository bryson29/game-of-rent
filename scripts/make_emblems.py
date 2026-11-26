"""Draw the emblems of the site as original SVG files in assets/emblems/ (handoff 05, step 4).

  one shield per factor (key over a house, castle keep, stack of coins, hammer and anvil, lightning bolt, rising banner,
  hearth, three towers), plus crossed swords (the compare page) and a castle silhouette (the welcome banner).

Everything is drawn here from plain shapes, so the art is original to this site. The shield color of each factor is the
factor's chart color (charts.PALETTE), so an emblem, a legend swatch and a chart bar always agree.

  .venv/bin/python -I -B scripts/make_emblems.py
"""
import sys
from pathlib import Path

C = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(C))
import charts  # noqa: E402

OUT = C / "assets" / "emblems"
INK, PARCH, GOLD, GOLD_D, STONE = "#2B2118", "#F7EED8", "#E2B93B", "#B88A1A", "#D9CBA3"
SHIELD = "M8 8 H92 V60 C92 92 68 110 50 117 C32 110 8 92 8 60 Z"
INNER = "M14 14 H86 V59 C86 87 65 103 50 109 C35 103 14 87 14 59 Z"


def st(fill, w=1.6):
    return f'fill="{fill}" stroke="{INK}" stroke-width="{w}" stroke-linejoin="round"'


def shield(color, charge):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 125" width="100" height="125" role="img">'
            f'<path d="{SHIELD}" fill="{color}" stroke="{INK}" stroke-width="3.5" stroke-linejoin="round"/>'
            f'<path d="{INNER}" fill="none" stroke="{GOLD}" stroke-width="1.6"/>{charge}</svg>')


def merlons(x, y, w, n, h=7):
    """n square teeth along the top of a wall that starts at x with width w (top edge at y)."""
    step = w / (2 * n - 1)
    return "".join(f'<rect x="{x + 2 * i * step:.1f}" y="{y - h}" width="{step:.1f}" height="{h + 0.5}" {st(PARCH, 1.3)}/>' for i in range(n))


def coin(cx, y, rx=14, ry=5, h=6):
    return (f'<ellipse cx="{cx}" cy="{y + h}" rx="{rx}" ry="{ry}" {st(GOLD_D, 1.3)}/><rect x="{cx - rx}" y="{y}" width="{2 * rx}" height="{h}" fill="{GOLD_D}"/>'
            f'<line x1="{cx - rx}" y1="{y}" x2="{cx - rx}" y2="{y + h}" stroke="{INK}" stroke-width="1.3"/><line x1="{cx + rx}" y1="{y}" x2="{cx + rx}" y2="{y + h}" stroke="{INK}" stroke-width="1.3"/>'
            f'<ellipse cx="{cx}" cy="{y}" rx="{rx}" ry="{ry}" {st(GOLD, 1.3)}/>')


CHARGES = {
    # a key over a house
    "rent_burden": (
        f'<polygon points="26,70 50,50 74,70" {st(PARCH)}/><rect x="33" y="70" width="34" height="26" {st(PARCH)}/>'
        f'<rect x="44" y="80" width="12" height="16" {st("#8B1E1E", 1.4)}/>'
        f'<circle cx="34" cy="34" r="8" fill="none" stroke="{INK}" stroke-width="7.5"/><circle cx="34" cy="34" r="8" fill="none" stroke="{GOLD}" stroke-width="4.5"/>'
        f'<rect x="41" y="31.5" width="34" height="5.5" {st(GOLD, 1.4)}/><rect x="62" y="37" width="5" height="8" {st(GOLD, 1.4)}/><rect x="70" y="37" width="5" height="6" {st(GOLD, 1.4)}/>'),
    # a castle keep
    "finance_jobs": (
        f'{merlons(32, 46, 36, 4)}<rect x="32" y="46" width="36" height="50" {st(PARCH)}/>'
        f'<path d="M43 96 V82 a7 7 0 0 1 14 0 V96 Z" {st(INK, 1.3)}/><rect x="38" y="56" width="4.5" height="12" {st(INK, 1)}/><rect x="57.5" y="56" width="4.5" height="12" {st(INK, 1)}/>'
        f'<line x1="32" y1="72" x2="68" y2="72" stroke="{INK}" stroke-width="1.2"/>'),
    # a stack of gold coins
    "finance_pay": (
        coin(35, 88) + coin(35, 81) + coin(35, 74) + coin(35, 67) + coin(65, 88) + coin(65, 81) + coin(65, 74) + f'<ellipse cx="50" cy="50" rx="13" ry="13" {st(GOLD, 1.6)}/><text x="50" y="56" font-size="18" font-family="serif" font-weight="bold" text-anchor="middle" fill="{INK}">$</text>'),
    # a hammer and an anvil
    "unemployment": (
        f'<path d="M22 60 H80 L70 71 H62 V79 H72 V89 H32 V79 H42 V71 H33 Z" {st(PARCH)}/><line x1="28" y1="64" x2="76" y2="64" stroke="{INK}" stroke-width="1.1"/>'
        f'<g transform="rotate(38 50 42)"><rect x="47" y="20" width="6.5" height="40" {st("#8A5A2B", 1.4)}/><rect x="36" y="14" width="28" height="12" {st(STONE, 1.6)}/></g>'),
    # a plain shield with a lightning bolt
    "disaster_risk": f'<polygon points="58,22 36,63 49,63 41,98 66,54 52,54" {st(GOLD, 1.8)}/>',
    # a banner rising on a pole
    "growth": (
        f'<path d="M30 98 H62" stroke="{INK}" stroke-width="5" stroke-linecap="round"/><path d="M30 98 H62" stroke="{PARCH}" stroke-width="2.4" stroke-linecap="round"/>'
        f'<rect x="38" y="22" width="4.5" height="76" {st(PARCH, 1.4)}/><circle cx="40.2" cy="20" r="3.8" {st(GOLD, 1.3)}/>'
        f'<path d="M42.5 28 H76 L67 41 L76 54 H42.5 Z" {st(GOLD, 1.6)}/><path d="M50 47 L59 36 L68 47" fill="none" stroke="{INK}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>'),
    # a hearth
    "home_distance": (
        f'<rect x="24" y="36" width="52" height="8" {st(PARCH, 1.5)}/><rect x="28" y="44" width="44" height="52" {st(STONE, 1.5)}/>'
        f'<path d="M37 96 V70 a13 13 0 0 1 26 0 V96 Z" {st(INK, 1.4)}/>'
        f'<path d="M50 94 C40 90 42 80 49 70 C50 76 53 78 56 82 C60 86 58 94 50 94 Z" {st("#E8872A", 1.2)}/><path d="M50 94 C45 91 46 86 50 81 C52 85 55 87 54 91 C54 93 52 94 50 94 Z" {st(GOLD, 1)}/>'
        f'<line x1="28" y1="58" x2="72" y2="58" stroke="{INK}" stroke-width="1"/><line x1="28" y1="70" x2="37" y2="70" stroke="{INK}" stroke-width="1"/><line x1="63" y1="70" x2="72" y2="70" stroke="{INK}" stroke-width="1"/>'),
    # three towers
    "place_size": (
        f'{merlons(22, 62, 16, 2, 6)}<rect x="22" y="62" width="16" height="34" {st(PARCH)}/>'
        f'{merlons(62, 62, 16, 2, 6)}<rect x="62" y="62" width="16" height="34" {st(PARCH)}/>'
        f'{merlons(40, 42, 20, 3, 7)}<rect x="40" y="42" width="20" height="54" {st(PARCH)}/>'
        f'<rect x="48" y="52" width="4" height="10" {st(INK, 1)}/><rect x="28.5" y="72" width="3.5" height="9" {st(INK, 1)}/><rect x="68" y="72" width="3.5" height="9" {st(INK, 1)}/>'
        f'<path d="M45 96 V84 a5 5 0 0 1 10 0 V96 Z" {st(INK, 1.2)}/>'),
}


def crossed_swords():
    sword = (f'<polygon points="57,4 63,4 64,60 50,60" fill="none"/>'
             f'<path d="M60 4 L64.5 12 V64 H55.5 V12 Z" {st("#D5DBE2", 1.6)}/><line x1="60" y1="12" x2="60" y2="62" stroke="{INK}" stroke-width="1"/>'
             f'<rect x="45" y="64" width="30" height="6" rx="2" {st(GOLD, 1.6)}/><rect x="57.5" y="70" width="5" height="15" {st("#8B1E1E", 1.4)}/><circle cx="60" cy="89" r="4.6" {st(GOLD, 1.5)}/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120" width="120" height="120" role="img"><g transform="rotate(40 60 60)">{sword}</g>'
            f'<g transform="rotate(-40 60 60)">{sword}</g></svg>')


def castle_silhouette():
    """A wide castle skyline, one flat color, to sit behind the title of the welcome banner."""
    parts = ['<rect x="0" y="62" width="520" height="38"/>']
    for x, w, h in ((10, 34, 56), (70, 26, 40), (130, 40, 72), (200, 30, 46), (262, 44, 80), (330, 30, 46), (390, 40, 68), (450, 36, 52)):
        top = 100 - h - 2
        parts.append(f'<rect x="{x}" y="{top}" width="{w}" height="{h + 2}"/>')
        n = max(2, int(w // 12))
        step = w / (2 * n - 1)
        for i in range(n):
            parts.append(f'<rect x="{x + 2 * i * step:.1f}" y="{top - 7}" width="{step:.1f}" height="8"/>')
    for x, w, h, pole in ((130, 40, 72, 18), (262, 44, 80, 22), (390, 40, 68, 16)):          # a flagpole on the three tallest towers
        parts.append(f'<rect x="{x + w / 2 - 1:.1f}" y="{100 - h - 2 - 7 - pole}" width="2" height="{pole}"/>')
    for x in range(0, 520, 20):
        parts.append(f'<rect x="{x}" y="55" width="11" height="8"/>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 520 100" preserveAspectRatio="xMidYMax slice" fill="#E9D8A6">{"".join(parts)}</svg>'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for key, charge in CHARGES.items():
        (OUT / f"{key}.svg").write_text(shield(charts.PALETTE[key], charge), encoding="utf-8")
    (OUT / "crossed_swords.svg").write_text(crossed_swords(), encoding="utf-8")
    (OUT / "castle.svg").write_text(castle_silhouette(), encoding="utf-8")
    print("wrote", ", ".join(sorted(p.name for p in OUT.glob("*.svg"))))


if __name__ == "__main__":
    main()
