"""The look: a palette chosen, one of your own added, and a style tried
then taken back."""
import re

from PIL import Image

from conftest import Window, publish, save, write

THEME = """@plugin "daisyui/theme" {
  name: "journey";
  color-scheme: "light";
  --color-base-100: oklch(98% 0.01 100);
  --color-primary: oklch(50% 0.2 20);
}"""


def _save_style(w):
    w.page.locator("form[hx-post='/admin/settings/style'] button[type=submit]").last.click()
    w.page.wait_for_load_state("networkidle")
    w.page.wait_for_timeout(800)


def test_choose_a_palette_add_your_own_and_undo_a_style(owner, browser, site):
    reader = Window(browser, site["base"])
    # a built-in palette, always shown
    owner.go("/admin/settings?tab=style&panel=style-colours")
    owner.page.locator("label:has(input[name=theme][value=cupcake])").click()
    owner.page.locator("input[name=theme_mode][value=light]").check(force=True)
    _save_style(owner)
    reader.go("/")
    assert reader.page.locator("html").get_attribute("data-theme") == "cupcake"
    # your own: pasted, previewed, saved, chosen
    owner.go("/admin/settings?tab=style&panel=style-colours")
    owner.page.get_by_role("button", name=re.compile(r"^Add colou?rs$")).click()
    owner.page.fill("#own-theme-new textarea[name=css]", THEME)
    owner.page.wait_for_timeout(900)
    assert owner.page.locator("#own-preview-new .btn-primary").count() == 1
    owner.page.locator("#own-theme-new button[type=submit]").click()
    owner.page.wait_for_load_state("networkidle")
    owner.page.wait_for_timeout(800)
    owner.page.locator("label:has(input[name=theme][value=own-1])").click()
    _save_style(owner)
    reader.go("/")
    assert reader.page.locator("html").get_attribute("data-theme") == "own-1"
    primary = reader.page.evaluate("() => getComputedStyle(document.documentElement).getPropertyValue('--color-primary')")
    assert primary.startswith("oklch(50.00%"), primary
    # a style, used and taken back with Undo it
    owner.go("/admin/settings?tab=style")
    before = reader.go("/") and reader.page.locator("main").inner_html()
    # the presets start folded, and stay as they were left
    owner.page.get_by_role("button", name="Settings presets").click()
    card = owner.page.locator("form[action='/admin/presets/apply']:has(input[name=key][value=notebook])")
    card.get_by_role("button", name="Use this").click()
    owner.page.locator("dialog[open]").get_by_role("button", name="Use this").click()
    owner.page.wait_for_load_state("networkidle")
    reader.go("/")
    assert reader.page.locator("main").inner_html() != before
    owner.go("/admin/settings?tab=style")
    owner.page.get_by_role("button", name="Undo it").click()
    owner.page.wait_for_load_state("networkidle")
    reader.go("/")
    assert reader.page.locator("html").get_attribute("data-theme") == "own-1"
    reader.close()


SPACED = """Words before the first section.

## Counts

Section: Numbers

### 3
things

## Across

Section: Numbers
Width: Wide

### 4
more things

## Welcome

Section: Hero
Style: Window

A line under the heading.

## Last

Section: Numbers
{own}

### 5
things
"""
# from the foot of a section to the top of the next one's heading: a wide
# screen, then a phone (px) - 0.5, 1.5 and 3 inches wide, scaled down on a phone
GAPS = {"small": (48, 32), "medium": (144, 80), "large": (288, 144)}
HEADINGS = ["Counts", "Across", "Welcome", "Last"]
MEASURE = """(names) => {
    const sections = [...document.querySelectorAll('article [data-section]')];
    const tops = names.map(n => [...document.querySelectorAll('article h2')]
        .find(h => h.textContent.includes(n)).getBoundingClientRect().top);
    return names.slice(1).map((_, i) => Math.round(tops[i + 1] - sections[i].getBoundingClientRect().bottom));
}"""


def _save_space(w):
    # a choice saves as it's made
    w.page.wait_for_load_state("networkidle")
    w.page.wait_for_timeout(800)


def _gaps(reader, path):
    gaps = {}
    for width in (1400, 375):
        reader.page.set_viewport_size({"width": width, "height": 900})
        reader.go(path)
        gaps[width] = reader.page.evaluate(MEASURE, HEADINGS)
    return gaps


