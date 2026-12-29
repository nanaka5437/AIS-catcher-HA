"""Offline test of the URL rewriting in ais_catcher_control/nginx.conf.

AIS-catcher-control is written to live at /, and one URL that escapes the
ingress path is enough to break a button.  So rather than looking for certain
rules in the file, this applies all of them to the ways the upstream pages
write their URLs and checks where a browser would end up.

    python tests/test_control_rewrite.py
"""

import os
import re
from urllib.parse import urljoin

CONF = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir,
                    "ais_catcher_control", "nginx.conf")
INGRESS = "/api/hassio_ingress/t0k3n"

with open(CONF, encoding="utf-8") as handle:
    CONFIG = re.sub(r"^\s*#.*$", "", handle.read(), flags=re.M)

QUOTED = r"""("[^"]*"|'[^']*')"""
RULES = [(old[1:-1].lower(), new[1:-1].replace("$http_x_ingress_path", INGRESS))
         for old, new in re.findall(r"sub_filter\s+%s\s+%s;" % (QUOTED, QUOTED), CONFIG)]
assert len(RULES) == CONFIG.count("sub_filter "), "a rule was not understood"


def rewrite(text):
    """What nginx does: the leftmost match, and of those the first rule."""
    out, index, lower = [], 0, text.lower()
    while index < len(text):
        for old, new in RULES:
            if lower.startswith(old, index):
                out.append(new)
                index += len(old)
                break
        else:
            out.append(text[index])
            index += 1
    return "".join(out)


def redirect(location):
    pattern, target = re.search(r"proxy_redirect\s+~(\S+)\s+(\S+);", CONFIG).groups()
    match = re.search(pattern, location)
    if not match:
        return location
    return target.replace("$http_x_ingress_path", INGRESS).replace("$1", match.group(1))


# --- links, scripts and requests ------------------------------------------

# Every form upstream uses, and the path it has to arrive at.
PAGES = (
    ('<a href="/control">', "/control"),
    ('<a href="/">', "/"),
    ('<link href="/static/css/tailwind.css?v=1">', "/static/css/tailwind.css?v=1"),
    ('<script src="/static/js/schema.js?v=1">', "/static/js/schema.js?v=1"),
    ('<form action="/api/accept-license" method="post">', "/api/accept-license"),
    ("onclick=\"window.location.href='/control'\"", "/control"),
    ("fetch('/status')", "/status"),
    ("fetch('/api/' + action)", "/api/"),
    ("fetch(`/api/${action}`)", "/api/${action}"),
    ("const streamUrl = '/logs-stream?source=' + source", "/logs-stream?source="),
    ("new EventSource(`/system-action-progress?action=${action}`)",
     "/system-action-progress?action=${action}"),
    ("href:   '/device',", "/device"),
    ("{ key: 'tcp_listener', href: '/tcp-servers' }", "/tcp-servers"),
)

for source, path in PAGES:
    result = rewrite(source)
    # The same from every page, however deep its own path is.
    for page in ("/control", "/api/accept-license", "/webviewer/8100"):
        arrived = [urljoin(INGRESS + page, value)
                   for value in re.split(r"""["'`]""", result)]
        assert INGRESS + path in arrived, (page, source, result)

# These pages compare the browser's path with a list, to keep the submenu of
# the current page open.
for name in ("sharing", "udp", "tcp", "tcp-servers", "server", "http", "mqtt",
             "editcmd", "editjson"):
    assert rewrite("['/%s'].includes(currentPath)" % name) == \
        "['%s/%s'].includes(currentPath)" % (INGRESS, name)

# Nothing that is not a path of the panel may change.
for untouched in ('<a href="https://docs.aiscatcher.org/usage/gui/">',
                  "path.split('/')", "a / b", "url.includes('/login')"):
    assert rewrite(untouched) == untouched, rewrite(untouched)

# --- redirects ------------------------------------------------------------

# Accepting the licence posts to /api/accept-license and is sent on to /login.
# A relative "./login" is resolved below /api/ there, where the panel answers
# with the same redirect again, for ever.
for page in ("/", "/control", "/api/accept-license"):
    for target in ("/login", "/control?action=reboot"):
        assert urljoin(INGRESS + page, redirect(target)) == INGRESS + target, \
            (page, target, redirect(target))
assert redirect("http://receiver:8118/") == "http://receiver:8118/"
# nginx completes a rewritten Location that starts with a slash to its own
# address, http://...:8099/, unless it is told not to.
assert re.search(r"absolute_redirect\s+off;", CONFIG)

print("%d rewriting rules OK" % len(RULES))
