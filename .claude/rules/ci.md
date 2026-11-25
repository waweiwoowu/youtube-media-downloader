---
paths:
  - ".github/**/*"
---

# ci: rules

## Map

## Rules

- never add a path a check reads to the workflow's `paths` negations, and remove those filters if
  checks ever become required (they're only safe while no check can be required:
  `docs/status.md#hosts`);

## Gotchas

## Tests

## Read more
