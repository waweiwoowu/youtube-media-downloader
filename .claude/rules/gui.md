---
paths:
  - "src/ytmd/gui/**/*"
---

# gui: rules

## Map

## Rules

- **GUI view (`gui/app.py`) is view-only.** Widgets + UI state; all work goes through the controller;
  callbacks marshal back onto the Tk thread via `root.after`. Never block the Tk main loop.
- **The supervised GUI never runs pip.** With `YTMD_LAUNCHER=1` it requests updates by exiting 42 (see
  §5); the in-process update is only the fallback for `python -m ytmd.gui` run directly.

## Gotchas

## Tests

## Read more
