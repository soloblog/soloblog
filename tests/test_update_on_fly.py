import ast
import io
import json
import threading
import time
import urllib.error
from pathlib import Path

import pytest

from soloblog import config, netguard, settings, updates

MACHINE = {
    "id": "m123", "instance_id": "01ABC",
    "config": {"image": "registry.fly.io/my-blog:deployment-1", "env": {"PORT": "8080"},
               "mounts": [{"volume": "vol_1", "path": "/data"}], "guest": {"memory_mb": 512},
               "services": [{"internal_port": 8080}]},
}


class Fly:
    """Fly.io's API, as far as Update now uses it."""
    def __init__(self):
        self.machine, self.error, self.calls, self.changed = MACHINE, None, [], threading.Event()

    def open(self, req, timeout=0, hosts=None, **kwargs):
        self.calls.append((req.get_method(), req.full_url, req.get_header("Authorization"), hosts,
                           json.loads(req.data) if req.data else None))
        if self.error:
            raise self.error
        if req.get_method() == "POST":
            self.changed.set()
        return io.BytesIO(json.dumps(self.machine).encode())


@pytest.fixture
def fly(monkeypatch):
    api = Fly()
    monkeypatch.setattr(netguard, "open_url", api.open)
    monkeypatch.setattr(config, "FLY_APP", "my-blog")
    monkeypatch.setattr(config, "FLY_MACHINE", "m123")
    monkeypatch.setattr(config, "UPDATE_TOKEN", "FlyV1 fm2_secret")
    monkeypatch.setattr(config, "UPDATE_CHECK", True)
    monkeypatch.setattr(config, "VERSION", "1.0.0-beta")
    for key, value in {"latest": "v1.0.0-beta.2", "url": "https://example.com/r", "checked": 9e12,
                       "running": False}.items():
        monkeypatch.setitem(updates._state, key, value)
    return api


def test_only_the_image_changes(admin, fly):
    assert "Update now" in admin.get("/admin/posts").text
    assert "Updating" in admin.post("/admin/update").text
    assert fly.changed.wait(5)
    (read, *_), (method, url, token, hosts, sent) = fly.calls
    assert read == "GET" and method == "POST"
    assert url == "https://api.machines.dev/v1/apps/my-blog/machines/m123"
    assert token == "Bearer FlyV1 fm2_secret" and hosts == {"api.machines.dev"}
    assert sent == {"config": {**MACHINE["config"], "image": "ghcr.io/soloblog/soloblog:1.0.0-beta.2"},
                    "current_version": "01ABC"}


@pytest.mark.parametrize("error, says", [
    (urllib.error.HTTPError("u", 401, "no", {}, None), "didn't accept UPDATE_TOKEN"),
    (urllib.error.HTTPError("u", 500, "no", {}, None), "Couldn't reach Fly.io"),
    (TimeoutError(), "Couldn't reach Fly.io"),
])
def test_a_problem_is_said_and_nothing_changes(admin, fly, error, says):
    fly.error = error
    answer = admin.post("/admin/update").text
    assert says.replace("'", "&#x27;") in answer or says in answer
    assert "fm2_secret" not in answer
    assert [c[0] for c in fly.calls] == ["GET"]


@pytest.mark.parametrize("machine", [{}, {"config": {}}, {"config": {"image": "x", "mounts": []}}, {"config": None}])
def test_never_sent_without_the_volume(admin, fly, machine):
    # a config without its volume would start the site on an empty disk
    fly.machine = machine
    assert "volume" in admin.post("/admin/update").text
    assert [c[0] for c in fly.calls] == ["GET"]


def test_never_goes_back_a_version(admin, fly, monkeypatch):
    monkeypatch.setattr(config, "VERSION", "1.0.0")
    assert "No newer version" in admin.post("/admin/update").text
    assert fly.calls == []


