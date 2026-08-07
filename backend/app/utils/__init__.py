"""
Utils Package
--------------
Small, stateless helper functions shared across the backend.

Each utility file should be independent — no imports from other
app modules (only stdlib / third-party). That keeps them testable
in isolation without spinning up the full app.

Planned utilities:
  utils/
  ├── time.py        — UTC helpers, timestamp formatting
  ├── formatting.py  — bytes → human-readable, % formatting
  └── validators.py  — extra Pydantic validators (hostname regex, etc.)
"""
