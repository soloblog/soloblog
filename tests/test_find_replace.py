"""Find and replace: what it finds, what it's careful with, and that a
replace can be undone and doesn't pass for an update."""
import time

from soloblog import find_replace, posts, publishing
from soloblog.db import get_db

from conftest import save_post


def picks(find, **how):
    found, _, _ = find_replace.search(find, **how)
    return ([m["pick"] for f in found for m in f["matches"] if m["picked"]],
            [f"{f['row']['slug']}|{f['seen']}" for f in found])


def test_matches_show_in_their_sentence(admin):
    slug = save_post(admin, title="Zorbel bakery", summary="About zorbel.",
                     body="First one. We love Zorbel bread! Then more.\n\n- Milk\n- It wraps\nround a zorbel\n- Eggs")
    found, total, in_posts = find_replace.search("zorbel")
    assert (total, in_posts) == (4, 1) and found[0]["row"]["slug"] == slug
    middle = next(m for m in found[0]["matches"] if m["field"] == "body")
    assert (middle["before"], middle["match"], middle["after"]) == ("We love ", "Zorbel", " bread!")
    last = found[0]["matches"][-1]
    assert (last["before"], last["after"]) == ("- It wraps round a ", "")
    assert find_replace.search("Zorbel", case=True)[1] == 2
    assert find_replace.search("zorbe", whole=True)[1] == 0 and find_replace.search("zorbel", whole=True)[1] == 4
    posts.delete_post(slug)


def test_code_urls_and_settings_start_unselected(admin):
    body = ("The plimk shop.\n\n[a plimk](https://plimk.example/plimk) and `plimk`\n\n```\nplimk\n```\n\n"
            "## Ours\n\nSection: Cards\nStyle: plimk\n\n### One\n\nplimk")
    slug = save_post(admin, title="Careful", body=body)
    hits = [(m["why"], m["picked"]) for m in find_replace.search("plimk")[0][0]["matches"]]
    assert hits == [("", True), ("", True), ("In a URL", False), ("In a URL", False), ("In code", False),
                    ("In code", False), ("In a setting", False), ("", True)]
    # looking for an address, it's the links that are meant
    assert all(m["picked"] for m in find_replace.search("plimk.example")[0][0]["matches"])
    posts.delete_post(slug)


def test_a_replace_keeps_history_and_is_no_update(admin):
    a = save_post(admin, title="Quibbo one", summary="By Quibbo", body="Quibbo and quibbo.\n\n`Quibbo`")
    b = save_post(admin, title="Two", body="Only Quibbo here.", published="")
    publishing.baseline("activitypub")
    get_db().execute("UPDATE posts SET updated_at='2020-01-01T00:00:00' WHERE slug IN (?, ?)", (a, b))
    get_db().commit()
    chosen, seen = picks("quibbo")
    r = admin.post("/admin/posts/replace", data={"find": "quibbo", "new": r"Ann \1 & Co", "picks": chosen, "seen": seen},
                   follow_redirects=False)
    assert "Replaced+5+in+2+posts" in r.headers["location"].replace("%20", "+")
    row = posts.get_post(a)
    assert (row["title"], row["summary"]) == (r"Ann \1 & Co one", r"By Ann \1 & Co")
    assert posts.load_post_body(a) == "Ann \\1 & Co and Ann \\1 & Co.\n\n`Quibbo`"
    assert row["updated_at"] == "2020-01-01T00:00:00" and row["slug"] == a
    assert posts.list_revisions(a)[0]["title"] == "Quibbo one"
    told = get_db().execute("SELECT content_hash FROM published_log WHERE slug=? AND channel='activitypub'", (a,)).fetchone()
    assert told["content_hash"] == publishing._hash(row)
    # search and the post itself have the new words
    assert r"Ann \1 &amp; Co" in admin.get(f"/post/{a}").text
    versions = len(posts.list_revisions(a))

    # b is edited after: Undo leaves it, and puts a back as it was
    save_post(admin, slug=b, title="Two", body="Written again.", published="")
    from urllib.parse import parse_qs, urlparse
    undo = parse_qs(urlparse(r.headers["location"]).query)["undo"][0]
    said = admin.post(undo, follow_redirects=False).headers["location"]
    assert "1%20post%20put%20back" in said and "changed%20since" in said
    assert posts.get_post(a)["title"] == "Quibbo one" and posts.load_post_body(a).startswith("Quibbo and quibbo.")
    assert posts.load_post_body(b) == "Written again." and len(posts.list_revisions(a)) == versions - 1
    assert "Too%20late" in admin.post(undo, follow_redirects=False).headers["location"]
    posts.delete_post(a)
    posts.delete_post(b)


