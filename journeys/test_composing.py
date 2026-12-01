"""Writing in Chinese, Japanese or Korean: while a word is being composed,
Enter, the arrows and Esc pick and confirm characters - the editor's
title and the Insert search leave them to the input method."""
from conftest import write

# A key pressed while composing, as the browser sends it - Playwright's
# keyboard can't compose
KEY = """(key) => {
    const el = document.activeElement;
    el.dispatchEvent(new KeyboardEvent('keydown', {key, isComposing: true, bubbles: true, cancelable: true}));
    return document.activeElement === el; }"""


def test_enter_in_the_title_confirms_the_word(owner):
    owner.go("/admin/new")
    write(owner, "", "")
    owner.page.evaluate("() => window._activeEasyMDE.titleInput.focus()")
    assert owner.page.evaluate(KEY, "Enter"), "a composed Enter left the title"
    owner.page.keyboard.press("Enter")
    assert owner.page.evaluate("() => document.activeElement.closest('.CodeMirror') !== null")


def test_the_insert_search_while_composing(owner):
    owner.go("/admin/new")
    write(owner, "Composing", "")
    owner.page.evaluate("() => window._activeEasyMDE.openInsert(null)")
    owner.page.wait_for_timeout(300)
    picked = owner.page.locator("#slash-list a[aria-selected=true]").inner_text()
    for key in ("ArrowDown", "Enter", "Escape"):
        owner.page.evaluate(KEY, key)
    assert owner.page.evaluate("() => window._activeEasyMDE.insertOpen()"), "a composed key closed Insert"
    assert owner.page.locator("#slash-list a[aria-selected=true]").inner_text() == picked
    assert owner.page.evaluate("() => window._activeEasyMDE.value()") == ""
    owner.page.keyboard.press("Escape")
    assert not owner.page.evaluate("() => window._activeEasyMDE.insertOpen()")


def test_on_a_phone_go_to_always_offers_a_new_section_in_the_bars_grid(owner_phone):
    """Go to lists the post's sections and, after them, Insert a section… -
    with a section already there too - which opens the phone bar's own
    grid of sections, not Insert's long list."""
    from conftest import write
    w = owner_phone
    w.go("/admin/new")
    write(w, "Sections on a phone", "")
    w.page.evaluate("(t) => window._activeEasyMDE.value(t)", "## Join us\n\nSection: Call to action\n\nCome along.\n")
    w.page.wait_for_timeout(500)
    w.page.locator(".CodeMirror").first.tap()
    w.page.wait_for_timeout(500)
    w.page.locator(".editor-phonebar [data-id=sections-jump]").tap()
    w.page.wait_for_timeout(300)
    adds = w.page.locator("#slash-list a", has_text="Insert a section")
    assert w.page.locator("#slash-list a", has_text="Call to action").count() == 1 and adds.count() == 1
    adds.tap()
    sheet = w.page.locator(".editor-sheet")
    sheet.wait_for()
    assert sheet.locator(".tab-active").inner_text().strip() == "Sections"
    assert w.page.locator("#slash-list").count() == 0
