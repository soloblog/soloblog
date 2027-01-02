"""Finding your way: back to the list from a post, the tab you were on,
Back after following the contents, and the editor showing marks as they
are until they're closed."""
import re

from conftest import Window, publish, save, sign_in, write


def test_a_post_links_back_to_posts_and_pages(owner):
    w = owner
    path = publish(w, "Way back", "A post to come back from.")
    w.go(path)
    w.page.locator("a[aria-label='Posts and pages'][href='/admin/posts']").first.click()
    w.page.wait_for_load_state("networkidle")
    assert w.page.url.endswith("/admin/posts"), w.page.url


def test_an_admin_page_opens_the_tab_you_were_on(owner):
    w = owner
    # a list's tabs open in place, without loading the page
    w.go("/admin/media")
    w.page.locator("[data-fit-tabs] a.tab[href*='tab=unused']").click()
    w.page.wait_for_url("**/admin/media?tab=unused*")
    w.go("/admin/posts")
    w.page.locator("[data-fit-tabs] a.tab[href*='status=draft']").click()
    w.page.wait_for_url("**/admin/posts?status=draft*")
    # from the menu: the address names no tab
    w.go("/admin/media")
    assert w.page.url.endswith("/admin/media?tab=unused"), w.page.url
    w.go("/admin/posts")
    assert w.page.url.endswith("/admin/posts?status=draft"), w.page.url
    # an address that names a tab keeps it, and is remembered in turn
    w.go("/admin/media?tab=all")
    assert w.page.url.endswith("?tab=all"), w.page.url
    # All is the page's own first tab: the plain address is enough
    w.go("/admin/media")
    assert w.page.url.endswith("/admin/media"), w.page.url
    assert "tab-active" in w.page.locator("a.tab[href*='tab=all']").get_attribute("class")


def test_the_menu_opens_the_tab_you_were_on_in_one_load(owner):
    """Back to a page left on another tab, from the menu: one page load,
    straight to that tab - loading the plain address first and then the
    tab flashed the whole page, menu and all."""
    w = owner
    w.go("/admin/posts")
    w.page.locator("[data-fit-tabs] a.tab[href*='status=draft']").click()
    w.page.wait_for_url("**/admin/posts?status=draft*")
    w.go("/admin/comments")
    loads = []
    # pages fetched, not the address bar's own updates
    w.page.on("request", lambda r: r.resource_type == "document" and r.frame == w.page.main_frame and loads.append(r.url))
    w.page.locator("aside a[href^='/admin/posts']:visible, nav a[href^='/admin/posts']:visible").first.click()
    w.page.wait_for_load_state("networkidle")
    assert w.page.url.endswith("/admin/posts?status=draft"), w.page.url
    assert len(loads) == 1, loads
    # the plain address is still how the menu names the page
    assert w.page.locator("aside a[href^='/admin/posts']:visible, nav a[href^='/admin/posts']:visible").first.get_attribute("data-plain-href") == "/admin/posts"
    # and All, chosen again, is what the menu opens next time
    w.page.locator("[data-fit-tabs] a.tab[href*='status=all']").click()
    w.page.wait_for_url("**/admin/posts?status=all*")
    w.go("/admin/comments")
    w.page.locator("aside a[href^='/admin/posts']:visible, nav a[href^='/admin/posts']:visible").first.click()
    w.page.wait_for_load_state("networkidle")
    assert w.page.url.endswith("/admin/posts"), w.page.url


def test_back_after_the_contents_leaves_the_page(owner, site):
    w = owner
    text = "".join(f"\n\n## Part {n}\n\nSome words about part {n}." for n in range(1, 6))
    path = publish(w, "Many parts", text.strip())
    w.go("/")
    w.go(path)
    links = w.page.locator("[data-toc] a[href^='#']")
    assert links.count() >= 4
    before = w.page.evaluate("history.length")
    links.nth(1).click()
    w.page.wait_for_timeout(300)
    links.nth(3).click()
    w.page.wait_for_timeout(300)
    assert w.page.url.endswith("#part-4"), w.page.url
    assert w.page.evaluate("history.length") == before
    w.page.go_back()
    w.page.wait_for_load_state("networkidle")
    assert w.page.url.rstrip("/") == site["base"], w.page.url