def test_an_edit_not_sent_yet_still_goes_out(admin):
    slug = save_post(admin, title="Pending", body="Vorple one.")
    publishing.baseline("activitypub")
    get_db().execute("UPDATE published_log SET content_hash='older' WHERE slug=?", (slug,))
    get_db().commit()
    chosen, seen = picks("vorple")
    find_replace.replace("vorple", "Other", chosen, seen)
    assert get_db().execute("SELECT content_hash FROM published_log WHERE slug=? AND channel='activitypub'",
                            (slug,)).fetchone()["content_hash"] == "older"
    posts.delete_post(slug)


def test_a_post_changed_since_is_left_alone(admin):
    slug = save_post(admin, title="Moving", body="A snerk here.")
    chosen, seen = picks("snerk")
    save_post(admin, slug=slug, title="Moving", body="Now a snerk is elsewhere.")
    done = find_replace.replace("snerk", "cat", chosen, seen)
    assert (done["replaced"], done["changed"], done["undo"]) == (0, 1, "")
    assert "snerk" in posts.load_post_body(slug)
    posts.delete_post(slug)


def test_a_title_is_never_left_empty(admin):
    slug = save_post(admin, title="Glimfy", body="Glimfy!")
    chosen, seen = picks("glimfy")
    assert find_replace.replace("glimfy", "", chosen, seen)["replaced"] == 1
    assert posts.get_post(slug)["title"] == "Glimfy" and posts.load_post_body(slug) == "!"
    posts.delete_post(slug)


def test_members_only_words_stay_out_of_search(admin):
    from soloblog import settings
    settings.set_many({"members_enabled": "1"})
    slug = save_post(admin, title="Secretive", visibility="members", body="Open.\n\n<!-- members-only -->\n\nThe frobnel part.")
    chosen, seen = picks("frobnel")
    find_replace.replace("frobnel", "grobnel", chosen, seen)
    assert "grobnel" in posts.load_post_body(slug)
    assert not get_db().execute("SELECT 1 FROM posts_fts WHERE posts_fts MATCH 'grobnel'").fetchone()
    posts.delete_post(slug)
    settings.set_many({"members_enabled": ""})


def test_bad_requests_change_nothing(admin, client):
    slug = save_post(admin, title="Safe", body="A wibblet.")
    seen = picks("wibblet")[1]
    for bad in (["../../etc/passwd|body|0"], ["nope|body|1"], [f"{slug}|cover_image|0"], [f"{slug}|body|x"],
                [f"{slug}|body|9999999999999999999999"], ["|||"], [""]):
        r = admin.post("/admin/posts/replace", data={"find": "wibblet", "new": "x", "picks": bad, "seen": seen})
        assert r.status_code == 303 and posts.load_post_body(slug) == "A wibblet.", bad
    page = admin.get("/admin/posts", params={"status": "replace", "find": "wibblet", "new": "<script>x</script>"}).text
    assert "<script>x</script>" not in page and "&lt;script&gt;x" in page
    assert client.post("/admin/posts/replace", data={"find": "wibblet"}, follow_redirects=False).status_code in (303, 401, 403)
    posts.delete_post(slug)


def test_hostile_text_is_searched_quickly(admin):
    start = time.monotonic()
    for body in ("[" * 20000, "](" * 10000, "`" * 20000 + "a", "/" * 20000, "<a " * 8000, "a. " * 8000, "www." * 6000):
        find_replace._careful(body)
        find_replace._around(body, len(body) // 2, len(body) // 2 + 1)
    assert time.monotonic() - start < 5