def test_space_between_sections_is_as_big_as_it_says(owner, browser, site):
    path = publish(owner, "Spaced out", SPACED.format(own=""))
    reader = Window(browser, site["base"])
    for space, (wide, phone) in GAPS.items():
        owner.go("/admin/settings?tab=header&panel=header-width")
        owner.page.locator(f"input[name=section_space][value={space}]").check(force=True)
        _save_space(owner)
        gaps = _gaps(reader, path)
        for got, want, where in ((gaps[1400], wide, "wide"), (gaps[375], phone, "phone")):
            assert all(abs(g - want) <= 8 for g in got), f"{space} on a {where} screen: {got}, want {want}"
    # one section's own Space: sets the room above it, whatever the site says
    owner.go("/admin/settings?tab=header&panel=header-width")
    owner.page.locator("input[name=section_space][value=medium]").check(force=True)
    _save_space(owner)
    own =publish(owner, "Spaced by one", SPACED.format(own="Space: Large"))
    gaps = _gaps(reader, own)
    assert abs(gaps[1400][-1] - 288) <= 8 and abs(gaps[375][-1] - 144) <= 8, gaps
    assert all(abs(g - 288) > 100 for g in gaps[1400][:-1]), gaps
    reader.close()


def test_a_picture_card_opens_from_anywhere_on_it(owner, browser, site):
    """In the blog list, a post opens from anywhere on its card - its
    summary, not only its title - as on most blogs. Magazine's big card
    first, then its smaller ones."""
    first = publish(owner, "The older one", "A summary to click on, below the title.")
    newest = publish(owner, "The newest one", "The big card's summary, below the title.")
    owner.go("/admin/settings?tab=blog&panel=blog-layout")
    owner.page.locator("label:has(input[name=roll_style][value=magazine])").click()
    _save_space(owner)
    reader = Window(browser, site["base"])
    reader.go("/")
    reader.page.get_by_text("The big card's summary").first.click()
    reader.page.wait_for_url(f"**{newest}")
    reader.go("/")
    reader.page.get_by_text("A summary to click on").first.click()
    reader.page.wait_for_url(f"**{first}")
    reader.close()
    owner.go("/admin/settings?tab=blog&panel=blog-layout")
    owner.page.locator("label:has(input[name=roll_style][value=list])").click()
    _save_space(owner)


def test_one_card_a_row_puts_its_words_under_or_on_the_picture(owner, browser, site, tmp_path):
    """With Cards one in a row, the owner chooses where a post's title and
    summary go: under its picture, a wide card, or on it, in a box only as
    wide as its words, so most of the picture shows."""
    shot = tmp_path / "journey-wide-card.png"
    Image.new("RGB", (1500, 600), (70, 110, 160)).save(shot)
    owner.go("/admin/media")
    owner.page.set_input_files("input[name=image]", [str(shot)])
    owner.page.wait_for_load_state("networkidle")
    owner.page.locator("img[src*='journey-wide-card']").first.wait_for(state="attached")
    src = owner.page.locator("img[src*='journey-wide-card']").first.get_attribute("src").split("?")[0]
    owner.go("/admin/new")
    write(owner, "A wide card", "Its summary, under or on the picture.")
    owner.page.evaluate("() => togglePostSettings(true)")
    owner.page.locator("#cover_image").fill(src)
    owner.page.locator("#post-settings-panel input[name=published]").check()
    save(owner)
    owner.go("/admin/settings?tab=blog&panel=blog-layout")
    owner.page.locator("label:has(input[name=roll_style][value=cards])").click()
    _save_space(owner)
    where = owner.page.locator("input[name=single_card_words][value=on]")
    assert not where.is_visible()  # only with one card a row
    owner.page.locator("label:has(input[name=cards_per_row][value='1'])").click()
    _save_space(owner)
    assert where.is_visible()

    reader = Window(browser, site["base"], width=1280, height=900)
    reader.go("/")
    title = reader.page.get_by_role("link", name="A wide card", exact=True).last
    picture = reader.page.locator("main figure").first
    assert picture.bounding_box()["y"] + picture.bounding_box()["height"] <= title.bounding_box()["y"]

    owner.page.locator("label:has(input[name=single_card_words][value=on])").click()
    _save_space(owner)
    reader.go("/")
    words = reader.page.get_by_text("Its summary, under or on the picture.").locator("xpath=..")
    assert "journey-wide-card" in (card_style := reader.page.locator("main [data-click-row]").first
                                   .get_attribute("style") or ""), card_style
    card = reader.page.locator("main [data-click-row]").first
    box, frame = words.bounding_box(), card.bounding_box()
    assert reader.page.locator("main figure").count() == 0
    assert box["width"] < frame["width"] * 0.75 and frame["width"] / frame["height"] > 2, (box, frame)
    reader.close()

    owner.page.locator("label:has(input[name=single_card_words][value=under])").click()
    owner.page.locator("label:has(input[name=cards_per_row][value='2'])").click()
    owner.page.locator("label:has(input[name=roll_style][value=list])").click()
    _save_space(owner)


