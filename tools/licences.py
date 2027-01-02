"""Writes soloblog/licences/: the licence of every open source project
Soloblog is made with - its text in a file each, and index.json, which
the admin's Open source licences page lists.

    python tools/licences.py

Run it after adding or removing a package in requirements.txt, or a file
in static/vendor/. A Python package's licence is read from the package as
installed; the others are fetched from jsdelivr.
"""
import json
import re
import urllib.request
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "soloblog" / "licences"

# name, what Soloblog uses it for, licence, website, its licence on jsdelivr
# (or a file here)
PAGES = [
    ("htmx", "Updates parts of a page without loading it again", "0BSD", "https://htmx.org", "htmx.org@2.0.11/LICENSE"),
    ("daisyUI", "The look of buttons, menus and forms, and the colour palettes", "MIT", "https://daisyui.com", "daisyui@5/LICENSE"),
    ("Tailwind CSS", "Styles and spacing", "MIT", "https://tailwindcss.com", "tailwindcss@4/LICENSE"),
    ("Tailwind CSS Typography", "The look of a post's text", "MIT", "https://github.com/tailwindlabs/tailwindcss-typography",
     "@tailwindcss/typography/LICENSE"),
    ("EasyMDE", "The editor", "MIT", "https://github.com/Ionaru/easy-markdown-editor", "easymde@2.20.0/LICENSE"),
    ("CodeMirror", "The writing area in the editor", "MIT", "https://codemirror.net/5/", "codemirror@5/LICENSE"),
    ("CodeMirror Spell Checker", "Part of EasyMDE", "MIT", "https://github.com/sparksuite/codemirror-spell-checker",
     "codemirror-spell-checker/LICENSE"),
    ("Marked", "Part of EasyMDE", "MIT", "https://marked.js.org", "marked@4/LICENSE.md"),
    ("theme-change", "Switches colour palettes", "MIT", "https://github.com/saadeghi/theme-change", "theme-change@2.5.0/LICENSE"),
    ("Mermaid", "Diagrams, on posts that have one", "MIT", "https://mermaid.js.org", "mermaid@12.0.0/LICENSE"),
    ("KaTeX", "Maths, on posts that have some", "MIT", "https://katex.org", "katex@0.16.11/LICENSE"),
]
ART = [
    ("Lucide", "Icons", "ISC", "https://lucide.dev", "lucide-static@0.469.0/LICENSE"),
    ("Simple Icons", "The social links' icons", "CC0-1.0", "https://simpleicons.org", "simple-icons/LICENSE.md"),
    ("Inter", "The admin's text", "OFL-1.1", "https://rsms.me/inter/", "@fontsource-variable/inter@6.0.3/LICENSE"),
    ("Noto Sans", "The text on share images", "OFL-1.1", "https://fonts.google.com/noto/specimen/Noto+Sans",
     ROOT / "soloblog" / "fonts" / "OFL.txt"),
]
# packages that say their licence loosely, or not at all: the standard (SPDX) name
SPDX = {"beautifulsoup4": "MIT", "itsdangerous": "BSD-3-Clause", "jinja2": "BSD-3-Clause", "markdown-it-py": "MIT",
        "markdownify": "MIT", "mdurl": "MIT", "prompt-toolkit": "BSD-3-Clause", "pyasn1-modules": "BSD-2-Clause",
        "python-dateutil": "Apache-2.0 OR BSD-3-Clause", "shellingham": "ISC", "tomli-w": "MIT",
        "uvloop": "MIT OR Apache-2.0", "wcwidth": "MIT"}
LICENCE_FILE = re.compile(r"(licen[cs]e|copying|notice)", re.I)


def key(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def packages():
    """The packages requirements.txt pins, by name."""
    lines = (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
    return [re.split(r"[=\[; ]", line)[0] for line in lines if line.strip() and not line.startswith("#")]


def fetched(where):
    if isinstance(where, Path):
        return where.read_text(encoding="utf-8")
    with urllib.request.urlopen(f"https://cdn.jsdelivr.net/npm/{where}", timeout=20) as r:  # noqa: S310 - a fixed jsDelivr address
        return r.read().decode("utf-8")


def package(name):
    dist = metadata.distribution(name)
    about = dist.metadata
    files = [f for f in dist.files or [] if LICENCE_FILE.search(f.name) and not f.name.endswith((".py", ".pyc"))]
    texts = list(dict.fromkeys(f.read_text(encoding="utf-8").strip() for f in sorted(files, key=str)))
    licence = SPDX.get(key(name)) or about.get("License-Expression") or about.get("License") or ""
    if not texts or not licence or len(licence) > 40:
        raise SystemExit(f"{name}: say its licence in SPDX (found {licence[:40]!r}, {len(texts)} files)")
    links = {k.strip().lower(): v.strip() for k, v in (u.split(",", 1) for u in about.get_all("Project-URL") or [])}
    url = next((links[k] for k in ("homepage", "home", "source", "source code", "repository", "github", "documentation")
                if k in links), about.get("Home-page") or f"https://pypi.org/project/{name}/")
    return about["Name"], about.get("Summary") or "", licence, url, ("\n\n" + "-" * 72 + "\n\n").join(texts)


def main():
    OUT.mkdir(exist_ok=True)
    groups = [("In your pages and the editor", [(*p[:4], fetched(p[4])) for p in PAGES]),
              ("Icons and fonts", [(*p[:4], fetched(p[4])) for p in ART]),
              ("On your server", sorted((package(n) for n in packages()), key=lambda p: p[0].lower()))]
    kept = {"index.json"}
    index = []
    for title, items in groups:
        rows = []
        for name, what, licence, url, text in items:
            file = f"{key(name)}.txt"
            kept.add(file)
            (OUT / file).write_text(text.strip().replace("\r\n", "\n") + "\n", encoding="utf-8")
            rows.append({"name": name, "what": what.rstrip("."), "licence": licence, "url": url, "key": key(name)})
        index.append({"title": title, "items": rows})
    (OUT / "index.json").write_text(json.dumps(index, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for old in OUT.iterdir():
        if old.name not in kept:
            old.unlink()
    print(f"{sum(len(g['items']) for g in index)} licences in {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
