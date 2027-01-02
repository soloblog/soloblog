"""The admin's words stay short (docs/DEVELOPMENT.md > Writing and
settings): a help line under a setting is one line, not a paragraph."""
import re

from soloblog.ui import SETTINGS_SECTIONS

PAGES = [f"/admin/settings?tab={t}" for t, _ in SETTINGS_SECTIONS]
# a field's help (FormField) and a switch's (ToggleField)
HELP = re.compile(r'<p id="[^"]*-h" class="fieldset-label">(.*?)</p>'
                  r'|<span class="block text-xs text-base-content/60 mt-0.5">(.*?)</span>', re.S)
LONGEST = 140


def _text(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html)).strip()


def test_help_lines_are_one_line(admin):
    from conftest import save_post
    slug = save_post(admin, title="Copy check")
    long = []
    for url in PAGES + [f"/admin/edit/{slug}"]:
        for m in HELP.finditer(admin.get(url).text):
            text = _text(m.group(1) or m.group(2))
            if len(text) > LONGEST:
                long.append((url, text))
    assert not long, long


def test_no_directions_around_the_admin(admin):
    """Somewhere to set up first is a link, not "(Integrations > Email)"."""
    for url in PAGES:
        page = _text(admin.get(url).text.split('id="page-content"', 1)[1])
        assert not re.search(r"\((?:Settings|Integrations|Appearance|Visitors|Site|Security) > ", page), url


def test_the_check_sees_the_help_lines(admin):
    assert len(HELP.findall(admin.get("/admin/settings?tab=posts").text)) > 5


def test_counts_and_sizes_read_the_same_everywhere(admin):
    """Commas in a count, a size in its own unit, and nothing said of none."""
    from soloblog import backup, i18n
    from soloblog.db import get_db
    from conftest import save_post
    assert i18n.counted(1, "post") == "1 post" and i18n.counted(1422, "view") == "1,422 views"
    assert backup.size_label(1074 * 1024) == "1.0 MB"
    slug = save_post(admin, title="Counted in the list")
    get_db().execute("UPDATE posts SET views=1422, likes=0 WHERE slug=?", (slug,))
    get_db().commit()
    html = admin.get("/admin/posts?q=Counted+in+the+list").text
    assert "1,422 views" in html and "0 likes" not in html


def test_a_wide_image_shows_whole_in_media():
    from soloblog import images
    assert "object-contain" in images.fit((459, 67)) and "object-contain" in images.fit((300, 1200))
    for photo in ((1600, 1200), (1200, 1600), (1920, 1080), None):
        assert images.fit(photo) == "object-cover", photo


def test_the_presets_start_folded_with_the_one_in_use_beside_them(admin):
    from soloblog import settings
    before = settings.get("preset")
    try:
        settings.set_many({"preset": "notebook"})
        html = admin.get("/admin/settings?tab=style").text
        panel = html[html.index('data-panel="style-presets"') - 400:][:1600]
        assert "collapse-close" in panel and "Using Writer's notebook" in panel.replace("&#x27;", "'").replace("&#39;", "'")
    finally:
        settings.set_many({"preset": before})


def test_choices_are_written_with_one_kind_of_dash(admin):
    """A choice and what it means: "Wide - the text fills the box"."""
    import re
    for tab in ("style", "blog", "posts", "header", "comments", "newsletter", "editor", "security", "integrations"):
        html = admin.get(f"/admin/settings?tab={tab}").text
        assert not re.findall(r"<option[^>]*>[^<]* — [^<]*|<span[^>]*>[A-Z][^<]* — [^<]*", html), tab