def test_sections_appear_once_turned_on_and_same_on_every_page_stops_them(owner, browser, site):
    """Sections appear is off to start with. Turned on, a post's writing
    comes into view as it scrolls in - a post with no sections too - while
    what's on the screen as it opens is there at once. Same on every page,
    with Sections appear off, stops a section's own Appear: line too."""
    long = "\n\n".join(f"## Part {n}\n\nWords for part {n}, " + "more words " * 20 for n in range(1, 11))
    plain = publish(owner, "Plain writing that rises", long, pasted=True)
    landing = publish(owner, "A landing page", "## Features\nSection: Features\nAppear: Rise\n\n### One\n\nA.\n\n"
                      "### Two\n\nB.\n\n" + long, pasted=True)
    owner.go("/admin/settings?tab=style&panel=style-motion")
    how = owner.page.locator("input[name=section_motion][value=fade]")
    assert not how.is_visible()
    owner.page.locator("label:has(input[name=sections_appear])").click()
    _save_space(owner)
    assert how.is_visible() and how.is_checked()

    reader = Window(browser, site["base"])
    reader.go(plain)
    # block by block: each heading with its wrapper, each paragraph
    first = reader.page.locator("[data-post-body] [data-writing]").first
    last = reader.page.locator("[data-post-body] [data-writing]").last
    assert first.get_attribute("data-revealed") is not None  # at once, no waiting
    assert last.get_attribute("data-revealed") is None
    last.scroll_into_view_if_needed()
    reader.page.wait_for_timeout(600)
    assert last.get_attribute("data-revealed") is not None

    owner.page.locator("label:has(input[name=sections_appear])").click()
    owner.page.locator("label:has(input[name=section_motion_everywhere])").click()
    _save_space(owner)
    reader.go(landing)
    section = reader.page.locator('[data-section="features"]').first
    assert section.get_attribute("data-reveal") == "none"
    assert reader.page.locator(".reveal-item:not([data-revealed])").count() == 0  # nothing waits to come in
    reader.close()
    owner.page.locator("label:has(input[name=section_motion_everywhere])").click()
    _save_space(owner)


def test_the_preview_stays_on_the_page_you_went_to(owner, site):
    """Preview mode: follow a link in the preview to another page, change
    a setting, and the preview shows that page with the change - not the
    page it opened on."""
    post = publish(owner, "Somewhere to go", "A post to open in the preview.")
    publish(owner, "Newer than that", "The menu's own A post is this one.")
    owner.page.set_viewport_size({"width": 1400, "height": 900})
    owner.go("/admin/settings?tab=style&panel=style-colours")
    owner.page.get_by_role("button", name="Preview mode").click()
    frame = owner.page.frame_locator("iframe[data-preview-frame]")
    frame.locator(f"a[href='{post}']").first.click()
    owner.page.wait_for_timeout(1500)
    url = owner.page.locator("iframe[data-preview-frame]").evaluate("f => f.contentWindow.location.pathname")
    assert url == post
    # a change to a setting: the preview reloads, on the same post
    owner.page.locator("label:has(input[name=theme][value=emerald])").click()
    owner.page.wait_for_timeout(2500)
    shown = owner.page.locator("iframe[data-preview-frame]")
    assert shown.evaluate("f => f.contentWindow.location.pathname") == post
    assert "design_preview=" in shown.evaluate("f => f.contentWindow.location.search")
    assert shown.evaluate("f => f.contentDocument.documentElement.dataset.theme") == "emerald"
    # and the menu above it names that page
    assert "Somewhere to go" in owner.page.locator("[data-preview-path] + button").inner_text()


