"""Illustrations of the sample mother's album (mb360.persona). Drawn here, no real ultrasound or photograph (hard rule 3)."""


def _frame(body: str, defs: str = "") -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 400" width="800" height="800">'
            f'<defs>{defs}</defs>{body}</svg>')


def ultrasound(week: int, curl: float = 0) -> str:
    defs = ('<radialGradient id="f" cx="50%" cy="8%" r="95%"><stop offset="0" stop-color="#5A6A70"/><stop offset=".6" stop-color="#2E3A3F"/>'
            '<stop offset="1" stop-color="#1A2225"/></radialGradient>'
            '<filter id="n" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="4"/>'
            '<feColorMatrix values="0 0 0 0 1 0 0 0 0 1 0 0 0 0 1 0 0 0 .55 0"/><feComposite in2="SourceGraphic" operator="in"/></filter>'
            '<radialGradient id="b" cx="45%" cy="40%" r="70%"><stop offset="0" stop-color="#E4EBED"/><stop offset="1" stop-color="#6F7F86"/></radialGradient>')
    fan = "M200 40 L372 300 A210 210 0 0 1 28 300 Z"
    baby = (f'<g transform="rotate({curl} 200 215)"><ellipse cx="160" cy="185" rx="50" ry="44" fill="url(#b)"/>'
            '<path d="M200 200c38-8 72 12 76 50 3 30-24 50-58 44-34-5-58-30-54-60z" fill="url(#b)" opacity=".92"/>'
            '<path d="M250 285c18 6 30 18 24 28M205 290c-6 14-18 22-30 18" stroke="#AEBBC0" stroke-width="10" stroke-linecap="round" fill="none"/></g>')
    ticks = "".join(f'<path d="M386 {y}h-{10 if i % 2 else 16}"/>' for i, y in enumerate(range(70, 350, 28)))
    return _frame(f'<rect width="400" height="400" fill="#10171A"/><path d="{fan}" fill="url(#f)"/><path d="{fan}" filter="url(#n)" opacity=".5"/>{baby}'
                  f'<text x="16" y="30" font-family="Roboto,Arial,sans-serif" font-size="16" fill="#B4C0C4">TCI · SA {week}W</text>'
                  f'<g stroke="#7F8F95" stroke-width="2">{ticks}</g>', defs)


def keepsake(background: str, ink: str, drawing: str) -> str:
    """Keep the motif inside the portrait crop of the diary photo stack."""
    return _frame(f"""
    <rect width="400" height="400" fill="{background}"/>
    <path d="M0 331Q71 302 193 334T400 309V400H0Z" fill="#fff" opacity=".4"/>
    <path d="M0 358Q90 326 206 353T400 333V400H0Z" fill="#fff" opacity=".7"/>
    <circle cx="200" cy="190" r="128" fill="#fff" opacity=".78"/>
    <g stroke="{ink}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round" fill="none">
      {drawing}
    </g>""")


def keepsake_clock() -> str:
    return keepsake("#FFE0E4", "#CC596D", """
    <circle cx="200" cy="190" r="74" fill="#FFEEF0"/>
    <path d="M181 101h38M200 101v15M249 134l13-14M200 137v7M200 236v7M147 190h7M246 190h7"/>
    <path d="M165 170l35 20 30-35"/>
    <circle cx="200" cy="190" r="6" fill="#CC596D" stroke="none"/>
    <path d="M205 210c-12-15-31 3 0 21 31-18 12-36 0-21Z" fill="#F9A1AA" stroke="none"/>""")


def keepsake_baby() -> str:
    return keepsake("#FFE0CA", "#CE683D", """
    <circle cx="200" cy="190" r="86"/>
    <circle cx="220" cy="174" r="61" fill="#FFD9BC" stroke="none"/>
    <path d="M232 211c31-20 23-68-14-70-26-2-43 23-35 46l-6 9 12 3 6 10
             M232 211c3 31-36 48-60 30-10-7-15-18-18-30-4-13 12-18 17-6l7 12
             M178 217q11-12 25-4M192 185q4 4 8 0M196 211q-7 9 5 13l12-3"/>
    <path d="M140 160q12-23 32-30M260 219q-6 14-19 22" stroke-width="4"/>""")


def bump() -> str:
    return keepsake("#DDF2E5", "#247859", """
    <circle cx="211" cy="234" r="55" fill="#BFE8CE" stroke="none"/>
    <path d="M166 155c-23-19-18-55 8-66 29-12 57 10 55 40-1 17-9 25-5 36
             M162 111q19 17 42 22c-1 21-17 37-31 29l-7-7
             M190 161q-1 11-17 22c-11 8-13 18-11 28
             M222 160c23 9 27 26 19 45 30 19 27 55-1 72
             M162 213c-16 19-15 40-5 58
             M185 202c-11 14-12 32 0 46 10 12 26 18 44 16
             M157 250q15 34 69 22M238 202q-21-16-45-6"/>
    <path d="M218 224c-14-18-37 4 0 26 37-22 14-44 0-26Z" fill="#4EAB7D" stroke="none"/>""")


