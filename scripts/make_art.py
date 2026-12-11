"""Draw one reusable picture per event category for the Taipei events site (original artwork)."""
import sys
from pathlib import Path

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
CATS = {  # base colour, darker colour
    "music": ("#8B4FD8", "#4A1F86"), "theatre": ("#D23A58", "#7A1229"), "dance": ("#C2409F", "#6E1659"),
    "family": ("#E07A1F", "#8C3F00"), "exhibition": ("#3A6FD8", "#163A86"), "festival": ("#C99212", "#6E4A00"),
    "market": ("#5A9A26", "#2A5208"), "nightlife": ("#5B4FD9", "#1E1A5E"), "sports": ("#1A86BC", "#07476A"),
    "talk": ("#169099", "#06474D"), "other": ("#857F76", "#3E3A35"),
}
W = "#FFFFFF"
ICON = {
 "music": f'''<g fill="{W}"><rect x="-30" y="-70" width="12" height="110" rx="3"/><rect x="42" y="-88" width="12" height="110" rx="3"/>
   <path d="M-30-70 L54-88 L54-62 L-30-44Z"/><ellipse cx="-44" cy="42" rx="28" ry="20" transform="rotate(-20 -44 42)"/>
   <ellipse cx="28" cy="24" rx="28" ry="20" transform="rotate(-20 28 24)"/></g>''',
 "theatre": f'''<path fill="{W}" d="M-70-70 Q0-95 70-70 Q78 10 40 55 Q0 92 -40 55 Q-78 10 -70-70Z"/>
   <g fill="none" stroke="#0000" /><path fill="CAT" d="M-44-28 q16-16 32 0 q-16 8 -32 0Z M12-28 q16-16 32 0 q-16 8 -32 0Z"/>
   <path fill="CAT" d="M-34 18 Q0 58 34 18 Q0 34 -34 18Z"/>''',
 "dance": f'''<g fill="none" stroke="{W}" stroke-width="12" stroke-linecap="round" stroke-linejoin="round">
   <path d="M0-40 L4 25 M-62-72 L-30-50 L0-40 L38-62 L70-92 M4 25 L-40 62 L-72 54 M4 25 L42 70"/></g>
   <circle cx="-8" cy="-72" r="18" fill="{W}"/>
   <path d="M-6 0 Q-60 40 -20 60 Q30 48 30 10Z" fill="{W}" opacity=".9"/>''',
 "family": f'''<g stroke="{W}" stroke-width="3" fill="none" opacity=".9"><path d="M-40-10 Q-30 40 0 90 M20-30 Q10 30 0 90 M62 0 Q40 50 0 90"/></g>
   <g fill="{W}"><ellipse cx="-40" cy="-48" rx="34" ry="40"/><ellipse cx="22" cy="-72" rx="34" ry="40" opacity=".92"/><ellipse cx="64" cy="-32" rx="30" ry="35" opacity=".85"/></g>''',
 "exhibition": f'''<rect x="-90" y="-72" width="180" height="140" rx="6" fill="none" stroke="{W}" stroke-width="12"/>
   <path d="M-74 54 L-22-14 L12 26 L36 0 L74 54Z" fill="{W}"/><circle cx="42" cy="-36" r="14" fill="{W}"/>''',
 "festival": f'''<g fill="{W}"><path d="M-38-80 h76 l14 110 q-52 22 -104 0Z"/><rect x="-26" y="34" width="52" height="10" rx="3"/></g>
   <g fill="{W}" opacity=".75"><path d="M-112-30 h30 l6 44 q-21 9 -42 0Z"/><path d="M84-60 h26 l5 38 q-18 8 -36 0Z"/></g>
   <path d="M0-50 v60 M-20-40 v40 M20-40 v40" stroke="CAT" stroke-width="5" opacity=".5"/>''',
 "market": f'''<g fill="{W}"><path d="M-100-60 h200 l-12 44 h-176Z"/><rect x="-86" y="-16" width="172" height="90" rx="4" opacity=".92"/></g>
   <g fill="CAT"><path d="M-60-60 h28 l-6 44 h-28Z M4-60 h28 l2 44 h-28Z M68-60 h28 l10 44 h-28Z"/>
   <rect x="-60" y="10" width="44" height="64" rx="3" opacity=".55"/><rect x="6" y="10" width="62" height="30" rx="3" opacity=".55"/></g>''',
 "nightlife": f'''<circle r="66" fill="{W}"/><g stroke="CAT" stroke-width="4" fill="none" opacity=".6">
   <path d="M-66 0 H66 M-58-30 H58 M-58 30 H58 M0-66 V66"/><ellipse rx="30" ry="66"/><ellipse rx="56" ry="66"/></g>
   <line x1="0" y1="-66" x2="0" y2="-110" stroke="{W}" stroke-width="4"/>
   <path fill="{W}" d="M96-60 l6 16 16 6 -16 6 -6 16 -6-16 -16-6 16-6Z M-104 40 l5 12 12 5 -12 5 -5 12 -5-12 -12-5 12-5Z"/>''',
 "sports": f'''<circle r="76" fill="{W}"/><g fill="none" stroke="CAT" stroke-width="6"><path d="M-76 0 H76 M0-76 V76"/>
   <path d="M-54-54 Q-18 0 -54 54 M54-54 Q18 0 54 54"/></g>''',
 "talk": f'''<path fill="{W}" d="M-100-70 h120 a18 18 0 0 1 18 18 v56 a18 18 0 0 1 -18 18 h-70 l-30 26 v-26 h-20 a18 18 0 0 1 -18-18 v-56 a18 18 0 0 1 18-18Z"/>
   <path fill="{W}" opacity=".75" d="M10-6 h86 a16 16 0 0 1 16 16 v44 a16 16 0 0 1 -16 16 h-6 v22 l-26-22 h-54 a16 16 0 0 1 -16-16 v-44 a16 16 0 0 1 16-16Z"/>
   <g fill="CAT"><circle cx="-62" cy="-24" r="7"/><circle cx="-40" cy="-24" r="7"/><circle cx="-18" cy="-24" r="7"/></g>''',
 "other": f'''<path fill="{W}" d="M0-86 L20-26 L82-26 L32 10 L52 70 L0 34 L-52 70 L-32 10 L-82-26 L-20-26Z"/>''',
}
# Taipei skyline with Taipei 101, drawn on the bottom edge
SKY = ("M0 400 V352 h40 v-18 h30 v26 h26 v-40 h34 v30 h22 v-22 h30 v38 h20 v-56 h28 v44 h24 "
       "v-30 h30 v40 h16 V300 h6 v-10 h4 v-12 h4 v-24 h2 v-30 h2 v30 h2 v24 h4 v12 h4 v10 h6 V360 "
       "h20 v-38 h32 v28 h26 v-48 h30 v54 h24 v-26 h34 v34 h22 v-20 h40 V400Z")
for cat, (c1, c2) in CATS.items():
    icon = ICON[cat].replace("CAT", c2)
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 400" width="640" height="400">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient>
<radialGradient id="h" cx=".3" cy=".2" r=".8"><stop offset="0" stop-color="#fff" stop-opacity=".28"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient></defs>
<rect width="640" height="400" fill="url(#g)"/><rect width="640" height="400" fill="url(#h)"/>
<g fill="#fff" opacity=".08"><circle cx="560" cy="70" r="120"/><circle cx="60" cy="330" r="90"/></g>
<path d="{SKY}" fill="#000" opacity=".18"/>
<g transform="translate(320 185)">{icon}</g>
</svg>'''
    (OUT / f"{cat}.svg").write_text(svg)
print("ok", len(CATS))
