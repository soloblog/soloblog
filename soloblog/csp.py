"""Content-Security-Policy, with a fresh nonce on every page.

Every <script> this app writes carries nonce=NONCE - a random marker
made once per process, never sent to a browser as-is. On the way out,
ContentSecurityPolicy swaps it for a new random nonce and sends the
policy allowing exactly that nonce. Anything injected into a page can't
carry it (the marker never leaves the server), so it won't run. Nor
will inline event handlers (onclick=...) - there aren't any; see
actions.py.

'strict-dynamic' lets a trusted script load others (Google Analytics,
AdSense, Mermaid do), the approach Google's own CSP guidance uses.
There's no 'unsafe-inline' or https: fallback for browsers too old to
know nonces: every browser that runs this app's scripts knows them, and
any browser that knows them ignored the fallback anyway - it only
opened a door on the oldest ones.
"""
import re
import secrets

NONCE = "csp-" + secrets.token_hex(16)
_MARK = NONCE.encode()


def nonce_scripts(html: str) -> str:
    """Admin-written <head> code (Settings > Site): its <script> tags get
    the nonce, so it keeps working under the policy."""
    return re.sub(r"<script\b", f'<script nonce="{NONCE}"', html, flags=re.I)


# the admin's own pages: only Soloblog's scripts run there, never code an
# owner added, so Trusted Types are enforced; elsewhere only reported
OWN_PAGES = ("/admin", "/login", "/setup")


def enforces_trusted_types(path: str) -> bool:
    return path.startswith(OWN_PAGES)


def policy(nonce: str, trusted_types: bool = False) -> str:
    return "; ".join([
        "default-src 'self'",
        f"script-src 'nonce-{nonce}' 'strict-dynamic'",
        # inline styles: htmx, CodeMirror, KaTeX and the custom CSS setting
        "style-src 'self' 'unsafe-inline' https:",
        # cover images, avatars and stock photos can live anywhere
        "img-src 'self' data: blob: https:",
        "media-src 'self' blob: https:",
        "font-src 'self' data: https:",
        "connect-src 'self' https:",
        # click-to-load embeds, maps, hosted forms, ads
        # https: for embeds; 'self' for a PDF from the media library
        "frame-src 'self' https:",
        "object-src 'none'",
        "base-uri 'self'",
        # the newsletter box can sign readers up on these (newsletter.py)
        "form-action 'self' https://buttondown.com https://app.kit.com https://*.list-manage.com "
        "https://*.substack.com",
        "frame-ancestors 'self'",
        # what the browser blocked is told to the site (report_line, below)
        f"report-uri {REPORT_PATH}",
        "report-to csp",
    ] + ([
        # HTML reaches the page only through trusted_types.js's two policies
        "require-trusted-types-for 'script'",
        "trusted-types soloblog default",
    ] if trusted_types else []))


REPORT_PATH = "/csp-report"
# the address the browser's Reporting API sends to (Reporting-Endpoints)
REPORTING = f'csp="{REPORT_PATH}"'.encode()


def report_only_policy() -> str:
    """Trusted Types, reported but not enforced, on pages that can run
    code the owner added (custom code, analytics, ads): the browser says
    where a script writes HTML into the page without a checked policy,
    and lets it."""
    return f"require-trusted-types-for 'script'; report-uri {REPORT_PATH}; report-to csp"


# what each kind of rule keeps out, in the owner's words
_KINDS = {"script": "a script", "frame": "an embed", "child": "an embed", "img": "an image", "media": "a video or sound",
          "style": "a style", "font": "a font", "connect": "a connection", "form": "a form's sending",
          "object": "a plugin", "base": "a base address", "worker": "a script", "manifest": "an app manifest"}
# the two libraries Soloblog itself loads from a CDN (ui.MERMAID_JS, KATEX_SRI),
# each an exact version the browser checks: a diagram is drawn by writing
# its SVG into the page, a dozen reports each - nothing for the owner to do
_OUR_LIBRARIES = ("https://cdn.jsdelivr.net/npm/mermaid@", "https://cdn.jsdelivr.net/npm/katex@")
# a browser extension's own scripts, blocked on every site - nothing the
# site can do about them
_NOISE = ("chrome-extension", "moz-extension", "safari-extension", "safari-web-extension", "about", "data")


def report_line(report: dict) -> str | None:
    """One report, from either kind a browser sends (report-uri's
    "csp-report", or the Reporting API's "body"), as a line for Site
    health's log - what was blocked, where it came from (its host only)
    and on which page (its path, without anything after a ?). None for
    what isn't worth saying."""
    from urllib.parse import urlsplit
    body = report.get("csp-report") or report.get("body") or {}
    if not isinstance(body, dict):
        return None
    directive = str(body.get("effective-directive") or body.get("effectiveDirective")
                    or body.get("violated-directive") or "").split(" ")[0]
    blocked = str(body.get("blocked-uri") or body.get("blockedURL") or "")
    page = urlsplit(str(body.get("document-uri") or body.get("documentURL") or "")).path or "/"
    if directive.startswith("require-trusted-types-for") or blocked == "trusted-types-sink":
        if body.get("disposition") == "enforce":
            return f"The security policy blocked a script on {page} from adding code without a checked policy"
        if str(body.get("source-file") or body.get("sourceFile") or "").startswith(_OUR_LIBRARIES):
            return None
        return f"A script on {page} wrote HTML into the page without a checked policy (only reported, not blocked)"
    if not directive or blocked.split(":")[0] in _NOISE:
        return None
    kind = _KINDS.get(directive.split("-")[0], "something")
    source = urlsplit(blocked).hostname if "://" in blocked else ("code in the page" if blocked == "inline" else blocked)
    return f"The security policy blocked {kind}{f' from {source}' if source else ''} on {page}"[:300]


class ContentSecurityPolicy:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        start = None
        chunks = []

        async def buffer(message):
            nonlocal start
            if message["type"] == "http.response.start":
                headers = dict(message.get("headers", []))
                if not headers.get(b"content-type", b"").startswith(b"text/html"):
                    start = False
                    return await send(message)
                start = message
                return
            if start is False:
                return await send(message)
            chunks.append(message.get("body", b""))
            if message.get("more_body"):
                return
            nonce = secrets.token_urlsafe(16)
            body = b"".join(chunks).replace(_MARK, nonce.encode())
            headers = list(start.get("headers", []))
            # a HEAD response has no body to measure - its length stays
            # whatever the page would have been
            if scope["method"] != "HEAD":
                headers = [(k, v) for k, v in headers if k.lower() != b"content-length"]
                headers.append((b"content-length", str(len(body)).encode()))
            enforced = enforces_trusted_types(scope["path"])
            headers.append((b"content-security-policy", policy(nonce, enforced).encode()))
            if not enforced:
                headers.append((b"content-security-policy-report-only", report_only_policy().encode()))
            headers.append((b"reporting-endpoints", REPORTING))
            await send({**start, "headers": headers})
            await send({"type": "http.response.body", "body": body})

        return await self.app(scope, receive, buffer)
