"""The check before publishing: what it finds, what it leaves alone, and
that it never stops a save."""
from soloblog import post_templates, posts, prepublish

from conftest import save_post


def kinds(body, cover="", summary="Said."):
    return {f["kind"]: (f["count"], f["line"]) for f in prepublish.check(body, cover, summary)}


def test_it_finds_what_is_easy_to_miss(real_pictures):
    body = ("Mine.\r\n\r\n![A dish](/uploads/not-there.webp)\r\n\r\n1. The first step.\r\n2. My own step.\r\n\r\n"
            "[Here]() and [there](https://example.com/x), [](https://soloblog.net).\r\n")
    assert kinds(body, summary=" ") == {"sample": (1, 4), "image": (1, 2), "link": (3, 7), "summary": (1, None)}
    # a live post saved again isn't told about its summary each time
    assert "summary" not in {f["kind"] for f in prepublish.check(body, "", None)}


def test_a_post_of_its_own_words_has_nothing_to_check():
    body = ("Step one is the first step. See [the menu](/menu), [a part](#method) and [[Notes]].\n\n"
            "- [ ] Buy salt\n- [x] Chop\n\n### Basic\n\nPrice: US$10 a month\n\n- Everything in Basic\n")
    assert kinds(body) == {}


def test_code_is_not_the_posts_own():
    assert kinds("```markdown\n[a]()\nThe first step.\n![x](https://)\n```\n\nType `[a]()`.\n") == {}
    # after the code, the lines are still counted right
    assert kinds("```\n[a]()\n```\n\n[b]()\n") == {"link": (1, 4)}


def test_every_template_says_its_sample_text_is_there():
    for name, body in post_templates.BUILT_IN.values():
        assert "sample" in kinds(body), name


def test_a_privacy_policy_keeps_its_words():
    body = post_templates.BUILT_IN["privacy"][1]
    count, line = kinds(body)["sample"]
    assert line == 0 and count < 12
    assert kinds("Every email has a link to stop them.\n\nWhen this page changes, the date at the top changes too.") == {}


def test_hostile_text_is_checked_quickly():
    import time
    start = time.monotonic()
    for body in ("[" * 20000, "![](" * 10000, "`" * 20000 + "a", "```gallery\n" * 3000, "[a](" + " " * 20000, "- " * 10000):
        prepublish.check(body, "/uploads/../../etc/passwd", "")
    assert time.monotonic() - start < 5


def test_publishing_says_so_and_saves_anyway(admin):
    draft = save_post(admin, title="Check me", body="[a]()", published="")
    assert "data-line" not in admin.get(f"/admin/edit/{draft}").text
    asked = admin.post("/admin/check", data={"body": "[a]()\n\nThe first step.", "summary": ""},
                       headers={"hx-request": "true"}).text
    assert "1 link that goes nowhere" in asked and "No summary" in asked and "1 line of sample text left in" in asked
    saved = admin.post("/admin/save", headers={"hx-request": "true"},
                       data={"slug": draft, "title": "Check me", "body": "[a]()", "published": "1"})
    assert "Saved" in saved.text and "1 link that goes nowhere" in saved.text and "No summary" not in saved.text
    assert posts.get_post(draft)["published"]
    assert "1 link that goes nowhere" in admin.get(f"/admin/edit/{draft}").text


def test_only_the_owner_can_ask(client):
    assert client.post("/admin/check", data={"body": "x"}, follow_redirects=False).status_code in (303, 401, 403)
