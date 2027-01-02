"""What a screen reader relies on: one h1 and headings in order, names on
dialogs and navigation, status messages that are announced."""
import re
from html.parser import HTMLParser

from soloblog.ui import Alert, SettingsPanel
from soloblog.ui.lists import SaveStatus
from fasthtml.common import to_xml
from conftest import save_post

VOID = {"br", "hr", "img", "input", "meta", "link", "source", "path", "circle", "rect", "line", "polyline", "use"}


class _Page(HTMLParser):
    """Headings, dialogs, navs and status spans of one page, in order."""

    def __init__(self):
        super().__init__()
        self.headings, self.dialogs, self.navs, self.statuses = [], [], [], []
        self.ids, self.stack = set(), []
        self._heading = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"])
        in_dialog = "dialog" in self.stack
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6") and not in_dialog:
            self._heading = [int(tag[1]), ""]
            self.headings.append(self._heading)
        if tag == "dialog":
            self.dialogs.append(a)
        if tag == "nav":
            self.navs.append(a)
        if "data-status-slot" in a or (a.get("id", "").endswith("-status") and tag == "span"):
            self.statuses.append(a)
        if tag not in VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in self.stack:
            while self.stack and self.stack.pop() != tag:
                pass
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._heading = None

    def handle_data(self, data):
        if self._heading:
            self._heading[1] += data


def _page(html):
    p = _Page()
    p.feed(html)
    return p


def _pages(admin, client):
    slug = save_post(admin, title="A post for the screen reader", body="## Part one\n\nText.\n\n### A detail\n\nMore.")
    visitor = ["/", f"/post/{slug}", "/tags", "/archive", "/search?q=post"]
    owner = ["/admin/posts", "/admin/new", f"/admin/edit/{slug}", "/admin/media", "/admin/comments",
             "/admin/settings?tab=name", "/admin/settings?tab=style", "/admin/settings?tab=comments",
             "/admin/help"]
    out = {}
    for path in visitor:
        out[path] = client.get(path).text
    for path in owner:
        r = admin.get(path)
        if r.status_code == 200:
            out[path] = r.text
    return out


def test_a_page_has_one_h1_and_no_heading_jumps(admin, client):
    for path, html in _pages(admin, client).items():
        levels = [lvl for lvl, _ in _page(html).headings]
        assert levels.count(1) == 1, (path, levels)
        for before, after in zip(levels, levels[1:]):
            assert after <= before + 1, (path, f"jumps from h{before} to h{after}", levels)


def test_settings_panels_are_headings(admin):
    html = admin.get("/admin/settings?tab=name").text
    titles = [t.strip() for lvl, t in _page(html).headings if lvl == 2]
    assert "Identity" in titles and "Homepage" in titles
    # a real heading holding the button that opens and closes the panel - not a
    # heading inside a <summary>, which some screen readers read as a button
    assert re.search(r'<h2[^>]*>\s*<button type="button" data-panel-toggle aria-expanded="(true|false)" '
                     r'aria-controls="panel-[\w-]+"[^>]*>\s*<span>\s*Identity', html)
    assert "<summary" not in html.split('data-panel="')[1].split("</section>")[0]
    assert "<h2" in to_xml(SettingsPanel("Panel", "x", key="t"))


def test_every_dialog_has_a_name(admin, client):
    for path, html in _pages(admin, client).items():
        page = _page(html)
        for d in page.dialogs:
            label = d.get("aria-label") or ""
            by = d.get("aria-labelledby") or ""
            assert label or by, (path, d.get("id"))
            assert not by or by in page.ids, (path, d.get("id"), by)


def test_the_admin_menu_is_a_navigation_landmark(admin):
    for path in ("/admin/posts", "/admin/settings?tab=name", "/admin/new"):
        navs = _page(admin.get(path).text).navs
        assert any(n.get("aria-label") == "Admin" for n in navs), path


def test_status_messages_are_announced(admin, client):
    for path, html in _pages(admin, client).items():
        for s in _page(html).statuses:
            assert s.get("role") in ("status", "alert") or s.get("aria-live"), (path, s)
    assert 'role="status"' in to_xml(SaveStatus("Saved"))
    assert 'role="alert"' in to_xml(Alert("It didn't work", "error"))
    assert 'role="status"' in to_xml(Alert("Saved", "success"))


def test_icon_buttons_have_names(admin, client):
    for path, html in _pages(admin, client).items():
        for m in re.finditer(r"<button\b([^>]*)>(.*?)</button>", html, re.S):
            attrs, inner = m.groups()
            text = re.sub(r"<[^>]+>", "", re.sub(r"<svg.*?</svg>", "", inner, flags=re.S)).strip()
            assert text or "aria-label=" in attrs or "aria-labelledby=" in attrs or "hidden" in attrs.split(), \
                (path, m.group(0)[:160])