def test_the_owner_moves_a_social_link_with_its_button_and_hears_where_it_went(owner, browser, site):
    """Settings > Profile > Social links: Move down puts the first row
    second, the order field follows, and a screen reader is told where
    the row went."""
    owner.go("/admin/settings?tab=profile")
    owner.page.locator("[data-panel] > h2 button:has-text('Social links')").first.click()
    rows = owner.page.locator("[data-sortable] > li")
    first, second = rows.nth(0).get_attribute("data-key"), rows.nth(1).get_attribute("data-key")
    total = rows.count()
    rows.nth(0).locator("button[data-sort-move=down]:visible").click()
    assert [rows.nth(0).get_attribute("data-key"), rows.nth(1).get_attribute("data-key")] == [second, first]
    order = owner.page.locator("input[name=social_order]").input_value().split(",")
    assert order[:2] == [second, first]
    assert owner.page.locator("#sort-status").text_content() == f"Moved to 2 of {total}"
    assert owner.page.locator("#sort-status").get_attribute("role") == "status"


def test_the_chosen_tab_still_shows_in_high_contrast(owner):
    """Windows High Contrast drops backgrounds: the chosen tab keeps an
    outline in the system's own highlight colour."""
    owner.page.emulate_media(forced_colors="active")
    owner.go("/admin/comments")
    style = owner.page.locator(".tab-active").first.evaluate("el => getComputedStyle(el).outlineStyle")
    assert style == "solid"
    owner.page.emulate_media(forced_colors="none")


def _posts_written_in(w, name):
    """Settings > Language and time: the language the posts are written in,
    picked from its list as the owner does."""
    w.go("/admin/settings?tab=language")
    w.page.locator("#site_language-label").click()
    w.page.locator("[data-combo] [data-value]", has_text=name).first.click()
    w.page.wait_for_load_state("networkidle")
    w.page.wait_for_timeout(500)


def test_a_site_in_arabic_reads_right_to_left(owner, browser, site, tmp_path):
    """The owner says the posts are in Arabic: the site reads right to
    left, and a slider's Next arrow is on the left and moves it on."""
    w = owner
    shot = tmp_path / "journey-rtl.png"
    Image.new("RGB", (800, 600), (40, 120, 90)).save(shot)
    w.go("/admin/media")
    w.page.set_input_files("input[name=image]", [str(shot)])
    w.page.wait_for_load_state("networkidle")
    w.page.locator("img[src*='journey-rtl']").first.wait_for(state="attached")
    src = w.page.locator("img[src*='journey-rtl']").first.get_attribute("src").split("?")[0]
    slug = publish(w, "Fog slider", f"```gallery slider\n{src} | One\n{src} | Two\n{src} | Three\n```")
    _posts_written_in(w, "العربية")
    try:
        reader = Window(browser, site["base"])
        reader.go(slug)
        assert reader.page.evaluate("() => document.documentElement.dir") == "rtl"
        slider = reader.page.locator(".gallery-slider[role=region]")
        slider.scroll_into_view_if_needed()
        back, on = slider.locator(":scope > button").all()
        assert on.bounding_box()["x"] < back.bounding_box()["x"]
        on.click()
        reader.page.wait_for_function(
            "() => document.querySelector('.gallery .slider-count').textContent.trim().startsWith('2')", timeout=5000)
        reader.close()
    finally:
        _posts_written_in(w, "English")


def test_a_page_writes_nothing_the_security_policy_reports(browser, site, set_up):
    reader = Window(browser, site["base"])
    reader.page.add_init_script(
        "window.reported = []; document.addEventListener('securitypolicyviolation',"
        " e => reported.push(e.effectiveDirective + ' ' + e.sourceFile + ' ' + e.sample))")
    reader.go("/")
    assert reader.page.evaluate("reported") == []
    reader.close()


FOLD = """press => new Promise(done => {
  const card = document.querySelector('[data-panel=integrations-stock]'), button = card.querySelector('h2 > button');
  const heights = [], start = performance.now();
  button.click();
  (function frame() {
    heights.push(Math.round(card.getBoundingClientRect().height));
    if (press && performance.now() - start > press) { press = 0; button.click(); }
    if (performance.now() - start < 900) requestAnimationFrame(frame); else done(heights);
  })();
})"""


def test_a_settings_card_folds_smoothly(owner):
    owner.go("/admin/settings?tab=integrations")
    opened, closed = owner.page.evaluate(FOLD, 0), owner.page.evaluate(FOLD, 0)
    shut, full = opened[0], opened[-1]
    assert full > shut + 100 and closed[-1] == shut
    for heights in (opened, closed):
        # on its way, not still and then there in one jump
        assert len({h for h in heights if shut < h < full}) >= 4, heights
    assert opened == sorted(opened) and closed == sorted(closed, reverse=True)
    # pressed again half-way, it turns back and ends shut
    turned = owner.page.evaluate(FOLD, 120)
    assert shut < max(turned) < full and turned[-1] == shut
    assert owner.page.locator("[data-panel=integrations-stock] h2 > button").get_attribute("aria-expanded") == "false"


