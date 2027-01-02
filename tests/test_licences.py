"""The admin's Open source licences page, and that nothing Soloblog uses
is missing from it (tools/licences.py makes soloblog/licences/)."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import licences as tool  # noqa: E402
from soloblog.routes import help_routes  # noqa: E402

AGAIN = "run python tools/licences.py"


def _items():
    return [i for g in help_routes.licences() for i in g["items"]]


def test_everything_soloblog_uses_is_listed_with_its_text():
    keys = {i["key"] for i in _items()}
    missing = {tool.key(n) for n in tool.packages()} - keys
    assert not missing, f"{AGAIN}: {missing}"
    for i in _items():
        text = (ROOT / "soloblog" / "licences" / f"{i['key']}.txt").read_text(encoding="utf-8")
        assert len(text) > 200 and i["licence"] and i["url"].startswith("http"), (i, AGAIN)
    server = {i["key"] for i in help_routes.licences()[-1]["items"]}
    assert server == {tool.key(n) for n in tool.packages()}, f"a package that's gone is still listed: {AGAIN}"


def test_the_vendored_files_are_the_versions_listed():
    listed = " ".join(str(p[4]) for p in tool.PAGES)
    for name in (p.name for p in (ROOT / "static" / "vendor").iterdir() if p.name != "README.md"):
        what, version = re.match(r"([a-z-]+?)-([\d.]+?)(?:\.min)?(?:\.js)?$", name).groups()
        assert f"{'htmx.org' if what == 'htmx' else what}@{version}/" in listed, f"{name}: put its version in tools/licences.py"


def test_the_page_and_each_text(admin, client):
    page = admin.get("/admin/licences").text
    assert "htmx" in page and "/admin/licences/python-fasthtml" in page
    assert "Permission to use" in admin.get("/admin/licences/htmx").text
    for odd in ("index", "nope", "..%2f..%2fconfig", "htmx.txt", "%00"):
        assert admin.get(f"/admin/licences/{odd}").status_code == 404, odd
    for path in ("/admin/licences", "/admin/licences/htmx"):
        assert client.get(path).status_code in (302, 303)
    for path in ("/admin/help", "/admin/health?tab=info"):
        assert 'href="/admin/licences"' in admin.get(path).text
