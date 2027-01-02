import json

from soloblog import passkeys


def test_registration_options_need_login(client):
    assert client.post("/admin/passkeys/options", headers={"Sec-Fetch-Mode": "same-origin"}).status_code == 401


def test_registration_options(admin):
    r = admin.post("/admin/passkeys/options")
    opts = json.loads(r.text)
    assert opts["rp"]["id"] == "testserver"
    assert opts["authenticatorSelection"]["residentKey"] == "required"
    assert opts["challenge"] and opts["user"]["id"]


def test_bad_registration_is_refused_and_challenge_used_up(admin):
    admin.post("/admin/passkeys/options")
    r = admin.post("/admin/passkeys/register", json={"name": "x", "credential": {"id": "abc", "response": {}}})
    assert r.json()["error"]
    # the challenge went with that attempt - a second try needs new options
    r = admin.post("/admin/passkeys/register", json={"name": "x", "credential": {"id": "abc", "response": {}}})
    assert "too long" in r.json()["error"]
    assert passkeys.count() == 0


def test_login_verify_refuses_unknown_credentials(client):
    opts = json.loads(client.post("/login/passkey/options").text)
    assert opts["rpId"] == "testserver" and opts["challenge"]
    r = client.post("/login/passkey/verify", json={"id": "nope", "response": {}})
    assert r.status_code == 400
    assert client.get("/admin/posts").headers["location"] == "/login"


def test_login_page_offers_passkeys_only_when_one_exists(client):
    assert "Log in with a passkey" not in client.get("/login").text


class _Req:
    def __init__(self, host, scheme="http", headers=None):
        from starlette.datastructures import URL
        self.url = URL(f"{scheme}://{host}/")
        self.headers = {"host": host, **(headers or {})}


def test_relying_party_follows_the_real_origin():
    assert passkeys.relying_party(_Req("localhost:5001")) == ("localhost", ["http://localhost:5001"])
    # behind a TLS-terminating proxy the app sees http, the browser https
    rp, origins = passkeys.relying_party(_Req("blog.example.com", headers={"x-forwarded-proto": "https"}))
    assert rp == "blog.example.com" and origins == ["https://blog.example.com"]


# ---- the offer after a login with the password

def _log_in(client, **fields):
    from conftest import PASSWORD
    client.cookies.clear()
    return client.post("/login", data={"password": PASSWORD, **fields}, follow_redirects=False).headers.get("location")


def test_a_passkey_is_offered_after_the_password_and_not_after_not_now(admin, monkeypatch):
    from soloblog import settings
    try:
        assert 'name="passkey_able"' in admin.get("/login").text
        # only from a device that can make one, and not one you don't stay logged in on
        assert _log_in(admin, keep="1") == "/" and _log_in(admin, passkey_able="1") == "/"
        assert _log_in(admin, keep="1", passkey_able="1") == "/admin/passkey-offer"
        page = admin.get("/admin/passkey-offer").text
        assert "Add a passkey" in page and "Not now" in page
        # with one already, or turned down: straight in
        monkeypatch.setattr(passkeys, "count", lambda: 1)
        assert _log_in(admin, keep="1", passkey_able="1") == "/"
        assert admin.get("/admin/passkey-offer", follow_redirects=False).headers["location"] == "/"
        monkeypatch.undo()
        assert admin.post("/admin/passkey-offer", follow_redirects=False).headers["location"] == "/"
        assert _log_in(admin, keep="1", passkey_able="1") == "/"
        assert 'name="passkey_able"' not in admin.get("/login").text
    finally:
        settings.set_many({"passkey_offer": "1"})


def test_the_offer_waits_for_the_second_step(admin, monkeypatch):
    from soloblog import totp
    monkeypatch.setattr(totp, "is_enabled", lambda: True)
    monkeypatch.setattr(totp, "check", lambda code: code == "123456")
    assert _log_in(admin, keep="1", passkey_able="1") == "/login/code"
    assert "/login" in admin.get("/admin/passkey-offer", follow_redirects=False).headers["location"]
    r = admin.post("/login/code", data={"code": "123456"}, follow_redirects=False)
    assert r.headers["location"] == "/admin/passkey-offer"


def test_only_the_owner_sees_the_offer_or_turns_it_down(client):
    from soloblog import settings
    assert client.get("/admin/passkey-offer", follow_redirects=False).status_code == 303
    client.post("/admin/passkey-offer", follow_redirects=False)
    assert settings.get("passkey_offer") == "1"