# every frame from the first paint on: how visible the first section is, and how far down the page is
WATCH = """window.seen = []; (function frame() {
  const first = document.querySelector('[data-section]');
  if (first) seen.push([+getComputedStyle(first).opacity, Math.round(scrollY)]);
  requestAnimationFrame(frame);
})();"""


def test_a_page_opens_still_and_back_returns_to_the_place(owner, browser, site):
    """Sections appear: what's on the screen as a page opens stays put - it
    showed, vanished and came in again. And Back to a place far down a
    long page is there at once, not a glide from the top past every
    section coming in."""
    section = "## Part {n}\n\nSection: Features\nAppear: Rise\n\n### One\n\n" + "A few words.\n\n"
    long = publish(owner, "A long page of parts", "".join(section.format(n=n) for n in range(1, 31)), pasted=True)
    other = publish(owner, "Somewhere else", "A short post.")
    reader = Window(browser, site["base"])
    reader.page.set_viewport_size({"width": 1280, "height": 900})
    reader.page.add_init_script(WATCH)
    reader.go(long)
    reader.page.wait_for_timeout(1500)
    shown = [opacity for opacity, _ in reader.page.evaluate("seen")]
    assert len(shown) > 20 and min(shown) == 1, shown[:60]

    # one further down still comes in as it's scrolled to
    last = reader.page.locator(".reveal-item").last
    assert last.get_attribute("data-revealed") is None
    last.scroll_into_view_if_needed()
    reader.page.wait_for_timeout(2500)
    assert last.get_attribute("data-revealed") is not None and last.evaluate("n => n.style.animation") != "none"
    place = reader.page.evaluate("Math.round(scrollY)")
    assert place > 2000

    reader.go(other)
    reader.page.go_back()
    reader.page.wait_for_timeout(1500)
    trail = [y for _, y in reader.page.evaluate("seen")]
    assert abs(trail[-1] - place) < 5
    # at the top until the browser puts it back, then there: nowhere between
    assert not [y for y in trail if 5 < y < place - 5], trail[:60]
    reader.close()


# how far the page moved by itself as it opened, added up (a layout shift, 0 is none)
MOVED = """window.moved = 0;
new PerformanceObserver(list => list.getEntries().forEach(e => { moved += e.value; }))
  .observe({type: 'layout-shift', buffered: true});"""


def test_a_long_contents_list_is_in_place_as_the_page_opens(owner, browser, site):
    """It showed in full above the writing, then moved to the margin - or
    folded, on a phone - and the whole page jumped up."""
    headings = "".join(f"## Part {n}\n\nA few words.\n\n### More on {n}\n\nAnd more.\n\n" for n in range(1, 16))
    post = publish(owner, "Many headings", headings, pasted=True)
    for size in ((1280, 900), (375, 812)):
        reader = Window(browser, site["base"])
        reader.page.set_viewport_size({"width": size[0], "height": size[1]})
        reader.page.add_init_script(MOVED)
        reader.go(post)
        reader.page.wait_for_timeout(1000)
        contents = reader.page.locator("[data-panel=toc] h2 button")
        assert contents.get_attribute("aria-expanded") == ("true" if size[0] > 1000 else "false")
        assert reader.page.evaluate("moved") < 0.01, size
        # and it still opens and folds
        contents.click()
        reader.page.wait_for_timeout(600)
        assert contents.get_attribute("aria-expanded") == ("false" if size[0] > 1000 else "true")
        reader.close()


def test_a_number_starts_at_nothing_and_counts_up(owner, browser, site):
    """It came into view at its figure, dropped to 0 and then counted."""
    post = publish(owner, "In numbers", "A line.\n\n" * 30 + "## Figures\n\nSection: Numbers\n\n### 41\n\nsections")
    reader = Window(browser, site["base"])
    reader.page.set_viewport_size({"width": 1280, "height": 700})
    reader.go(post)
    reader.page.wait_for_timeout(600)
    number = reader.page.locator("[data-count-up]")
    reader.page.evaluate("""() => { window.figures = []; const n = document.querySelector('[data-count-up]');
        (function frame() {
          if (n.getBoundingClientRect().top < innerHeight) figures.push(parseInt((n.querySelector('[aria-hidden]') || n).textContent));
          requestAnimationFrame(frame);
        })(); }""")
    reader.page.mouse.move(600, 300)
    for _ in range(40):
        if number.evaluate("n => n.getBoundingClientRect().bottom < innerHeight - 60"):
            break
        reader.page.mouse.wheel(0, 100)
        reader.page.wait_for_timeout(60)
    reader.page.wait_for_timeout(1800)
    figures = reader.page.evaluate("figures")
    assert figures[0] == 0 and figures[-1] == 41 and figures == sorted(figures), figures[:40]
    assert number.inner_html().strip() == "41"
    reader.close()