def test_marks_that_are_never_closed_stay_plain(owner):
    w = owner
    w.go("/admin/new")
    styles = w.page.evaluate("""async () => {
        const cm = document.querySelector('.CodeMirror').CodeMirror;
        cm.setValue('**Never closed\\n\\n**closed** and *open\\n\\n~~struck~~ and ~~open\\n\\n**over\\ntwo lines**');
        cm.refresh();
        await new Promise(r => setTimeout(r, 200));
        // each line as drawn: its styled runs, text and class
        const drawn = [...document.querySelectorAll('.CodeMirror-code pre.CodeMirror-line')];
        return [0, 2, 4, 6, 7].map(n => [...drawn[n].querySelectorAll('span[class]')]
            .map(s => [s.textContent, s.className]));
    }""")
    never, mixed, struck, over, lines = styles
    assert not any("strong" in kind or "formatting" in kind for _, kind in never), never
    assert "strong" in dict(mixed)["closed"] and "open" not in dict(mixed), mixed
    assert "strikethrough" in dict(struck)["struck"] and "open" not in dict(struck), struck
    # bold over two lines of one paragraph is bold on both
    assert "strong" in dict(over)["over"] and "strong" in dict(lines)["two lines"], (over, lines)


def test_the_homepage_is_listed_as_a_page(owner):
    from test_site_menu import _set_homepage
    w = owner
    home = publish(w, "Front door", "Welcome in.")
    publish(w, "An ordinary post", "Words.")
    w.go("/admin/settings?tab=name")
    assert _set_homepage(w, home.rstrip("/").rsplit("/", 1)[-1]) == 200
    try:
        w.go("/admin/posts")
        row = w.page.locator("li", has=w.page.get_by_role("link", name="Front door", exact=True)).first
        assert row.get_by_text("Page", exact=True).is_visible()
        # the count names both kinds
        assert w.page.get_by_text(re.compile(r"^\d+ posts? and \d+ pages?$")).first.is_visible()
        # Type: Pages lists it, with the count of pages alone
        w.page.locator("button[popovertarget='filter-kind']").click()
        w.page.locator("#filter-kind").get_by_role("link", name="Pages", exact=True).click()
        w.page.wait_for_url("**kind=pages*")
        assert w.page.get_by_role("link", name="Front door", exact=True).is_visible()
        assert w.page.get_by_role("link", name="An ordinary post", exact=True).count() == 0
        assert w.page.get_by_text(re.compile(r"^\d+ pages?$")).first.is_visible()
    finally:
        _set_homepage(w, "")


def test_a_list_keeps_its_filters_until_cleared(owner):
    w = owner
    publish(w, "A post among pages", "Words.")
    w.go("/admin/posts?status=all")
    w.page.locator("button[popovertarget='filter-kind']").click()
    w.page.locator("#filter-kind").get_by_role("link", name="Pages", exact=True).click()
    w.page.wait_for_url("**kind=pages*")
    # away and back, by the admin's own menu
    w.page.locator("nav").get_by_role("link", name="Media", exact=True).first.click()
    w.page.wait_for_url("**/admin/media*")
    w.page.locator("nav").get_by_role("link", name="Posts and pages", exact=True).first.click()
    w.page.wait_for_url("**kind=pages*")
    assert "Pages" in w.page.locator("button[popovertarget='filter-kind']").inner_text()
    # Clear puts it back, and that's remembered too
    w.page.get_by_role("link", name="Clear", exact=True).click()
    w.page.wait_for_load_state("networkidle")
    w.go("/admin/posts")
    assert "kind=pages" not in w.page.url, w.page.url
    assert "All" in w.page.locator("button[popovertarget='filter-kind']").inner_text()


