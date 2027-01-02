"""The owner's weekly email: when it goes, to whom, and what it says."""
from datetime import datetime

import pytest

from soloblog import mail, posts, settings, weekly
from soloblog.db import get_db

from conftest import save_post

MONDAY = datetime(2026, 11, 2, 9, 30)
KEYS = ("weekly_email", "weekly_email_last", "admin_email", "email_provider", "timezone", "newsletter_mode",
        "members_enabled")


@pytest.fixture
def sent(monkeypatch):
    out, before = [], {k: settings.get(k) for k in KEYS}
    monkeypatch.setattr(mail, "send_email", lambda to, subject, body, headers=None, html=None:
                        out.append((to, subject, body, html)) or True)
    settings.set_many({"weekly_email": "1", "weekly_email_last": "", "admin_email": "me@example.com",
                       "email_provider": "smtp", "timezone": "Australia/Sydney"})
    yield out
    settings.set_many(before)


def test_it_is_off_to_start_with(admin):
    assert settings.DEFAULTS["weekly_email"] == "0"


def test_it_goes_once_on_a_monday_from_nine(sent):
    s = settings.get_all()
    assert weekly.due(s, MONDAY)
    assert not weekly.due(s, MONDAY.replace(hour=8)) and not weekly.due(s, MONDAY.replace(day=3))
    for off in ({"weekly_email": "0"}, {"admin_email": ""}):
        assert not weekly.due({**s, **off}, MONDAY)
    settings.set_many({"email_provider": ""})
    assert not weekly.due(s, MONDAY)
    settings.set_many({"email_provider": "smtp"})
    weekly.send(s, MONDAY)
    assert sent[0][0] == "me@example.com"
    assert not weekly.due(settings.get_all(), MONDAY.replace(hour=15))
    assert weekly.due(settings.get_all(), MONDAY.replace(day=9))


def test_nine_is_the_sites_own(sent, monkeypatch):
    # Sunday night in UTC, Monday morning in Sydney
    monkeypatch.setattr(weekly, "utcnow", lambda: datetime(2026, 11, 1, 21, 59))
    weekly.tick()
    assert not sent
    monkeypatch.setattr(weekly, "utcnow", lambda: datetime(2026, 11, 1, 22, 1))
    weekly.tick()
    weekly.tick()
    assert len(sent) == 1


def test_what_it_says(admin, sent):
    db = get_db()
    slug = save_post(admin, title="Bread & <b>butter</b>")
    hidden = save_post(admin, title="A draft now", published="")
    settings.set_many({"newsletter_mode": "builtin", "members_enabled": "1"})
    try:
        db.execute("DELETE FROM post_views_daily")
        for s_, day, n in ((slug, "2026-10-26", 30), (slug, "2026-11-01", 12), (hidden, "2026-10-28", 90),
                           (slug, "2026-10-20", 100), (slug, "2026-11-02", 500)):
            db.execute("INSERT INTO post_views_daily (slug, day, views) VALUES (?, ?, ?)", (s_, day, n))
        # midnight in Sydney is 13:00 the day before in UTC
        for email, at in (("in@x.test", "2026-10-25T13:00:00"), ("late@x.test", "2026-11-01T13:00:00"),
                          ("early@x.test", "2026-10-25T12:59:59")):
            db.execute("INSERT INTO members (email, created_at) VALUES (?, ?)", (email, at))
        db.commit()
        weekly.send(settings.get_all(), MONDAY)
        _, subject, body, html = sent[0]
        assert subject == f"Your week on {settings.get('site_title') or 'your site'}"
        assert "26 Oct - 1 Nov" in body and "132 views, 32 more than the week before" in body
        assert "- Bread & <b>butter</b> - 42 views\n  " in body and f"/post/{slug}" in body
        assert "A draft now" not in body and "1 new member\n" in body and "0 new subscribers" in body
        assert "<b>butter" not in html and "&lt;b&gt;butter" in html
        assert "panel=messages-notify" in body and "panel=messages-notify" in html
        # nobody's address is in it
        assert "@" not in body
    finally:
        db.execute("DELETE FROM members WHERE email LIKE '%@x.test'")
        db.execute("DELETE FROM post_views_daily")
        db.commit()
        posts.delete_post(slug)
        posts.delete_post(hidden)


def test_waiting_and_a_problem_are_in_it_only_when_there_are_any(sent, monkeypatch):
    from soloblog import comments, contact, health
    monkeypatch.setattr(comments, "count_pending", lambda: 2)
    monkeypatch.setattr(contact, "count_unread", lambda: 1)
    monkeypatch.setattr(health, "run", lambda: [health.check("a", "security", health.CRITICAL, "Backups stopped", "Why")])
    body = weekly.email(settings.get_all(), MONDAY)[1]
    assert "2 comments waiting for your approval" in body and "1 unread message\n" in body and "- Backups stopped" in body
    monkeypatch.setattr(comments, "count_pending", lambda: 0)
    monkeypatch.setattr(contact, "count_unread", lambda: 0)
    monkeypatch.setattr(health, "run", lambda: [])
    body = weekly.email(settings.get_all(), MONDAY)[1]
    assert "Waiting for you" not in body and "Site health" not in body


def test_an_email_that_fails_is_not_tried_every_minute(sent, monkeypatch):
    def broken(*a, **k):
        raise OSError("down")
    monkeypatch.setattr(weekly, "email", broken)
    monkeypatch.setattr(weekly, "utcnow", lambda: datetime(2026, 11, 1, 23))
    weekly.tick()
    assert not weekly.due(settings.get_all(), MONDAY)