def test_the_comment_form_says_what_happens(client, admin):
    slug = save_post(admin, title="Comment status post")
    html = client.get(f"/post/{slug}").text
    assert re.search(r'<span[^>]*role="status"[^>]*id="comment-status"|<span[^>]*id="comment-status"[^>]*role="status"', html)


def test_icons_are_hidden_from_screen_readers():
    from soloblog.ui import icons
    svgs = [v for k, v in vars(icons).items() if k.endswith("_SVG") and str(v).startswith("<svg")]
    assert len(svgs) > 40
    for svg in svgs:
        assert 'aria-hidden="true"' in str(svg).split(">", 1)[0], str(svg)[:80]


def test_switches_are_announced_as_switches():
    from soloblog.ui.forms import ToggleField
    assert 'role="switch"' in to_xml(ToggleField("Comments", "comments", True))


def test_the_chosen_tab_is_the_current_page(admin):
    for path in ("/admin/comments", "/admin/media", "/admin/health"):
        html = admin.get(path).text
        tab = re.search(r'<a[^>]*class="[^"]*\btab-active\b[^"]*"[^>]*>', html)
        assert tab and 'aria-current="page"' in tab.group(0), path


def test_footer_and_tables_and_reading_bar(admin, client):
    from soloblog import settings
    slug = save_post(admin, title="Footer and bar post")
    old = settings.get("footer_show_pages")
    settings.set_many({"footer_show_pages": "1"})
    try:
        html = client.get(f"/post/{slug}").text
    finally:
        settings.set_many({"footer_show_pages": old or ""})
    navs = _page(html).navs
    assert all(n.get("aria-label") for n in navs), navs
    bar = re.search(r'<progress[^>]*id="reading-progress"[^>]*>', html)
    assert not bar or 'aria-hidden="true"' in bar.group(0)
    stats = admin.get("/admin/stats").text
    assert re.findall(r"<th\b(?![^>]*scope=)", stats) == []


def test_the_sound_button_only_changes_its_words():
    from soloblog.ui.base import SoundButton
    html = to_xml(SoundButton("/uploads/a.mp3"))
    assert "aria-pressed" not in html and "aria-label=" in html


def test_a_loaded_embed_is_named_after_its_service():
    from soloblog.render import render_post
    html, _ = render_post("https://www.youtube.com/watch?v=dQw4w9WgXcQ\n")
    assert 'data-embed-title="YouTube"' in html


def test_theme_choices_are_buttons():
    from soloblog import settings
    from soloblog.ui.nav import VisitorThemeSwitcher
    menu = to_xml(VisitorThemeSwitcher({**settings.get_all(), "visitor_theme_switching": "1"}))
    assert "<a " not in menu and 'data-set-theme=' in menu and "<button" in menu


def test_a_posts_cover_is_fetched_first(admin, client):
    slug = save_post(admin, title="Cover first post", cover_image="/uploads/cover.webp")
    html = client.get(f"/post/{slug}").text
    cover = re.search(r'<img[^>]*src="/uploads/cover\.webp[^"]*"[^>]*>', html)
    assert cover and 'fetchpriority="high"' in cover.group(0)


def test_codes_and_slugs_are_not_corrected(admin):
    slug = save_post(admin, title="Slug field post")
    html = admin.get(f"/admin/edit/{slug}").text
    field = re.search(r'<input[^>]*name="new_slug"[^>]*>', html).group(0)
    assert 'autocorrect="off"' in field and 'autocapitalize="off"' in field and 'spellcheck="false"' in field


def test_scripts_words_include_copy_failures():
    from soloblog import i18n
    assert "Couldn't copy" in i18n.SCRIPT_WORDS and "Code" in i18n.SCRIPT_WORDS


def test_the_page_keeps_clear_of_a_phones_notch_and_home_bar(client):
    """The page fills the whole screen (viewport-fit=cover), so the words
    and the floating buttons keep inside its safe area."""
    from soloblog.ui.base import SoundButton
    html = client.get("/").text
    assert "viewport-fit=cover" in html
    body = re.search(r"<body[^>]*>", html).group(0)
    assert "pl-[env(safe-area-inset-left)]" in body and "pr-[env(safe-area-inset-right)]" in body
    assert "safe-area-inset-bottom" in to_xml(SoundButton("/uploads/a.mp3"))


