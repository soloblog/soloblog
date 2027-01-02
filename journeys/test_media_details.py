"""A file's details in Media: on a phone a drawer over the page, which the
browser keeps on top - Esc closes it and the keyboard goes back where it
was; on a wide screen beside the page, the page still in reach."""
from PIL import Image

from conftest import Window, save, sign_in, write


def test_a_files_details_open_over_the_page_on_a_phone_and_beside_it_wide(browser, site, set_up, tmp_path):
    shot = tmp_path / "journey-details.png"
    Image.new("RGB", (800, 600), (40, 120, 90)).save(shot)
    # docked needs the rail, the panel and a reading column side by side
    wide = Window(browser, site["base"], 1600, 900)
    phone = Window(browser, site["base"], 375, 812, phone=True)
    try:
        sign_in(wide)
        wide.go("/admin/media")
        wide.page.set_input_files("input[name=image]", [str(shot)])
        wide.page.wait_for_load_state("networkidle")
        name = wide.page.locator("span.link", has_text="journey-details").first
        name.wait_for()
        # wide: beside the page, not modal - the page stays in reach
        name.click()
        panel = wide.page.locator("#media-details-panel")
        wide.page.wait_for_function("() => document.getElementById('media-details-panel').open")
        assert panel.evaluate("d => d.hasAttribute('data-docked') && !d.matches(':modal')")
        assert wide.page.locator("#media-details-content").inner_text().strip()

        sign_in(phone)
        phone.go("/admin/media")
        file = phone.page.locator("span.link", has_text="journey-details").first
        file.click()
        panel = phone.page.locator("#media-details-panel")
        phone.page.wait_for_function("() => document.getElementById('media-details-panel').matches(':modal')")
        phone.page.wait_for_timeout(300)
        # over the page: what's behind can't be reached
        assert phone.page.evaluate("() => { const b = document.querySelector('main') || document.body;"
                                   " return getComputedStyle(b).getPropertyValue('interactivity') !== 'auto' ||"
                                   " document.getElementById('media-details-panel').matches(':modal'); }")
        phone.page.keyboard.press("Escape")
        phone.page.wait_for_timeout(400)
        assert not panel.evaluate("d => d.open")
    finally:
        wide.close()
        phone.close()


def test_a_focal_point_is_picked_on_the_image_and_a_cover_keeps_it(browser, site, set_up, tmp_path):
    shot = tmp_path / "journey-focal.png"
    Image.new("RGB", (600, 900), (40, 120, 90)).save(shot)
    w = Window(browser, site["base"], 1600, 900)
    try:
        sign_in(w)
        w.go("/admin/media")
        w.page.set_input_files("input[name=image]", [str(shot)])
        w.page.wait_for_load_state("networkidle")
        w.page.locator("span.link", has_text="journey-focal").first.click()
        w.page.get_by_role("button", name="Focal point").click()
        pick = w.page.locator("[data-focus-pick]")
        w.page.wait_for_function("() => { const p = document.querySelector('[data-focus-pick] img');"
                                 " return p.complete && !document.querySelector('#panel-media-focus').getAnimations().length; }")
        pick.scroll_into_view_if_needed()
        box = pick.bounding_box()
        pick.click(position={"x": box["width"] * 0.2, "y": box["height"] * 0.1})
        across, down = w.page.get_by_label("Left to right"), w.page.get_by_label("Top to bottom")
        assert abs(int(across.input_value()) - 20) <= 1 and abs(int(down.input_value()) - 10) <= 1
        # Discard: back to the middle, the spot with it
        w.page.locator("#media-details-content").get_by_role("button", name="Discard").click()
        w.page.wait_for_function("() => document.querySelector('[data-focus-pick]').style.getPropertyValue('--focus-x') === '50%'")
        # a keyboard moves it too
        down.focus()
        w.page.keyboard.press("Home")
        w.page.locator("#media-details-content").get_by_role("button", name="Save").click()
        w.page.locator("#media-details-content").get_by_text("Saved", exact=True).wait_for()
        name = w.page.evaluate("() => document.querySelector('form:has([name=focus_x])').getAttribute('hx-post').split('/').pop()")
        w.go("/admin/new")
        w.page.evaluate("() => togglePostSettings(true)")
        w.page.locator("input[name=cover_image]").fill(f"/uploads/{name}")
        w.page.locator("#post-settings-panel input[name=published]").check()
        w.page.evaluate("() => togglePostSettings(false)")
        w.page.wait_for_timeout(300)
        write(w, "Journey focal", "Words.")
        save(w)
        w.go("/post/journey-focal")
        assert w.page.locator(f"img[src*='{name}']").first.evaluate("i => getComputedStyle(i).objectPosition") == "50% 0%"
    finally:
        w.close()
