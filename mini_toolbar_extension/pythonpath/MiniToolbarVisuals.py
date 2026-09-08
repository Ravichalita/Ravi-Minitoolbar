"""Small, dependency-free SVG artwork for the native UNO controls.

All paths are original, use a 24-unit grid and rounded strokes. SVGs are
generated in memory so installed extensions need no writable asset directory.
"""

PATHS = {
    "Down": '<path d="M3 17 7.5 6 12 17M4.5 13h6M16 12h5"/>',
    "Up": '<path d="M3 17 7.5 6 12 17M4.5 13h6M16 12h5M18.5 9.5v5"/>',
    "Bold": '<path stroke-width="2.4" d="M7 5h6a3.5 3.5 0 0 1 0 7H7m0-7v14h6.5a3.5 3.5 0 0 0 0-7"/>',
    "Ital": '<path d="M10 5h8M6 19h8M14 5l-4 14"/>',
    "Undr": '<path d="M6 4v7a6 6 0 0 0 12 0V4M5 21h14"/>',
    "Strk": '<path d="M17 6.5C15.5 3 7 3.5 7 7.5c0 2.5 3 3 5 3.5m-6 6.5c2 4 11 3.5 11-1 0-2-2-3-4-3.5M4 12h16"/>',
    "Sup": '<path d="m4 10 8 10m0-10L4 20M16 5c0-3 5-3 5 0 0 2-5 3-5 5h5"/>',
    "Sub": '<path d="m4 4 8 10m0-10L4 14M16 15c0-3 5-3 5 0 0 2-5 3-5 5h5"/>',
    "Lft": '<path d="M4 5h16M4 10h10M4 15h16M4 20h10"/>',
    "Ctr": '<path d="M4 5h16M7 10h10M4 15h16M7 20h10"/>',
    "Rgt": '<path d="M4 5h16M10 10h10M4 15h16M10 20h10"/>',
    "Jst": '<path d="M4 5h16M4 10h16M4 15h16M4 20h16"/>',
    "Fcol": '<path d="m6 16 6-13 6 13M8 12h8"/>',
    "Hlit": '<path d="m7 14 8-10a2 2 0 0 1 3 0l2 2a2 2 0 0 1 0 3L10 17Zm0 0-3 4h6m3-10 5 5"/>',
    "Clr": '<path d="m4 13 9-9a2 2 0 0 1 3 0l5 5a2 2 0 0 1 0 3l-7 7H8l-4-4a1.5 1.5 0 0 1 0-2ZM9 8l9 9M13 20h8"/>',
}


def button_svg(name, foreground, background, pixels, marker=None, outline=None):
    """Return a rounded button face; the surrounding control stays native."""
    glyph = PATHS.get(name, PATHS["Lft"])
    ring = f' stroke="#{outline:06x}" stroke-width="1.3"' if outline is not None else ''
    indicator = ''
    if name in ("Fcol", "Hlit"):
        if marker is None:
            indicator = (f'<rect x="6" y="20" width="12" height="3" rx="1.5" '
                         f'fill="none" stroke="#{foreground:06x}" stroke-width=".8"/>'
                         f'<path d="m8 22 8-1" stroke="#{foreground:06x}" stroke-width=".8"/>')
        else:
            indicator = (f'<rect x="6" y="20" width="12" height="3" rx="1.5" '
                         f'fill="#{marker:06x}" stroke="#{foreground:06x}" stroke-width=".5"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{pixels}" height="{pixels}" viewBox="0 0 32 32">'
            f'<rect x="1" y="1" width="30" height="30" rx="7" fill="#{background:06x}"{ring}/>'
            f'<g transform="translate(5 5) scale(.9167)" fill="none" stroke="#{foreground:06x}" '
            f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{glyph}</g>'
            f'<g transform="translate(5 4) scale(.9167)">{indicator}</g></svg>').encode('utf-8')


def swatch_svg(color, border, background, pixels):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{pixels}" height="{pixels}" viewBox="0 0 24 24">'
            f'<rect width="24" height="24" fill="#{background:06x}"/>'
            f'<circle cx="12" cy="12" r="8.5" fill="#{color:06x}" stroke="#{border:06x}" stroke-width="1"/>'
            '</svg>').encode('utf-8')