def test_the_page_says_its_colour_scheme_before_the_stylesheet(client):
    from soloblog import settings
    keep = {k: settings.get(k) for k in ("theme_mode", "theme", "theme_dark")}
    try:
        settings.set_many({"theme_mode": "dark", "theme": "light", "theme_dark": "dark"})
        assert re.search(r'<meta[^>]*name="color-scheme"[^>]*content="dark"', client.get("/").text)
        settings.set_many({"theme_mode": "light"})
        assert re.search(r'<meta[^>]*name="color-scheme"[^>]*content="light"', client.get("/").text)
        settings.set_many({"theme_mode": "auto"})
        assert re.search(r'<meta[^>]*name="color-scheme"[^>]*content="light dark"', client.get("/").text)
    finally:
        settings.set_many({k: v or "" for k, v in keep.items()})
    assert client.get("/").text.count('name="color-scheme"') == 1


def test_the_comment_form_fills_in_name_and_email(admin, client):
    slug = save_post(admin, title="Autocomplete comment post")
    html = client.get(f"/post/{slug}").text
    assert re.search(r'<input[^>]*name="author_name"[^>]*autocomplete="name"', html)
    assert re.search(r'<input[^>]*name="email"[^>]*autocomplete="email"', html)


def test_the_comment_form_labels_stay_while_typing(admin, client):
    """Name and Email are labels above the fields, not placeholders that
    go as soon as typing starts - and the email's reason stays under it,
    read with the field."""
    slug = save_post(admin, title="Labelled comment post")
    html = client.get(f"/post/{slug}").text
    email = re.search(r'<input[^>]*name="email"[^>]*>', html).group(0)
    name = re.search(r'<input[^>]*name="author_name"[^>]*>', html).group(0)
    assert "placeholder" not in email and "placeholder" not in name
    label = re.search(r'aria-labelledby="([^"]+)"', email).group(1)
    assert re.search(rf'id="{label}"[^>]*>\s*Email\s*<', html)
    hint = re.search(r'aria-describedby="([^"]+)"', email).group(1)
    assert re.search(rf'id="{hint}"[^>]*>\s*Your email confirms the comment and is never shown\.', html)
    assert "aria-labelledby=" in name


def test_every_password_field_can_show_what_is_typed(app):
    """Each password box in the code is a PasswordInput, with its eye."""
    import pathlib
    from soloblog.ui.forms import PasswordInput
    html = to_xml(PasswordInput(name="password"))
    assert 'type="password"' in html and "data-password-toggle" in html and 'aria-label="Show password"' in html
    assert "aria-pressed" not in html
    left = [str(p) for p in pathlib.Path("soloblog").rglob("*.py")
            if 'Input(type="password"' in p.read_text(encoding="utf-8") and p.name != "forms.py"]
    assert left == []


def test_nothing_pretends_to_be_a_button(admin):
    """A real button gets the keyboard and the screen reader for free;
    role="button" on an image or a label needed its own key handling."""
    import pathlib
    for f in list(pathlib.Path("soloblog").rglob("*.py")) + list(pathlib.Path("soloblog/js").glob("*.js")):
        assert 'role="button"' not in f.read_text(encoding="utf-8"), f
    from conftest import save_post as _save
    _save(admin, title="A pinned page", pin_location="header", published="1")
    html = admin.get("/admin/posts?status=pinned").text
    assert 'aria-label="Move"' in html and 'popovertarget="move-' in html


def test_slides_and_the_slider_are_named_carousels(admin, client):
    from soloblog import gallery
    items = [("/uploads/a.jpg", "One"), ("/uploads/b.jpg", "Two"), ("/uploads/c.jpg", "Three")]
    html = gallery.render("slider", items, "g1")
    assert 'role="region" aria-roledescription="carousel" aria-label="Images: One"' in html
    assert re.search(r'class="slider-count[^"]*" role="status">1 / 3', html)
    assert 'aria-label="Previous image"' in html and 'aria-label="Next image"' in html
    # moving by itself, the count isn't read out every few seconds
    assert 'role="status"' not in re.search(r'<span class="slider-count[^>]*>', gallery.render(
        "slider", items, "g2", auto=True)).group(0)
    body = "\n\n---\n\n".join(f"## Slide {n}\n\nWords." for n in range(1, 4))
    slug = save_post(admin, title="A deck", body=body, slides="1")
    deck = client.get(f"/post/{slug}").text
    assert 'aria-label="Slides"' in deck and 'aria-roledescription="slide"' in deck
    assert 'aria-label="1 of 3"' in deck and re.search(r'role="status" class="slides-count', deck)