def _watch(w):
    """What a script moves from here on, by its first words."""
    w.page.evaluate("""() => { window.moved = []; const was = Element.prototype.animate;
        Element.prototype.animate = function (how) {
          moved.push([this.innerText.trim().split('\\n')[0], how[0].transform ? 'slides' : 'fades in']);
          return was.apply(this, arguments); }; }""")


def test_a_page_fades_into_the_next(browser, site, owner):
    """Settings > Style > Animations: the browser's own page transition,
    and the page's own fade left out - not at all with reduce motion."""
    post = publish(owner, "Faded into", "Words.")
    for reduce in (False, True):
        w = Window(browser, site["base"])
        try:
            w.page.add_init_script("addEventListener('pagereveal', e => { window.fading = !!e.viewTransition; })")
            if reduce:
                w.page.emulate_media(reduced_motion="reduce")
            w.go("/blog")
            w.page.get_by_role("link", name="Faded into").first.click()
            w.page.wait_for_url("**" + post)
            w.page.wait_for_load_state("networkidle")
            assert w.page.evaluate("window.fading") is not reduce
            assert w.page.evaluate("getComputedStyle(document.getElementById('page-content')).animationName") == "none"
            # on to a page that doesn't fade: called off, with no script error (close() checks)
            w.page.evaluate("() => { const a = document.createElement('a'); a.href = '/login'; document.body.append(a); a.click(); }")
            w.page.wait_for_url("**/login")
            w.page.wait_for_load_state("networkidle")
        finally:
            w.close()


def test_rows_slide_into_place(owner):
    """A post moved to trash: the rows under it slide up, and it fades
    back in with Undo. A row moved with its arrow slides too. With reduce
    motion, nothing moves."""
    w = owner
    for title in ("Row one", "Row two", "Row three"):
        publish(w, title, "Words.")
    w.go("/admin/posts?q=Row")  # these three, whatever else is on the site
    _watch(w)

    def places():
        """Each row's top: three posts of one day come in any order."""
        return w.page.evaluate("""() => Object.fromEntries([...document.querySelectorAll('[data-tick-row]')]
            .map(r => [r.innerText.trim().split('\\n')[0], Math.round(r.getBoundingClientRect().top)]))""")

    def slid(before, after):
        return {row for row in after if row in before and after[row] != before[row]}

    def trash():
        row = w.page.locator("[data-tick-row]", has_text=top)
        row.get_by_role("button", name="More").click()
        w.page.locator("[popover]:popover-open").get_by_role("button", name="Trash").click()
        w.page.locator("dialog[open]").get_by_role("button", name="Trash").click()
        row.wait_for(state="detached")

    def settled():
        w.page.wait_for_function("() => !document.getAnimations().some(a => a.effect.target.matches('[data-tick-row]'))")
        return places()

    before = settled()
    top = min(before, key=before.get)  # the one with the others under it
    trash()
    moved, after = dict(w.page.evaluate("moved")), settled()
    assert set(before) == {"Row one", "Row two", "Row three"} and set(after) == set(before) - {top}
    assert slid(before, after) == set(after), "the rows under it moved up"
    assert moved == dict.fromkeys(slid(before, after), "slides")
    w.page.evaluate("window.moved.length = 0")
    w.page.get_by_role("button", name="Undo").click()
    w.page.locator("[data-tick-row]", has_text=top).wait_for()
    moved, back = dict(w.page.evaluate("moved")), settled()
    assert moved == {**dict.fromkeys(slid(after, back), "slides"), top: "fades in"}

    w.page.emulate_media(reduced_motion="reduce")
    w.page.evaluate("window.moved.length = 0")
    trash()
    assert w.page.evaluate("moved") == []
    w.page.emulate_media(reduced_motion="no-preference")

    w.go("/admin/settings?tab=profile")
    row = w.page.locator("[data-sortable] > li").first
    row.scroll_into_view_if_needed()
    _watch(w)
    row.locator("[data-sort-move=down]").first.click()
    assert [how for _, how in w.page.evaluate("moved")] == ["slides", "slides"]
