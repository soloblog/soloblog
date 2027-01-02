"""A passkey: the owner adds one in Settings > Security, logs out, and logs
back in with it - a virtual authenticator standing in for a fingerprint."""
import pytest

from conftest import Window, sign_in

# an older browser, without the converters it now has built in, nor
# passkeys offered in a field's own list
OLDER = """delete PublicKeyCredential.parseCreationOptionsFromJSON;
delete PublicKeyCredential.parseRequestOptionsFromJSON;
delete PublicKeyCredential.prototype.toJSON;
delete PublicKeyCredential.isConditionalMediationAvailable;"""


@pytest.mark.parametrize("older", [False, True], ids=["today", "older-browser"])
def test_add_a_passkey_and_log_in_with_it(browser, site, set_up, older):
    # a passkey belongs to a host name - not an IP address
    w = Window(browser, site["base"].replace("127.0.0.1", "localhost"))
    if older:
        w.page.add_init_script(OLDER)
    cdp = w.context.new_cdp_session(w.page)
    cdp.send("WebAuthn.enable")
    cdp.send("WebAuthn.addVirtualAuthenticator", {"options": {
        "protocol": "ctap2", "transport": "internal", "hasResidentKey": True,
        "hasUserVerification": True, "isUserVerified": True, "automaticPresenceSimulation": True}})
    try:
        sign_in(w)
        w.go("/admin/settings?tab=security")
        w.page.locator("[data-panel] > h2 button:has-text('Passkeys')").first.click()
        w.page.fill("#passkey-name", f"Journey key {older}")
        w.page.get_by_role("button", name="Add a passkey").click()
        w.page.wait_for_url("**toast=Passkey*")
        w.page.wait_for_load_state("networkidle")
        assert f"Journey key {older}" in w.page.content()
        w.go("/admin/posts")
        w.page.locator("button:has-text('Log out')").first.evaluate("b => b.form.requestSubmit()")
        w.page.wait_for_load_state("networkidle")
        if not older:
            # the password field's own list offers the passkey - the test's
            # authenticator picks it at once, where a person would tap it
            w.page.goto("/login")
            w.page.wait_for_url(lambda url: "/login" not in url, timeout=10000)
        else:
            w.go("/login")
            assert "webauthn" in w.page.locator("input[name=password]").get_attribute("autocomplete")
            w.page.get_by_role("button", name="Log in with a passkey").click()
            w.page.wait_for_load_state("networkidle")
            w.page.wait_for_timeout(500)
        assert "/login" not in w.page.url, w.page.locator("#passkey-login-status").text_content()
        assert w.go("/admin/posts").url.endswith("/admin/posts")
    finally:
        w.close()


def test_the_password_can_be_shown_while_typing(browser, site, set_up):
    w = Window(browser, site["base"])
    try:
        w.go("/login")
        box = w.page.locator("input[name=password]")
        box.fill("secret words")
        eye = w.page.locator("[data-password-toggle]").first
        eye.click()
        assert box.get_attribute("type") == "text" and eye.get_attribute("aria-label") == "Hide password"
        eye.click()
        assert box.get_attribute("type") == "password" and eye.get_attribute("aria-label") == "Show password"
    finally:
        w.close()


def test_a_passkey_is_offered_after_logging_in(browser, site, set_up):
    w = Window(browser, site["base"].replace("127.0.0.1", "localhost"))
    cdp = w.context.new_cdp_session(w.page)
    cdp.send("WebAuthn.enable")
    cdp.send("WebAuthn.addVirtualAuthenticator", {"options": {
        "protocol": "ctap2", "transport": "internal", "hasResidentKey": True,
        "hasUserVerification": True, "isUserVerified": True, "automaticPresenceSimulation": True}})
    try:
        # none yet: the ones the other journeys added are taken off
        sign_in(w)
        w.go("/admin/settings?tab=security")
        while w.page.locator("form[action='/admin/passkeys/delete']").count():
            with w.page.expect_navigation(wait_until="networkidle"):
                w.page.locator("form[action='/admin/passkeys/delete']").first.evaluate(
                    "f => HTMLFormElement.prototype.submit.call(f)")
        w.go("/admin/posts")
        w.page.locator("button:has-text('Log out')").first.evaluate("b => b.form.requestSubmit()")
        w.page.wait_for_load_state("networkidle")
        sign_in(w)
        assert w.page.url.endswith("/admin/passkey-offer")
        w.page.get_by_role("button", name="Add a passkey").click()
        w.page.wait_for_url(lambda url: "/admin" not in url)
        w.go("/admin/settings?tab=security")
        assert w.page.locator("form[action='/admin/passkeys/delete']").count() == 1
    finally:
        w.close()
