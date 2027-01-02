from fasthtml.common import Link, NotStr, Style

# Settings > Appearance > Fonts: the text and heading typefaces, as font
# stacks of fonts already on readers' devices (modernfontstacks.com) - no
# web font downloads, so nothing to wait for and nothing sent to a font
# service. "" keeps the theme's own.

# name: (label, stack)
STACKS = {
    "transitional": ("Transitional serif - Charter, Cambria",
                     "Charter, 'Bitstream Charter', 'Sitka Text', Cambria, serif"),
    "old-style": ("Old-style serif - Iowan, Palatino",
                  "'Iowan Old Style', 'Palatino Linotype', 'URW Palladio L', P052, serif"),
    "humanist": ("Humanist sans - Seravek, Gill Sans, Calibri",
                 "Seravek, 'Gill Sans Nova', Ubuntu, Calibri, 'DejaVu Sans', source-sans-pro, sans-serif"),
    "geometric": ("Geometric sans - Avenir, Montserrat",
                  "Avenir, Montserrat, Corbel, 'URW Gothic', source-sans-pro, sans-serif"),
    "neo-grotesque": ("Neo-grotesque - Inter, Roboto, Helvetica",
                      "Inter, Roboto, 'Helvetica Neue', 'Arial Nova', 'Nimbus Sans', Arial, sans-serif"),
    "rounded": ("Rounded - Quicksand, Arial Rounded",
                "ui-rounded, 'Hiragino Maru Gothic ProN', Quicksand, Comfortaa, Manjari, 'Arial Rounded MT', "
                "'Arial Rounded MT Bold', Calibri, source-sans-pro, sans-serif"),
    "slab": ("Slab serif - Rockwell, Roboto Slab",
             "Rockwell, 'Rockwell Nova', 'Roboto Slab', 'DejaVu Serif', 'Sitka Small', serif"),
    "monospace": ("Monospace - Cascadia, Menlo, Consolas",
                  "ui-monospace, 'Cascadia Code', 'Source Code Pro', Menlo, Consolas, 'DejaVu Sans Mono', monospace"),
    "system": ("System UI - the device's own",
               "system-ui, sans-serif"),
    "classical-humanist": ("Classical humanist - Optima, Candara",
                           "Optima, Candara, 'Noto Sans', source-sans-pro, sans-serif"),
    "industrial": ("Industrial - Bahnschrift, DIN",
                   "Bahnschrift, 'DIN Alternate', 'Franklin Gothic Medium', 'Nimbus Sans Narrow', sans-serif-condensed, "
                   "sans-serif"),
    "antique": ("Antique - Bookman, Georgia",
                "Superclarendon, 'Bookman Old Style', 'URW Bookman', 'URW Bookman L', 'Georgia Pro', Georgia, serif"),
    "didone": ("Didone - Didot, Bodoni",
               "Didot, 'Bodoni MT', 'Noto Serif Display', 'URW Palladio L', P052, Sylfaen, serif"),
    "monospace-slab": ("Monospace slab - Courier",
                       "'Nimbus Mono PS', 'Courier New', monospace"),
    "handwritten": ("Handwritten - Segoe Print, Bradley Hand",
                    "'Segoe Print', 'Bradley Hand', Chilanka, TSCu_Comic, casual, cursive"),
}

# how the picker groups them
GROUPS = (("Serif", ("transitional", "old-style", "antique", "didone", "slab")),
          ("Sans-serif", ("system", "neo-grotesque", "humanist", "classical-humanist", "geometric", "rounded",
                          "industrial")),
          ("Other", ("monospace", "monospace-slab", "handwritten")))


# What a font looks like it's set at is the height of its small letters,
# not its size: Charter or Palatino at 16px read a size smaller than the
# system font beside it (x-height 0.46 against 0.54). font-size-adjust
# sizes every stack to this x-height - the system fonts' own, 0.50-0.54 -
# so whichever is chosen reads the same size as the default.
X_HEIGHT = 0.53


# the admin is a tool and keeps its own font - only the editor's preview
# shows the site's, so it looks as the post will
PREVIEW = (".editor-preview", ".editor-preview-side")
# the site's font when none is chosen (the theme's own)
DEFAULT = "var(--font-sans)"

