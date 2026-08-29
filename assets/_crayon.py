"""Three crayon-drawing header options for the ketchup repo.

Crayon look comes from three things stacked: a paper-grain background, a
displacement filter that makes every straight line wobble the way a hand does,
and strokes with round caps and rough opacity so colour sits unevenly. The
lettering is Comic Sans on purpose.
"""
from pathlib import Path

W, H = 1280, 400

DEFS = """
  <filter id="crayon" x="-15%" y="-15%" width="130%" height="130%">
    <feTurbulence type="fractalNoise" baseFrequency="0.045" numOctaves="4" seed="{seed}" result="n"/>
    <feDisplacementMap in="SourceGraphic" in2="n" scale="7" xChannelSelector="R" yChannelSelector="G"/>
  </filter>
  <filter id="wax" x="-10%" y="-10%" width="120%" height="120%">
    <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="3" seed="{seed}" result="g"/>
    <feColorMatrix in="g" type="saturate" values="0"/>
    <feComponentTransfer result="grain"><feFuncA type="linear" slope="0.5"/></feComponentTransfer>
    <feComposite in="SourceGraphic" in2="grain" operator="in"/>
  </filter>
  <filter id="paper">
    <feTurbulence type="fractalNoise" baseFrequency="0.8" numOctaves="5" seed="7"/>
    <feColorMatrix type="saturate" values="0"/>
    <feComponentTransfer><feFuncA type="linear" slope="0.14"/></feComponentTransfer>
  </filter>
"""

HEAD = ('<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        'viewBox="0 0 {w} {h}"><defs>{defs}</defs>'
        '<rect width="{w}" height="{h}" fill="#fffdf5"/>'
        '<rect width="{w}" height="{h}" filter="url(#paper)" opacity="0.9"/>')


def word(x, y, size, fill, text, rot=0, weight="bold"):
    """Hand-lettered text: every letter nudged and tilted, as a child writes."""
    import random
    random.seed(len(text) * 13 + int(x))
    out = [f'<g transform="rotate({rot} {x} {y})" filter="url(#crayon)">']
    cx = x
    for ch in text:
        dy = random.uniform(-size * .07, size * .07)
        dr = random.uniform(-7, 7)
        out.append(f'<text x="{cx:.0f}" y="{y + dy:.0f}" font-family="Comic Sans MS, cursive" '
                   f'font-size="{size}" font-weight="{weight}" fill="{fill}" '
                   f'transform="rotate({dr:.1f} {cx:.0f} {y:.0f})">{ch}</text>')
        cx += size * (0.34 if ch == "i" else 0.62)
    out.append("</g>")
    return "".join(out), cx


def bottle(x, y, s, label="Ketchy", cap="#f2c230"):
    """A wobbly ketchup bottle with googly eyes, a grin and a little apron."""
    return f'''<g transform="translate({x} {y}) scale({s})" filter="url(#crayon)">
      <path d="M-52 -110 q52 -26 104 0 l10 44 q22 30 22 74 v150 q0 26 -28 26 h-112
               q-28 0 -28 -26 v-150 q0 -44 22 -74 z"
            fill="#ef3b2d" stroke="#b3251c" stroke-width="7" stroke-linejoin="round"/>
      <rect x="-24" y="-150" width="48" height="44" rx="8" fill="{cap}" stroke="#a8801a" stroke-width="7"/>
      <path d="M-28 34 q28 -12 56 0" stroke="#fffdf5" stroke-width="6" fill="none"/>
      <path d="M-32 36 q32 -12 64 0 l6 22 q15 11 15 31 v48 q0 12 -13 12 h-80
               q-13 0 -13 -12 v-48 q0 -20 15 -31 z"
            fill="#fffdf5" stroke="#b3251c" stroke-width="6" stroke-linejoin="round"/>
      <path d="M-48 72 h15 M48 72 h-15" stroke="#fffdf5" stroke-width="7" stroke-linecap="round"/>
      <text x="0" y="112" text-anchor="middle" font-family="Comic Sans MS, cursive"
            font-size="27" font-weight="bold" fill="#b3251c">{label}</text>
      <circle cx="-22" cy="-42" r="19" fill="#fff" stroke="#333" stroke-width="5"/>
      <circle cx="24" cy="-42" r="19" fill="#fff" stroke="#333" stroke-width="5"/>
      <circle cx="-16" cy="-36" r="8" fill="#222"/><circle cx="30" cy="-36" r="8" fill="#222"/>
      <path d="M-26 -4 q26 26 52 0" stroke="#333" stroke-width="6" fill="none" stroke-linecap="round"/>
    </g>'''