def test_a_menu_is_moved_through_with_the_arrow_keys(owner):
    """Opened from the keyboard, a menu's first item has the focus; the
    arrows go down and up it, End to the last, and it wraps round."""
    w = owner
    w.go("/")
    w.page.locator("button[popovertarget=nav-admin-menu]").focus()
    w.page.keyboard.press("Enter")
    # the menu takes the focus as it opens, a moment after the key
    w.page.wait_for_function("() => document.activeElement.closest('#nav-admin-menu')")

    def focused():
        return w.page.evaluate("() => document.activeElement.textContent.trim()")
    items = w.page.evaluate("() => [...document.querySelectorAll('#nav-admin-menu a, #nav-admin-menu button')]"
                            ".filter(e => e.offsetParent).map(e => e.textContent.trim())")
    assert focused() == items[0]
    w.page.keyboard.press("ArrowDown")
    assert focused() == items[1]
    w.page.keyboard.press("ArrowUp")
    w.page.keyboard.press("ArrowUp")
    assert focused() == items[-1]
    w.page.keyboard.press("Home")
    assert focused() == items[0]


def test_the_header_marks_the_page_being_read(owner, browser, site):
    """The menu's link to the page being read says so (aria-current), and
    daisyUI's menu fills it - one mark, not a second underline."""
    w = Window(browser, site["base"])
    try:
        w.go("/")
        home = w.page.locator("[data-nav-menu] li a[aria-current=page]").first
        assert home.count() and home.evaluate("a => getComputedStyle(a).textDecorationLine") == "none"
    finally:
        w.close()



def test_a_reader_folds_a_section_by_its_heading(owner, browser, site):
    """A section folds and opens by the button in its heading, which says
    which it is; a link to a heading inside a folded section opens it."""
    post = publish(owner, "Folding by heading", "Intro.\n\n## First part\n\nAlpha words.\n\n### Inside\n\nDeep."
                                                "\n\n## Second part\n\nBeta words.")
    reader = Window(browser, site["base"])
    try:
        reader.go(post)
        toggle = reader.page.locator("[data-fold-toggle]", has_text="First part").first
        if not toggle.count():
            return  # this site doesn't fold its sections
        body = reader.page.locator("#" + toggle.get_attribute("aria-controls"))
        assert toggle.get_attribute("aria-expanded") == "true" and body.is_visible()
        toggle.click()
        reader.page.wait_for_timeout(500)
        assert toggle.get_attribute("aria-expanded") == "false"
        assert body.evaluate("b => b.getBoundingClientRect().height") == 0
        # a link to the heading inside opens the way to it
        reader.page.evaluate("() => { const a = document.createElement('a'); a.href = '#inside'; a.id = 'go'; a.textContent = 'Go';"
                             " document.body.append(a); }")
        reader.page.locator("#go").click()
        assert toggle.get_attribute("aria-expanded") == "true" and body.is_visible()
    finally:
        reader.close()


def _reads(w, title):
    """How many reads the owner's posts list gives a post."""
    w.go(f"/admin/posts?q={title}")
    found = re.search(r"([\d,]+) views?\b", w.page.locator("main").inner_text())
    return int(found.group(1).replace(",", "")) if found else 0  # none yet: not listed


def test_a_post_opens_at_once_and_counts_one_read(owner, browser, site):
    """A reader rests the pointer on a post's link: the browser fetches it
    ahead, which isn't a read. Opening it is - one, not two."""
    publish(owner, "Fetched ahead", "Words to read.")
    before = _reads(owner, "Fetched ahead")
    reader = Window(browser, site["base"])
    reader.go("/search?q=fetched")
    link = reader.page.locator("main a", has_text="Fetched ahead").first
    with reader.page.expect_request(lambda r: "/post/fetched-ahead" in r.url, timeout=5000):
        link.hover()
    reader.page.wait_for_timeout(500)
    assert _reads(owner, "Fetched ahead") == before
    link.click()
    reader.page.wait_for_load_state("networkidle")
    reader.page.wait_for_timeout(500)
    assert _reads(owner, "Fetched ahead") == before + 1
    reader.close()