# The admin's font: Inter (SIL Open Font License), served from here. Under
# a name of its own, so a site whose fonts list Inter never fetches it -
# public pages use only fonts readers already have. A language Inter's two
# files don't cover keeps the device's font. The ranges are Fontsource's,
# the files too (static/fonts/, version 6.0.3): the browser fetches the
# extra one only for a letter the main one doesn't have - which is last,
# as the last wins for what both have, such as a space.
ADMIN_FONT = "'Soloblog Inter', " + DEFAULT
_INTER = {
    "latin-ext": ("U+0, U+20, U+A0, U+100-130, U+132-148, U+14A-151, U+154-1C3, U+1C5-254, U+256-27B, "
                  "U+27E-284, U+286-290, U+292-2A4, U+2A6-2BA, U+2BC-2C5, U+2C7-2CC, U+2CE-2D7, U+2DD-301, "
                  "U+303-304, U+306-309, U+30C, U+30F, U+31B, U+323, U+326, U+328, U+1D00, U+1D0D, U+1D1B, "
                  "U+1D43, U+1D47-1D49, U+1D4D, U+1D4F-1D50, U+1D52, U+1D56-1D58, U+1D5B, U+1D62-1D65, "
                  "U+1D9C, U+1DA0, U+1DBB, U+1DBF, U+1E00-1E9B, U+1E9D-1E9F, U+1EF2-1EFF, U+2020, "
                  "U+20A0-20AB, U+20AD-20AF, U+20B1-20B5, U+20B8-20BA, U+20BC-20BF, U+2113, U+2C7C, U+2C7F, "
                  "U+A7FF"),
    "latin": ("U+0, U+20-7E, U+A0-AC, U+AE-FF, U+131, U+152-153, U+1D5-1D8, U+1DB-1DC, U+1DE-1DF, "
              "U+1FA-1FB, U+22A-22D, U+2BB-2BC, U+2C6, U+2DA, U+2DC, U+300-304, U+308-30A, U+323, U+327, "
              "U+1E08-1E09, U+1E2E-1E2F, U+1E4C-1E4F, U+1EA0-1EA1, U+1EA4-1EAD, U+1EB8-1EB9, "
              "U+1EBE-1EC7, U+1ECC-1ECD, U+1ED0-1ED9, U+2002, U+2009, U+200B, U+2010-2014, U+2018-201A, "
              "U+201C-201E, U+2022, U+2026, U+202F, U+2032-2033, U+2039-203A, U+2044, U+20AC, U+2122, "
              "U+2191, U+2193, U+2212, U+FEFF"),
}
_FACES = "\n".join(
    f"@font-face {{ font-family: 'Soloblog Inter'; font-weight: 100 900; font-display: swap; "
    f"src: url(/static/fonts/inter-{part}.woff2) format('woff2'); unicode-range: {letters}; }}"
    for part, letters in _INTER.items())


def admin_head():
    """The admin's font, fetched with the page so its words don't change
    shape a moment after they show."""
    return (Link(rel="preload", href="/static/fonts/inter-latin.woff2", **{"as": "font"}, type="font/woff2", crossorigin=True),
            Style(NotStr(f"{_FACES}\nbody {{ font-family: {ADMIN_FONT}; }}\n"
                         f"{', '.join(PREVIEW)} {{ font-family: {DEFAULT}; }}")))


def style(s, admin=False):
    """The <style> that applies the chosen fonts, or None for the theme's own."""
    body, heads = STACKS.get(s.get("font_body") or ""), STACKS.get(s.get("font_headings") or "")
    headings = ("h1", "h2", "h3", "h4", ".card-title")
    within = PREVIEW if admin else ("",)
    css = ""
    if body:
        css += f"{', '.join(PREVIEW) if admin else 'body'} {{ font-family: {body[1]}; font-size-adjust: {X_HEIGHT}; }}\n"
    if heads:
        targets = ", ".join(f"{scope} {h}".strip() for scope in within for h in headings)
        css += f"{targets} {{ font-family: {heads[1]}; font-size-adjust: {X_HEIGHT}; }}\n"
    return Style(NotStr(css)) if css else None
