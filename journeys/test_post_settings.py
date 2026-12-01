"""Post settings: what a page sets differently from the site shows a bar and Reset
before it's saved, Reset puts it back, and it's still marked after."""
from conftest import Window, publish, save as _save, write as _write  # noqa: F401


def _open_settings(w):
    w.page.evaluate("() => { togglePostSettings(true); document.querySelectorAll('#post-settings-panel "
                    "[data-panel]').forEach(d => setPanel(d, true)); }")


def _field(w, name):
    return w.page.locator(f"#post-settings-panel fieldset:has([name={name}])").first


def _heading(w, key):
    return w.page.locator(f"#post-settings-panel [data-panel={key}] > h2").inner_text().strip()


def _choose(w, name, words):
    """Picks from a choice's list, as a person does."""
    _field(w, name).locator("button[popovertarget]").click()
    w.page.locator("ul[popover]:popover-open button", has_text=words).first.click()


def test_the_bar_and_reset_appear_as_things_change_and_go_with_use_the_sites(owner):
    w = owner
    w.go("/admin/new")
    _write(w, "Changed settings journey", "A page that changes some things from the site.")
    _open_settings(w)
    bar = "data-changed"
    assert _heading(w, "page") == "Page" and _field(w, "toc_style").get_attribute(bar) is None
    # a choice that isn't the site's: tagged at once, and counted
    _choose(w, "toc_style", "Off")
    assert _field(w, "toc_style").get_attribute(bar) is not None
    assert _field(w, "toc_style").get_by_role("button", name="Reset").is_visible()
    assert _heading(w, "page") == "Page · 1 changed"
    # a tick that isn't what the site shows
    w.page.locator("#post-settings-panel label:has(input[name=extras][value=tags])").click()
    assert _heading(w, "page") == "Page · 2 changed"
    # comments off, in the other panel
    w.page.locator("#post-settings-panel label:has(input[name=comments_enabled])").click()
    assert _heading(w, "publishing") == "Publishing · 1 changed"
    # Reset, beside each: a choice empties, a tick goes back
    _field(w, "toc_style").get_by_role("button", name="Reset").click()
    assert w.page.locator("#post-settings-panel select[name=toc_style]").input_value() == ""
    assert _field(w, "toc_style").get_attribute(bar) is None
    assert _field(w, "toc_style").get_by_role("button", name="Reset").is_hidden()
    assert _heading(w, "page") == "Page · 1 changed"
    w.page.locator("#post-settings-panel fieldset:has(input[name=extras]) legend").get_by_role(
        "button", name="Reset").click()
    assert w.page.locator("#post-settings-panel input[name=extras][value=tags]").is_checked()
    assert _heading(w, "page") == "Page"
    w.page.locator("#post-settings-panel fieldset:has(input[name=comments_enabled])").get_by_role(
        "button", name="Reset").click()
    assert _heading(w, "publishing") == "Publishing"


def test_a_changed_setting_is_still_marked_once_saved(owner):
    w = owner
    w.go("/admin/new")
    _write(w, "Wide changed page", "A wide page on a column site.")
    _open_settings(w)
    _choose(w, "page_width", "Wide")
    # the less common ones open their fold
    w.page.locator("#page-more summary").click()
    w.page.locator("#post-settings-panel label:has(input[name=remind_update])").click()
    w.page.locator("#post-settings-panel input[name=published]").check()
    _save(w)
    w.go(w.page.url)
    _open_settings(w)
    assert _heading(w, "page") == "Page · 1 changed"
    assert _field(w, "page_width").get_attribute("data-changed") is not None
    assert w.page.locator("#page-more").get_attribute("open") is not None
    assert w.page.locator("#post-settings-panel input[name=remind_update]").is_checked()
    # back to following the site, saved
    _field(w, "page_width").get_by_role("button", name="Reset").click()
    _save(w)
    w.go(w.page.url)
    _open_settings(w)
    assert _heading(w, "page") == "Page"
    assert w.page.locator("#post-settings-panel select[name=page_width]").input_value() == ""


def test_a_posts_date_is_the_day_it_went_out_and_can_be_changed(owner, browser, site):
    """A draft has no date to choose; once published, Post settings >
    Publishing has its Date - the day it went out - and a reader sees a
    date changed there."""
    w = owner
    w.go("/admin/new")
    _write(w, "Dated by hand", "A post brought over from an older blog.")
    _open_settings(w)
    assert w.page.locator("#post-settings-panel input[name=post_date]").count() == 0
    w.page.locator("#post-settings-panel input[name=published]").check()
    _save(w)
    slug = w.page.url.rstrip("/").rsplit("/", 1)[-1]
    w.go(f"/admin/edit/{slug}")
    _open_settings(w)
    date = w.page.locator("#post-settings-panel input[name=post_date]")
    assert date.input_value()  # today, the day it went out
    date.fill("2020-02-03")
    _save(w)
    reader = Window(browser, site["base"])
    reader.go(f"/post/{slug}")
    assert "2020" in reader.page.locator("main").inner_text()
    reader.close()


def test_on_a_phone_post_settings_open_over_the_editor_as_a_dialog(owner_phone):
    """No room beside the editor: Settings opens the panel over it - the
    browser keeps the editor out of reach, Esc closes it, and the keyboard
    goes back to Settings."""
    w = owner_phone
    w.go("/admin/new")
    button = w.page.locator("#editor-actions [aria-label=Settings], [data-actions-row] [aria-label=Settings]").first
    button.focus()
    button.click()
    panel = w.page.locator("#post-settings-panel")
    w.page.wait_for_function("() => document.getElementById('post-settings-panel').matches(':modal')")
    w.page.wait_for_timeout(300)
    w.page.keyboard.press("Escape")
    w.page.wait_for_timeout(400)
    assert not panel.evaluate("d => d.open")
    assert w.page.evaluate("() => document.activeElement.getAttribute('aria-label')") == "Settings"