def squirt(pts, color="#ef3b2d", w=17, amp=46):
    """A wobbling squeeze line. The control point is thrown well clear of the
    segment, alternating side to side — control points strung along the line
    itself just draw a straight line with extra steps."""
    d = [f"M{pts[0][0]} {pts[0][1]}"]
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2 + (amp if i % 2 == 0 else -amp)
        d.append(f"Q{cx:.0f} {cy:.0f} {x1} {y1}")
    d = " ".join(d)
    return (f'<path d="{d}" stroke="{color}" stroke-width="{w}" fill="none" '
            f'stroke-linecap="round" filter="url(#crayon)" opacity="0.92"/>')


def blob(x, y, r, color="#ef3b2d"):
    return (f'<ellipse cx="{x}" cy="{y}" rx="{r}" ry="{r*0.72:.0f}" fill="{color}" '
            f'filter="url(#crayon)" opacity="0.9"/>')


def build(n: int) -> str:
    defs = DEFS.format(seed=n * 5 + 2)
    svg = [HEAD.format(w=W, h=H, defs=defs)]

    if n == 1:
        # Bottle at left, big word, squirt underlining it.
        svg.append(bottle(180, 176, 0.92, "Ketchy"))
        t, _ = word(370, 210, 118, "#ef3b2d", "ketchup")
        svg.append(t)
        svg.append(squirt([(360, 272), (600, 272), (840, 272), (1080, 272), (1200, 272)],
                          amp=40))
        t2, _ = word(392, 322, 44, "#2f9e44", "catch up. get it?")
        svg.append(t2)

    elif n == 2:
        # Word centred, bottle squirting in from the right, blobs everywhere.
        for (x, y, r, c) in [(120, 330, 26, "#ef3b2d"), (1140, 96, 20, "#ef3b2d"),
                             (86, 108, 16, "#f2c230"), (1206, 320, 22, "#f2c230")]:
            svg.append(blob(x, y, r, c))
        t, _ = word(150, 200, 132, "#ef3b2d", "ketchup")
        svg.append(t)
        t2, _ = word(160, 296, 40, "#2f9e44", "catch up. get it?")
        svg.append(t2)
        svg.append(bottle(1090, 172, 0.80, "!", "#f2c230"))
        svg.append(squirt([(1010, 130), (900, 130), (800, 130), (730, 130)],
                          "#ef3b2d", 15, amp=34))

    else:
        # Three little bottles in a row = three sessions, one speech bubble.
        t, _ = word(60, 118, 92, "#ef3b2d", "ketchup", rot=-3)
        svg.append(t)
        t2, _ = word(66, 172, 32, "#555", "one session knows what the others heard")
        svg.append(t2)
        for i, (lbl, tilt) in enumerate([("api", -6), ("web", 3), ("infra", -2)]):
            x = 250 + i * 330
            svg.append(f'<g transform="rotate({tilt} {x} 292)">'
                       + bottle(x, 292, 0.52, lbl) + "</g>")
        svg.append(squirt([(200, 214), (450, 214), (700, 214), (950, 214), (1190, 214)],
                          "#ef3b2d", 13, amp=30))
        svg.append('<g filter="url(#crayon)">'
                   '<path d="M980 60 q120 -20 210 10 q30 40 -10 74 q-90 22 -186 4 '
                   'l-30 34 l2 -40 q-30 -46 14 -82 z" fill="#fffdf5" stroke="#3a7ac2" '
                   'stroke-width="6"/></g>')
        t3, _ = word(1000, 116, 30, "#3a7ac2", "oh THAT bug")
        svg.append(t3)

    svg.append("</svg>")
    return "".join(svg)


for i in (1, 2, 3):
    Path(f"header-{i}.svg").write_text(build(i))
    print("wrote", f"header-{i}.svg")
