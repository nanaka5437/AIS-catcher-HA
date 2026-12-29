# Changelog

## 0.1.1

- Fix the endless redirect after accepting the licence on first use.
- Show the progress of reboots, updates and other system actions again. Their
  event stream was requested from Home Assistant instead of the receiver.
- Keep the links on the data flow page inside the panel, and the submenu of the
  current page open.

## 0.1.0

- Initial release.
- Proxy a remote AIS-catcher-control installation through Home Assistant ingress.
- Rewrite root-relative links, redirects and session cookie paths for ingress.
- Preserve streaming log and long-running system-action connections.

