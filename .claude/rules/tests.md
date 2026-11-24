---
paths:
  - "tests/**/*"
---

# tests: rules

- **Tests:** `pytest` (network tests are marked `network` and excluded by default; run with
  `pytest -m network`). Keep the pure modules unit-tested without the network. Tests must never touch
  the real per-user engine state (`tests/conftest.py` isolates it).
