"""Check before publishing: what's easy to miss in a post - images without
alt text, links that go nowhere, a template's sample text left in, no
summary. Said beside Save and under Published; never stops a save."""
import functools
import re

from soloblog import images, post_templates, sections

# our code, tables and quotes of markdown aren't the post's own links and words
_FENCE = re.compile(r"^(```|~~~)(?!gallery)[^\n]*\n.*?(?:^\1[^\n]*$|\Z)", re.M | re.S)
_CODE = re.compile(r"(?<!`)(`+)(?!`)[^\n]*?(?<!`)\1(?!`)")
# no two parts of these can match the same characters, so a page of brackets is
# read as fast as any other
_TO = r"\([ \t]?([^()\s]*)(?:\s[^()\n]*)?\)"
_IMAGE = re.compile(r"!\[[^\[\]\n]*\]" + _TO)
_LINK = re.compile(r"(?<!!)\[((?:[^\[\]\n]|!\[[^\[\]\n]*\]\([^()\n]*\))*)\]" + _TO)
# where Insert and a template leave the address to fill in
_NOWHERE = re.compile(r"(?:#|https?:/{0,2}|https?://(?:www\.)?example\.(?:com|org|net)(?:[/?#].*)?|"
                      r"https://buy\.stripe\.com/example)?", re.I)
_MARKS = re.compile(r"^(?:[-*+>]\s+|\d+[.)]\s+|\[[ xX]\]\s+)*")
_BRACKETS = re.compile(r"(?<![\[!])\[[^\[\]\n]{4,}\](?![(\[\]])")


def _blank(match) -> str:
    """As long and as many lines as it was, so line numbers stay right."""
    return re.sub(r"[^\n]", " ", match.group(0))


def _plain(line: str) -> str:
    return _MARKS.sub("", line.strip()).strip("_ ").lower()


# sample lines that read as a person's own, so a page that keeps one is fine
_FINE = frozenset("""a pinch of salt|add to taste|season and serve.|chop the onion.|400 g tomatoes|cook it with the tomatoes.
everything in basic|everything in standard|everything in starter|how it works|why it matters|people using it
their average rating|the work begins.|we talk it through.|you get a plan and a price.|i send a plan and a price.
i do the work, and you see it as it goes.|we talk for half an hour - free.|leave your email and you'll hear first.
everything a journalist or a podcast host needs, in one place.|the people behind it.|what's on, and when.
the things i use, and what for.|what people say about working with you.|where people can find you.
a few things for sale. each button goes straight to checkout.|what you've been reading or watching.
worldwide, in a stiff envelope, within a week.|the main thing|at the desk|start small.|ready by nine
delivered by bike|and the last|then the next|a question people ask?""".replace("\n", "|").split("|"))
# a Key: line is the page's own setting, or a fact ("Cook: 30 min") - a
# sample only where it says what to write there
_KEY = re.compile(r"^(?:tuesday - friday|[a-z][a-z ]{1,20}): (?!who |what |their name|where it is|a venue|\+1 555 0100|02 9000 0000"
                  r"|1 high street|12 maple street)")
# these two are meant to be kept, but for their first line and what's in brackets
_LEGAL = ("privacy", "terms")


@functools.cache
def _samples() -> tuple:
    """(whole lines, words in brackets) the built-in templates and sections
    start with and nobody means to keep, lowercased."""
    lines, brackets = set(), set()
    bodies = [(key in _LEGAL, body) for key, (_, body) in post_templates.BUILT_IN.items()]
    bodies += [(False, kind["body"]) for kind in sections.REGISTRY.values()]
    for legal, body in bodies:
        brackets.update(b.lower() for b in _BRACKETS.findall(body))
        for line in body.splitlines():
            raw, words = line.strip(), _plain(re.sub(r"^### ", "", line.strip()))
            if legal:
                if raw.startswith("_A starting point"):
                    lines.add(words)
                continue
            if raw.startswith(("## ", "|", "![", "[", "/uploads/", "```")) or words in _FINE or _KEY.match(words):
                continue
            # "Coffee · $4" is on plenty of real menus
            if len(words.split()) >= (5 if "· $" in words else 3):
                lines.add(words)
    return frozenset(lines), frozenset(brackets)


def _line(text: str, at: int) -> int:
    return text.count("\n", 0, at)


def _sample_lines(text: str) -> list:
    lines, brackets = _samples()
    found = []
    for n, line in enumerate(text.splitlines()):
        low = line.lower()
        if _plain(re.sub(r"^\s*### ", "", line)) in lines or any(b in low for b in brackets):
            found.append(n)
    return found


def _sample_images(text: str) -> list:
    """Where an image is still to be added: a template's own, or one that's gone."""
    found = [_line(text, m.start()) for m in _IMAGE.finditer(text)
             if _NOWHERE.fullmatch(m.group(1)) or images.is_missing(m.group(1))]
    for block in images.GALLERY_BLOCK.finditer(text):
        first = _line(text, block.start(1))
        found += [first + n for n, line in enumerate(block.group(1).splitlines())
                  if images.is_missing(line.split("|")[0].strip())]
    return sorted(set(found))


def check(body: str, cover: str = "", summary: str = None) -> list:
    """What to look at before readers do, as [{"kind", "count", "line"}] -
    line the first one's in the text, None when it isn't in the text.
    summary: None leaves it out (a live post saved again without one has
    been told once)."""
    text = _CODE.sub(_blank, _FENCE.sub(_blank, (body or "").replace("\r\n", "\n")))
    found = []

    def add(kind, lines):
        if lines:
            found.append({"kind": kind, "count": len(lines), "line": lines[0]})
    samples = _sample_lines(text)
    add("sample", samples)
    missing = _sample_images(text)
    add("image", missing)
    add("link", [_line(text, m.start()) for m in _LINK.finditer(text)
                 if _NOWHERE.fullmatch(m.group(2)) or not m.group(1).strip()])
    add("alt", [n for n in images.lines_without_alt(text) if n not in missing])
    if images.cover_without_alt(cover):
        found.append({"kind": "cover", "count": 1, "line": None})
    if summary is not None and not summary.strip():
        found.append({"kind": "summary", "count": 1, "line": None})
    return found