def test_needs_a_token_and_says_how(admin, fly, monkeypatch):
    page = admin.get("/admin/settings?tab=integrations").text
    assert "set up with your UPDATE_TOKEN" in page and ">Update now<" in page and "fm2_secret" not in page
    assert "fm2_secret" not in admin.get("/admin/health").text
    monkeypatch.setattr(config, "UPDATE_TOKEN", "")
    page = admin.get("/admin/settings?tab=integrations").text
    assert "needs an UPDATE_TOKEN" in page and 'name="update_hook_url"' not in page
    assert "How to update" in admin.get("/admin/posts").text
    assert "Set up updates first" in admin.post("/admin/update").text
    assert fly.calls == []


def test_an_update_hook_wins(admin, fly, monkeypatch):
    called = threading.Event()
    monkeypatch.setattr(updates, "_call_hook", lambda url, token: called.set())
    settings.set_many({"update_hook_url": "https://host.example/hook"})
    try:
        assert 'name="update_hook_url"' in admin.get("/admin/settings?tab=integrations").text
        assert "Updating" in admin.post("/admin/update").text
        assert called.wait(5) and fly.calls == []
    finally:
        settings.set_many({"update_hook_url": ""})


def test_a_visitor_cannot_update(client, fly):
    client.post("/admin/update", follow_redirects=False)
    assert fly.calls == []


def test_elsewhere_the_token_does_nothing(admin, fly, monkeypatch):
    monkeypatch.setattr(config, "FLY_APP", "")
    assert "Set up updates first" in admin.post("/admin/update").text
    assert 'name="update_hook_url"' in admin.get("/admin/settings?tab=integrations").text
    assert fly.calls == []


def test_a_failed_check_is_tried_again_within_the_hour(monkeypatch):
    def refused(*args, **kwargs):
        raise urllib.error.HTTPError("u", 403, "rate limit exceeded", {}, None)
    monkeypatch.setattr(updates.urllib.request, "urlopen", refused)
    for key in ("checked", "running"):
        monkeypatch.setitem(updates._state, key, updates._state[key])
    updates._state["checked"] = time.time()
    updates._fetch()
    waits = updates._state["checked"] + updates.DAY - time.time()
    assert 3500 < waits <= 3600 and updates._state["running"] is False


def test_update_now_is_wherever_a_new_version_is_named(admin, fly, monkeypatch):
    def buttons(path):
        page = admin.get(path).text
        return page.count(">Update now<"), "1.0.0-beta.2 is out" in page
    # the page's own, and the line at the bottom
    assert buttons("/admin/settings?tab=integrations") == (2, True)
    assert buttons("/admin/health") == (2, True)
    monkeypatch.setattr(config, "UPDATE_TOKEN", "")
    assert buttons("/admin/settings?tab=integrations") == (0, True)
    assert buttons("/admin/health") == (0, True)
    monkeypatch.setattr(config, "UPDATE_TOKEN", "t")
    monkeypatch.setattr(config, "VERSION", "1.0.0-beta.2")
    assert buttons("/admin/settings?tab=integrations") == (0, False)
    assert buttons("/admin/health") == (0, False)


def test_a_button_that_asks_waits_for_the_answer():
    # data-confirm asks, then submits a form; htmx knows nothing of it and
    # sends its own request at the first press. A button htmx sends asks
    # with hx-confirm
    sent_at_once = []
    for path in Path(updates.__file__).parent.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call):
                named = {k.arg for k in node.keywords}
                if named & {"data_confirm", "confirm"} and named & {"hx_get", "hx_post", "hx_put", "hx_delete"}:
                    sent_at_once.append(f"{path.name}:{node.lineno}")
    assert sent_at_once == []


def test_update_now_asks_first(admin, fly):
    page = admin.get("/admin/posts").text
    button = page[:page.index(">Update now<")].rsplit("<button", 1)[1]
    assert "hx-confirm=" in button and "data-confirm" not in button
