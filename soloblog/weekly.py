"""The owner's weekly email (Settings > Comments and messages >
Notifications): last week's views and top posts, new subscribers and
members, what's waiting, and what Site health found. Mondays at 9 in the
site's time zone, to the admin's own address and nobody else's."""
import logging
from datetime import datetime, timedelta, UTC

from soloblog import config, settings, tz
from soloblog.db import get_db
from soloblog.i18n import counted
from soloblog.tz import utcnow

log = logging.getLogger(__name__)

TOP = 5
SETTING = "/admin/settings?tab=messages&panel=messages-notify"


def on(s) -> bool:
    from soloblog import mail
    return s.get("weekly_email") == "1" and bool(s.get("admin_email")) and mail.can_send()


def _week(now_local) -> str:
    return now_local.strftime("%G-W%V")


def due(s, now_local) -> bool:
    """Mondays from 9 in the morning, once a week."""
    return on(s) and now_local.weekday() == 0 and now_local.hour >= 9 and s.get("weekly_email_last") != _week(now_local)


def _views(first, last) -> dict:
    """{slug: views} on the days from first to last, both counted."""
    return {r["slug"]: r["n"] for r in get_db().execute(
        "SELECT slug, SUM(views) AS n FROM post_views_daily WHERE day BETWEEN ? AND ? GROUP BY slug",
        (first.isoformat(), last.isoformat()))}


def _new(table: str, column: str, first, end) -> int:
    """How many rows were made from first's midnight to end's, in the
    site's time zone."""
    from_, to = (datetime(d.year, d.month, d.day, tzinfo=tz.site_zone()).astimezone(UTC).replace(tzinfo=None).isoformat()
                 for d in (first, end))
    return get_db().execute(f"SELECT COUNT(*) FROM {table} WHERE {column} >= ? AND {column} < ?",  # noqa: S608 - names written below
                            (from_, to)).fetchone()[0]


def report(s, now_local) -> dict:
    """The seven days up to yesterday - a Monday's are last week's."""
    from soloblog import comments, contact, health, members, posts
    end = now_local.date()
    first = end - timedelta(days=7)
    views = _views(first, end - timedelta(days=1))
    before = _views(first - timedelta(days=7), first - timedelta(days=1))
    top = []
    for slug, n in sorted(views.items(), key=lambda v: -v[1]):
        row = posts.get_post(slug)
        if row and posts.is_live(row):
            top.append((row["title"], n, config.BASE_URL + posts.url_for(row)))
        if len(top) == TOP:
            break
    news = []
    if s.get("newsletter_mode") == "builtin":
        news.append((_new("subscribers", "confirmed_at", first, end), "new subscriber", "/admin/newsletter"))
    if members.enabled(s):
        news.append((_new("members", "created_at", first, end), "new member", "/admin/members"))
    waiting = [(comments.count_pending(), "comment waiting for your approval", "/admin/comments", "comments waiting for your approval"),
               (contact.count_unread(), "unread message", "/admin/messages", "unread messages")]
    return {"first": first, "last": end - timedelta(days=1), "views": sum(views.values()),
            "before": sum(before.values()), "top": top, "news": news,
            "waiting": [(f"{n:,} {one if n == 1 else many}", where) for n, one, where, many in waiting if n],
            "problems": [r["title"] for r in health.run() if r["status"] == health.CRITICAL]}


def _compared(views: int, before: int) -> str:
    if not before:
        return ""
    if views == before:
        return "the same as the week before"
    return f"{abs(views - before):,} {'more' if views > before else 'fewer'} than the week before"


def email(s, now_local) -> tuple:
    """(subject, text, html)."""
    from html import escape
    from soloblog import newsletter
    r = report(s, now_local)
    site = s.get("site_title") or "your site"
    subject = f"Your week on {site}"
    days = f"{r['first'].day} {r['first']:%b} - {r['last'].day} {r['last']:%b}"
    compared = _compared(r["views"], r["before"])
    views = counted(r["views"], "view") + (f", {compared}" if compared else "")
    # (heading, its lines: (words, what follows them, where they lead))
    parts = [("Most read", [(title, counted(n, "view"), url) for title, n, url in r["top"]]),
             ("New readers", [(counted(n, what), "", config.BASE_URL + where) for n, what, where in r["news"]]),
             ("Waiting for you", [(words, "", config.BASE_URL + where) for words, where in r["waiting"]]),
             ("Site health", [(title, "", f"{config.BASE_URL}/admin/health") for title in r["problems"]])]
    parts = [(heading, lines) for heading, lines in parts if lines]
    why, stop, link = "You get this email on Mondays.", "Turn it off:", config.BASE_URL + SETTING
    text = f"{subject}\n{days}\n\n{views}\n"
    for heading, lines in parts:
        text += f"\n{heading}\n" + "".join(f"- {words}{f' - {more}' if more else ''}\n  {url}\n" for words, more, url in lines)
    text += f"\n--\n{why}\n{stop} {link}\n"
    inner = (f'<h1 style="{newsletter._H1};margin:0 0 4px">{escape(subject)}</h1>'
             f'<p style="margin:0 0 20px;color:#71717a">{escape(days)}</p>'
             f'<p style="margin:0;font-size:19px;font-weight:600;color:#18181b">{counted(r["views"], "view")}</p>'
             + (f'<p style="margin:0;color:#52525b">{escape(compared[:1].upper() + compared[1:])}</p>' if compared else ""))
    for heading, lines in parts:
        inner += (f'<h2 style="font-size:16px;margin:24px 0 6px;color:#18181b">{escape(heading)}</h2>'
                  '<ul style="margin:0;padding:0 0 0 20px">' + "".join(
                      f'<li style="margin:0 0 4px"><a href="{escape(url)}" style="color:#18181b">{escape(words)}</a>'
                      + (f' <span style="color:#71717a">{escape(more)}</span>' if more else "") + "</li>"
                      for words, more, url in lines) + "</ul>")
    return subject, text, newsletter._email_page(s, inner, footer=(why, stop, link))


def send(s, now_local) -> bool:
    """Marked as sent first: an email service that's down is in Site
    health, not tried again every minute."""
    from soloblog import mail
    settings.set_many({"weekly_email_last": _week(now_local)})
    subject, text, html = email(s, now_local)
    return mail.send_email(s["admin_email"], subject, text, html=html)


def tick():
    """Once a minute, with the background check (publishing.check)."""
    s = settings.get_all()
    if s.get("weekly_email") == "1":
        now_local = tz.to_local(utcnow())
        if due(s, now_local):
            try:
                send(s, now_local)
            except Exception:
                log.exception("the weekly email failed")