def test_a_wrong_password_is_tied_to_its_field(app):
    """A sign-in page's error names the field it's about: the field is
    marked wrong, and the error is read with it - before its help line."""
    from starlette.testclient import TestClient
    from soloblog.routes import auth_routes
    c = TestClient(app, follow_redirects=True)
    html = c.post("/login", data={"password": "not the password at all"}).text
    field = re.search(r'<input[^>]*name="password"[^>]*>', html).group(0)
    assert 'aria-invalid="true"' in field and 'aria-describedby="form-error"' in field
    assert re.search(r'role="alert"[^>]*id="form-error"|id="form-error"[^>]*role="alert"', html)
    from fasthtml.common import Div
    from soloblog.ui import Alert

    def page(message):
        return to_xml(auth_routes._tie_error(Div(Alert(message, "error"), auth_routes.RecoveryKeyForm())))
    html = page("That recovery key isn't right - check it and try again.")
    key = re.search(r'<input[^>]*name="key"[^>]*>', html).group(0)
    assert 'aria-invalid="true"' in key and re.search(r'aria-describedby="form-error ff-\d+-h"', key)
    for message, name in (("Passwords didn't match.", "confirm"), ("Password needs to be at least 8 characters.", "password")):
        html = page(message)
        assert 'aria-invalid="true"' in re.search(rf'<input[^>]*name="{name}"[^>]*>', html).group(0), message


def test_every_dialog_button_says_what_it_does(admin, client):
    """A button that opens or closes a dialog carries command= and
    commandfor=, so a browser that knows them does it without the script."""
    slug = save_post(admin, title="Dialog buttons post")
    for html in (client.get("/").text, client.get(f"/post/{slug}").text, admin.get(f"/admin/edit/{slug}").text):
        for m in re.finditer(r'<button\b[^>]*data-(open|close)-dialog="([^"]+)"[^>]*>', html):
            kind, target = m.groups()
            want = "show-modal" if kind == "open" else "close"
            assert f'command="{want}"' in m.group(0) and f'commandfor="{target}"' in m.group(0), m.group(0)[:160]


def _h1s(html):
    page = _Page()
    page.feed(html)
    return [text.strip() for level, text in page.headings if level == 1]


def test_a_page_with_its_title_hidden_still_has_one_main_heading(admin, client):
    """The Hero it opens with is the h1; with no Hero, its title is there
    for a screen reader. A title that shows is the h1, and a Hero an h2."""
    hero = "## Say hello\n\nSection: Hero\n{}\nWords.\n\n## More\n\nSection: Hero\n\nWords.\n"
    for style in ("", "Style: Window\n"):
        slug = save_post(admin, title="Quiet title", body=hero.format(style), title_style="hidden")
        assert _h1s(client.get(f"/post/{slug}").text) == ["Say hello"], style
    slug = save_post(admin, title="Quiet title", body="Just words.\n\n## A part\n\nMore.", title_style="hidden")
    assert _h1s(client.get(f"/post/{slug}").text) == ["Quiet title"]
    slug = save_post(admin, title="Shown title", body=hero.format(""))
    assert _h1s(client.get(f"/post/{slug}").text) == ["Shown title"]


def test_a_table_names_its_rows_and_has_no_empty_heading(admin, client):
    table = "| | A | B |\n|---|---|---|\n| Free | ✓ | ✗ |\n"
    html = client.get(f"/post/{save_post(admin, title='Which one', body='## Which' + chr(10) * 2 + 'Section: Compare' + chr(10) * 2 + table)}").text
    assert re.search(r'<th scope="row"[^>]*>Free</th>', html)
    plain = client.get(f"/post/{save_post(admin, title='Plain table', body=table)}").text
    for page in (html, plain):
        assert not re.search(r"<th[^>]*>\s*</th>", page) and re.search(r"<th[^>]*>A</th>", page)


def test_what_scrolls_sideways_is_reached_by_keyboard_and_named():
    """Both code and tables, only while they're wider than their box
    (journeys/ checks it in a browser)."""
    from soloblog import js
    script = js.read("code_copy.js")
    assert script.count("scrollsByKeyboard(") == 3 and "ResizeObserver" in script


def test_small_images_load_a_small_copy(admin, client):
    """A logo or an avatar is drawn a few dozen pixels wide: the header's
    icon asks for the 400 px copy, a logo's sizes say how wide it shows."""
    from PIL import Image
    from soloblog import config, images, pages, settings
    import os
    path = os.path.join(config.uploads_dir(), "big-mark.webp")
    os.makedirs(config.uploads_dir(), exist_ok=True)
    Image.new("RGB", (1200, 1200), "navy").save(path)
    before = {k: settings.get(k) for k in ("author_name", "author_avatar_url")}
    try:
        assert images.thumb("/uploads/big-mark.webp") == "/uploads/big-mark.webp?w=400"
        settings.set_many({"author_name": "Mira", "author_avatar_url": "/uploads/big-mark.webp"})
        html = client.get(f"/post/{save_post(admin, title='With an author', body='Words.')}").text
        assert 'src="/uploads/big-mark.webp?w=400"' in html and 'src="/uploads/big-mark.webp"' not in html
        assert pages._shown_at('<img src="/a" sizes="100vw">', "8rem") == '<img src="/a" sizes="8rem">'
    finally:
        settings.set_many(before)
        os.remove(path)
