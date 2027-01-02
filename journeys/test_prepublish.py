"""The check before publishing: switched on, it lists what to look at;
each goes to its place, and the post still saves."""
from conftest import save, write


def _check(w, tag):
    w.go("/admin/new")
    write(w, f"Check {tag}", "Hello.\n\nSee [the shop]() too.\n\nMore.")
    w.page.evaluate("() => togglePostSettings(true)")
    w.page.locator("#post-settings-panel input[name=published]").check()
    listed = w.page.locator("#publish-check")
    listed.get_by_role("button", name="1 link that goes nowhere").click()
    # the cursor is on the link's line
    w.page.wait_for_function("""() => { const cm = window._activeEasyMDE.codemirror;
        return cm.hasFocus() && cm.getLine(cm.getCursor().line).includes('the shop'); }""")
    # the same list beside Save: No summary goes to its field
    w.page.get_by_role("button", name="2 things to check").click()
    w.page.locator("#post-check-list").get_by_role("button", name="No summary").click()
    w.page.wait_for_function("() => document.activeElement.name === 'summary'")
    w.page.keyboard.type("A line about it.")
    save(w)
    assert "/admin/edit/check-" in w.page.url
    # nothing of the bar is pushed off the screen by it
    assert w.page.evaluate("() => { const b = document.getElementById('editor-bar'); return b.scrollWidth <= b.clientWidth + 1; }")
    # the link filled in and saved: nothing left to check
    w.page.get_by_role("button", name="1 thing to check").wait_for()
    w.page.evaluate("() => { const e = window._activeEasyMDE; e.value(e.value().replace('[the shop]()', '[the shop](/shop)')); }")
    save(w)
    assert w.page.locator("#post-check button").count() == 0


def test_publishing_lists_what_to_look_at(owner):
    _check(owner, "desk")


def test_and_on_a_phone(owner_phone):
    _check(owner_phone, "phone")