def hands(bg: str = "#DCEBE1") -> str:
    return _frame(f'<rect width="400" height="400" fill="{bg}"/><circle cx="200" cy="240" r="130" fill="#BFE5C9"/>'
                  '<path d="M60 400c10-70 50-110 110-120 20-3 34 10 30 26-3 12-16 18-40 22 40 0 50 24 30 72z" fill="#F2C9A8"/>'
                  '<path d="M340 400c-10-70-50-110-110-120-20-3-34 10-30 26 3 12 16 18 40 22-40 0-50 24-30 72z" fill="#E6B48F"/>'
                  '<path d="M200 176c-12-26-58-18-58 18 0 38 58 72 58 72s58-34 58-72c0-36-46-44-58-18z" fill="#00A651"/>'
                  '<path d="M200 200c-6-12-26-8-26 8 0 16 26 32 26 32s26-16 26-32c0-16-20-20-26-8z" fill="#fff"/>')


def park(bg: str = "#CDEBF3") -> str:
    return _frame(f'<rect width="400" height="400" fill="{bg}"/><circle cx="310" cy="84" r="40" fill="#FFD27A"/>'
                  '<path d="M0 270c80-50 150-50 220-20s120 20 180-10v160H0z" fill="#8FD6A2"/><path d="M0 320c100-40 220-30 400-10v90H0z" fill="#48D07C"/>'
                  '<rect x="92" y="170" width="16" height="110" fill="#8A5A3C"/><circle cx="100" cy="146" r="56" fill="#00A651"/><circle cx="62" cy="176" r="34" fill="#48D07C"/>'
                  '<circle cx="136" cy="178" r="32" fill="#48D07C"/><circle cx="262" cy="232" r="16" fill="#F2C9A8"/><path d="M246 252c-8 20-12 50-14 80h60c2-16 6-26 10-36 6-18-6-30-22-34-6-2-8-6-8-10z" fill="#F66A0B"/>')


def clothes(bg: str = "#F6EBC9") -> str:
    return _frame(f'<rect width="400" height="400" fill="{bg}"/><path d="M40 90h320" stroke="#B9A77C" stroke-width="5"/>'
                  '<path d="M130 92l-46 34 22 34 18-12v96h100v-96l18 12 22-34-46-34c-8 22-20 30-44 30s-36-8-44-30z" fill="#7FCFA4"/>'
                  '<circle cx="174" cy="176" r="8" fill="#fff"/><circle cx="174" cy="204" r="8" fill="#fff"/>'
                  '<path d="M286 92l-14 44 10 8v60h44v-60l10-8-14-44c-4 10-10 14-18 14s-14-4-18-14z" fill="#F7B38A"/>'
                  '<path d="M104 300c0-18 20-30 40-30s40 12 40 30-18 22-40 22-40-4-40-22zM216 300c0-18 20-30 40-30s40 12 40 30-18 22-40 22-40-4-40-22z" fill="#fff"/>')


def flowers(bg: str = "#F6DCE3") -> str:
    def f(x, y, c):
        petals = "".join(f'<circle cx="{x + dx}" cy="{y + dy}" r="20" fill="{c}"/>' for dx, dy in ((0, -22), (21, -7), (13, 18), (-13, 18), (-21, -7)))
        return petals + f'<circle cx="{x}" cy="{y}" r="13" fill="#FFD27A"/>'
    return _frame(f'<rect width="400" height="400" fill="{bg}"/><path d="M200 400V210M120 400V250M280 400V240" stroke="#00A651" stroke-width="8"/>'
                  f'{f(200, 170, "#F66A0B")}{f(116, 226, "#fff")}{f(284, 214, "#E86A92")}')


# Synthetic illustrations for the demo, not diagnostic ultrasound images.
FILES = {"us-31.svg": lambda: ultrasound(31, 8), "us-36.svg": lambda: ultrasound(36, -6),"us-24.svg": lambda: ultrasound(24), "us-21.svg": lambda: ultrasound(21, -8), "us-20.svg": lambda: ultrasound(20, -8), "us-16.svg": lambda: ultrasound(16, 6),
         "us-12.svg": lambda: ultrasound(12, -14), "us-8.svg": lambda: ultrasound(8, 10), "us-7.svg": lambda: ultrasound(7, 10),
         # Preserve the file references already stored in demo diaries.
         "bump-1.svg": keepsake_baby, "bump-2.svg": keepsake_clock, "bump-3.svg": bump,
         "hands.svg": hands, "park.svg": park, "clothes.svg": clothes, "flowers.svg": flowers}
