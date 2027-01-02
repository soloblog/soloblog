import logging
import json
import re
import threading
import time
import urllib.error
import urllib.request

from soloblog import config
from soloblog import netguard

log = logging.getLogger(__name__)

# "0.3.0 is out" beside the version in Settings: GitHub's latest release,
# looked up in the background once a day, and only when the admin
# opens Settings. UPDATE_CHECK=0 turns it off - nothing is ever sent but
# the request itself.

DAY = 24 * 3600
_state = {"latest": None, "url": "", "notes": "", "checked": 0.0, "running": False}
_lock = threading.Lock()


def _key(version: str):
    """"v0.10.0-beta" -> (0, 10, 0, 0, 1): a pre-release sorts before its
    release, and "-beta" (the first) before "-beta.2"."""
    m = re.match(r"v?(\d+)\.(\d+)\.(\d+)(-[^\s.]+(?:\.(\d+))?)?$", version.strip())
    if not m:
        return None
    pre = (0, int(m.group(5) or 1)) if m.group(4) else (1, 0)
    return int(m.group(1)), int(m.group(2)), int(m.group(3)), *pre


def _fetch():
    try:
        repo = config.PROJECT_URL.split("github.com/", 1)[1]
        req = urllib.request.Request(f"https://api.github.com/repos/{repo}/releases/latest",
                                     headers={"Accept": "application/vnd.github+json", "User-Agent": "Soloblog"})
        with urllib.request.urlopen(req, timeout=10) as resp:  # noqa: S310 - the fixed GitHub releases address; netguard is not used (test_netguard allows it)
            data = json.loads(resp.read())
        _state.update(latest=data.get("tag_name") or None, url=data.get("html_url") or "", notes=data.get("body") or "")
    except Exception as e:
        log.warning("couldn't check for a new version: %s", e)
        # GitHub limits how often one address may ask, and sites on a shared
        # host share one: look again in an hour, not tomorrow
        _state["checked"] = time.time() - DAY + 3600
    finally:
        _state["running"] = False


IMAGE = "ghcr.io/soloblog/soloblog"
FLY_API = "api.machines.dev"


def on_fly() -> bool:
    return bool(config.FLY_APP and config.FLY_MACHINE)


def ready(s) -> bool:
    """Whether Update now has something to ask: an update hook, or
    Fly.io's API with a token for it."""
    return bool(s.get("update_hook_url") or on_fly() and config.UPDATE_TOKEN)


def trigger(s) -> str:
    """Update now: asks whatever runs Soloblog to fetch the new version and
    restart it. The asking is in the background, because the restart may
    well take this process down mid-request. Returns what to tell the
    admin when it can't start, else ""."""
    url = (s.get("update_hook_url") or "").strip()
    if url.startswith(("http://", "https://")):
        threading.Thread(target=_call_hook, args=(url, s.get("update_hook_token")), daemon=True).start()
        return ""
    if on_fly() and config.UPDATE_TOKEN:
        return _update_on_fly()
    return "Set up updates first, in Integrations"


def _call_hook(url: str, token: str | None):
    """Watchtower's /v1/update, or a host's deploy hook - the update hook
    from Settings > Integrations."""
    headers = {"User-Agent": "Soloblog"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    # not netguard: Watchtower is usually on the private Docker
    # network, and only the admin can set this address
    req = urllib.request.Request(url, data=b"", method="POST", headers=headers)  # noqa: S310 - the admin's own update hook, often on the private network
    try:
        with urllib.request.urlopen(req, timeout=600) as resp:  # noqa: S310 - the admin's own update hook, often on the private network
            log.info("update hook answered %s", resp.status)
    except Exception as e:
        log.warning("update hook: %s", e)


def _fly(data: dict | None = None, timeout: float = 15) -> dict:
    """This machine, from Fly.io's Machines API - or changed to data."""
    req = urllib.request.Request(  # noqa: S310 - a fixed https address, through netguard
        f"https://{FLY_API}/v1/apps/{config.FLY_APP}/machines/{config.FLY_MACHINE}",
        data=None if data is None else json.dumps(data).encode(), method="GET" if data is None else "POST",
        headers={"User-Agent": "Soloblog", "Content-Type": "application/json",
                 "Authorization": f"Bearer {config.UPDATE_TOKEN}"})
    with netguard.open_url(req, timeout=timeout, hosts={FLY_API}) as resp:
        return json.loads(resp.read())


def _update_on_fly() -> str:
    """Fly.io has no deploy hook: its API replaces a machine's whole
    config, so this sends back the one it has - volume, services, size,
    checks - with only the image changed, to the newest release's.
    Reading the config first also finds a token that doesn't work while
    there's still someone to tell."""
    release = newer()
    if not release:
        return "No newer version found"
    try:
        machine = _fly()
        # the volume is in here: sent back without it, the site would
        # start on an empty disk
        if not machine["config"]["mounts"]:
            raise KeyError("mounts")
    except urllib.error.HTTPError as e:
        log.warning("update on Fly.io: %s", e)
        if e.code in (401, 403, 404):
            return "Fly.io didn't accept UPDATE_TOKEN. Make a new token"
        return "Couldn't reach Fly.io. Try again in a minute"
    except (OSError, ValueError) as e:  # netguard.Blocked is a ValueError
        log.warning("update on Fly.io: %s", e)
        return "Couldn't reach Fly.io. Try again in a minute"
    except (KeyError, TypeError) as e:
        log.warning("update on Fly.io: no %s in the machine's config", e)
        return "Couldn't find this site's volume on Fly.io. Update with fly deploy instead"
    change = {"config": {**machine["config"], "image": f"{IMAGE}:{release[0]}"}}
    # refused if something else has changed the machine since it was read
    if machine.get("instance_id"):
        change["current_version"] = machine["instance_id"]

    def call():
        try:
            _fly(change, timeout=600)
            log.info("Fly.io is updating this site to %s", release[0])
        except Exception as e:
            log.warning("update on Fly.io: %s", e)

    threading.Thread(target=call, daemon=True).start()
    return ""


def is_security_release() -> bool:
    """Whether the latest release fixes a security problem - its notes (the
    changelog's section) have a Security part (docs/DEVELOPMENT.md >
    Releasing)."""
    return bool(re.search(r"^(?:#+\s*|\*\*)Security\b", _state["notes"] or "", re.M))


def newer():
    """(version, release page) when a newer release is out, else None.
    Starts a check in the background when the last one is a day old."""
    if not config.UPDATE_CHECK:
        return None
    with _lock:
        if not _state["running"] and time.time() - _state["checked"] > DAY:
            _state.update(running=True, checked=time.time())
            threading.Thread(target=_fetch, daemon=True).start()
    latest, current = _key(_state["latest"] or ""), _key(config.VERSION)
    if latest and current and latest > current:
        return _state["latest"].lstrip("v"), _state["url"]
    return None
