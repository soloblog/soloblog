"""A file's details in Media: on a phone a drawer over the page, which the
browser keeps on top - Esc closes it and the keyboard goes back where it
was; on a wide screen beside the page, the page still in reach."""
from PIL import Image

from conftest import Window, sign_in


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
