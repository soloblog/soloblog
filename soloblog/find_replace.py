"""Find and replace across every post and page (Admin > Posts and pages >
Find and replace): each match shown in its sentence, the chosen ones
changed. A post's earlier version stays in its History, it doesn't look
updated, and nobody following is told of it again."""
import hashlib
import re
import secrets

from soloblog import posts, prepublish, sections

# where the words can be, in the order they're shown
FIELDS = ("title", "summary", "seo_title", "body")
# a page of matches: more than this is replaced a page at a time
MOST = 200
LONGEST = 200
# how much of a sentence shows on each side of a match
_AROUND = 90

_SETTING = re.compile(rf"^(?:{sections.LINE_KEYS_RE}|{'|'.join(sections.ITEM_KEYS)}):[^\n]*$", re.M | re.I)
_TAG = re.compile(r"<[a-zA-Z/!][^<>\n]*>")
# a link's target, an address on its own, one of this site's own
_URL = re.compile(r"(?<=\]\()[^()\s]+|\b(?:https?://|mailto:|www\.)[^\s()<>\[\]|\"']+|(?<![\w/.])/\w[^\s()<>\[\]|\"']*")
# where one piece of writing stops and the next starts: an empty line, or a
# list item, heading, table row or setting on the next one
_BREAK = re.compile(r"\n(?:[ \t]*\n|(?=[ \t]*(?:[-*+>#|`~]|\d+[.)][ \t]|[A-Z][a-z]*:)))")
_SENTENCE_END = re.compile(r"[.!?][\"'”’)]*\s+")

# the last replace, for its Undo: what each post had and was given
_last = {}


def _pattern(find: str, case: bool, whole: bool):
    words = re.escape(find)
    return re.compile(rf"(?<!\w){words}(?!\w)" if whole else words, 0 if case else re.I)


def _careful(body: str) -> list:
    """[(start, end, what it is)] - the parts of a post where changing the
    words changes what something does: code, a URL, a section's setting."""
    found = [(m.start(), m.end(), "In code") for rx in (prepublish._FENCE, prepublish._CODE) for m in rx.finditer(body)]
    found += [(m.start(), m.end(), "In a setting") for m in _SETTING.finditer(body)]
    found += [(m.start(), m.end(), "In HTML") for m in _TAG.finditer(body)]
    return found + [(m.start(), m.end(), "In a URL") for m in _URL.finditer(body)]


def _around(text: str, start: int, end: int) -> tuple:
    """The rest of the match's sentence, before and after it."""
    before, after = text[max(0, start - 400):start], text[end:end + 400]
    starts = [m.end() for rx in (_BREAK, _SENTENCE_END) for m in rx.finditer(before)]
    before = before[max(starts, default=0):].replace("\n", " ").lstrip()
    after = _BREAK.split(after, maxsplit=1)[0]
    close = _SENTENCE_END.search(after)
    after = (after[:close.end()] if close else after).replace("\n", " ").rstrip()
    if len(before) > _AROUND:
        before = "…" + before[-_AROUND:].partition(" ")[2]
    if len(after) > _AROUND:
        after = after[:_AROUND].rpartition(" ")[0] + "…"
    return before, after


def _words(row) -> dict:
    return {**{f: row[f] or "" for f in FIELDS if f != "body"}, "body": posts.load_post_body(row["slug"])}


def _seen(words: dict) -> str:
    return hashlib.sha256("\0".join(words[f] for f in FIELDS).encode()).hexdigest()[:16]


def search(find: str, case: bool = False, whole: bool = False) -> tuple:
    """([each post with a match: row, seen, matches], how many matches in
    all, in how many posts) - newest first, the first MOST matches. seen
    is the post as it was read, so a replace can tell if it changed since."""
    from soloblog.db import get_db
    if not find or len(find) > LONGEST:
        return [], 0, 0
    rx, found, total, in_posts = _pattern(find, case, whole), [], 0, 0
    # looking for an address: then the ones in links are what's meant
    wants_url = bool(re.search(r"[/.]\w", find))
    for row in get_db().execute("SELECT * FROM posts ORDER BY created_at DESC").fetchall():
        words = _words(row)
        hits = [(f, m) for f in FIELDS for m in rx.finditer(words[f])]
        if not hits:
            continue
        careful = _careful(words["body"])
        in_posts += 1
        room = MOST - total
        total += len(hits)
        if room <= 0:
            continue
        matches = []
        for field, m in hits[:room]:
            why = next((w for a, b, w in careful if a < m.end() and b > m.start()), "") if field == "body" else ""
            before, after = _around(words[field], m.start(), m.end())
            matches.append({"pick": f"{row['slug']}|{field}|{m.start()}", "field": field, "before": before,
                            "match": m.group(0), "after": after, "why": why,
                            "picked": not why or (why == "In a URL" and wants_url)})
        found.append({"row": row, "seen": _seen(words), "matches": matches})
    return found, total, in_posts


def replace(find: str, new: str, picks: list, seen: list, case: bool = False, whole: bool = False) -> dict:
    """Puts new in place of the picked matches ("slug|field|where"), in
    each post that's still as it was seen ("slug|seen"). Returns how many
    were replaced, in how many posts, how many posts had changed since,
    and what undo() takes."""
    done = {"replaced": 0, "posts": 0, "changed": 0, "undo": ""}
    new = " ".join(new[:LONGEST * 5].splitlines())
    if not find or len(find) > LONGEST:
        return done
    rx = _pattern(find, case, whole)
    as_seen = dict(s.rsplit("|", 1) for s in seen if "|" in s)
    wanted = {}
    for slug, field, at in (p.split("|") for p in picks if p.count("|") == 2):
        if field in FIELDS and at.isdecimal():
            wanted.setdefault(slug, set()).add((field, int(at)))
    changes = []
    for slug, spots in wanted.items():
        row = posts.get_post(slug)
        words = _words(row) if row else None
        if not words or _seen(words) != as_seen.get(slug):
            done["changed"] += 1
            continue
        after, count = dict(words), 0
        for field in FIELDS:
            hits = [m for m in rx.finditer(words[field]) if (field, m.start()) in spots]
            text, at = "", 0
            for m in hits:
                text, at = text + words[field][at:m.start()] + new, m.end()
            text += words[field][at:]
            # a post needs its title
            if hits and (field != "title" or text.strip()):
                after[field] = text.strip()
                count += len(hits)
        if after != words:
            kept = posts.change_words(slug, after)
            changes.append((slug, words, after, kept))
            done["posts"] += 1
            done["replaced"] += count
    if changes:
        done["undo"] = secrets.token_hex(8)
        _last.clear()
        _last[done["undo"]] = changes
    return done


def undo(key: str) -> tuple:
    """(how many posts have their words back, how many had been changed
    again since and were left) - None when there's nothing to undo: it was
    undone already, or Soloblog has restarted."""
    changes = _last.pop(key, None)
    if changes is None:
        return None
    back = left = 0
    for slug, before, after, kept in changes:
        row = posts.get_post(slug)
        if not row or _seen(_words(row)) != _seen(after):
            left += 1
            continue
        posts.change_words(slug, before, undoes=kept)
        back += 1
    return back, left
