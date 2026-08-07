"""
Middleware Package
------------------
Custom ASGI middleware for AEGIS.

Middleware is registered in app/main.py.
Add new middleware here and import it in main.py — keep main.py clean.

Planned middleware:
  - RequestLoggingMiddleware  : structured per-request access logs
  - RateLimitMiddleware       : simple sliding-window rate limiting
  - CorrelationIDMiddleware   : X-Request-ID propagation (basic version in main.py)
"""