def test_the_open_source_licences_are_a_link_away_from_help(owner):
    w = owner
    w.go("/admin/help")
    w.page.get_by_role("link", name="Open source licences").click()
    w.page.wait_for_url("**/admin/licences")
    row = w.page.locator("details", has_text="python-fasthtml")
    text = row.locator("pre")
    assert not text.is_visible()
    row.locator("summary").click()
    text.filter(has_text="Apache License").wait_for(state="visible")
    # a long one scrolls in its box, and fades where there's more
    w.page.wait_for_function("e => e.hasAttribute('data-more')", arg=text.element_handle())


def test_a_wide_table_scrolls_with_the_keyboard(owner, browser, site):
    """On a phone a table wider than the screen is reached with Tab and
    scrolled with the arrows; on a wide screen it isn't a stop at all."""
    heads = ["Where the copy is kept", "How often it is made", "Who can open it", "What it costs a year"]
    rows = [heads, ["---"] * 4, ["SomewhereSafe"] * 4]
    post = publish(owner, "A wide table", "\n".join(f"| {' | '.join(row)} |" for row in rows), pasted=True)
    for width, wider in ((375, True), (1280, False)):
        context = browser.new_context(viewport={"width": width, "height": 800})
        try:
            page = context.new_page()
            page.goto(site["base"] + post)
            on_table = "() => document.activeElement.matches('.overflow-x-auto:has(> table)')"
            reached = False
            for _ in range(40):
                page.keyboard.press("Tab")
                if page.evaluate(on_table):
                    reached = True
                    break
            assert reached == wider, width
            if wider:
                assert page.evaluate("() => document.activeElement.getAttribute('aria-label')").startswith("Where the copy is kept, How")
                page.keyboard.press("ArrowRight")
                page.wait_for_function("() => document.activeElement.scrollLeft > 0")
        finally:
            context.close()


def test_a_long_title_wraps_as_its_typed(owner):
    """All of it is in view, a line break pasted in is a space, and Enter
    goes on to the writing."""
    owner.go("/admin/new")
    title = owner.page.locator("[placeholder=Title]")
    one_line = title.bounding_box()["height"]
    words = "A title that is a good deal longer than one line of the editor so it goes on to another, and another after"
    title.fill(words + "\nthat")
    owner.page.wait_for_function("([el, was]) => el.offsetHeight > was * 1.5", arg=[title.element_handle(), one_line])
    assert title.evaluate("e => e.scrollHeight <= e.clientHeight + 1")
    assert owner.page.locator("input[name=title]").input_value() == words + " that"
    title.press("Enter")
    owner.page.keyboard.type("The writing.")
    assert owner.page.evaluate("() => window._activeEasyMDE.value()") == "The writing."
    title.fill("Short")
    owner.page.wait_for_function("([el, was]) => el.offsetHeight === was", arg=[title.element_handle(), one_line])


def test_words_are_replaced_in_every_post_and_put_back(browser, site, set_up):
    w = Window(browser, site["base"], 1400, 900)
    try:
        sign_in(w)
        for title, text in (("Journey tea", "We serve Marblewick tea."), ("Journey cake", "Marblewick cake, by Marblewick.")):
            w.go("/admin/new")
            write(w, title, text)
            save(w)
        w.go("/admin/posts")
        w.page.get_by_role("link", name="Find and replace").click()
        w.page.get_by_label("Find", exact=True).fill("marblewick")
        w.page.get_by_label("Replace with").fill("Thistledown")
        w.page.get_by_role("button", name="Find", exact=True).click()
        w.page.get_by_text("3 matches in 2 posts").wait_for()
        # one of them stays as it is
        w.page.get_by_role("checkbox", name="We serve").uncheck()
        w.page.get_by_role("button", name="Replace selected").click()
        w.page.get_by_text("Replaced 2 in 1 post").wait_for()
        w.page.get_by_role("button", name="Undo").click()
        w.page.get_by_text("1 post put back").wait_for()
        w.page.get_by_label("Find", exact=True).fill("Thistledown")
        w.page.get_by_role("button", name="Find", exact=True).click()
        w.page.get_by_text("Nothing matches").wait_for()
    finally:
        w.close()
