"""The 403 recovery policy: run an attempt, and on 403 walk an ordered ladder."""

from ytmd.errors import ForbiddenError


def run_with_resilience(base, ladder, attempt, logger=None):
    """Run ``attempt(base)``; if it raises ForbiddenError, walk ``ladder``.

    - ``attempt(params)`` performs the operation with the given AttemptParams and
      MUST raise ``ForbiddenError`` on an HTTP 403.
    - A non-403 error from the **first** attempt propagates immediately (fail fast
      — e.g. a private/region-locked video is not worth retrying).
    - Within the ladder, **any** per-step failure is tolerated (a step may fail for
      a non-403 reason, e.g. a browser whose cookies aren't available) and the next
      step is tried. The last error is raised if every step is exhausted.

    Returns the first successful attempt's result.
    """
    try:
        return attempt(base)
    except ForbiddenError as first:
        last = first
        for params in ladder:
            if logger:
                logger.info("403 recovery: trying ladder step '%s'", params.name)
            try:
                result = attempt(params)
                if logger:
                    logger.info("403 recovery: step '%s' succeeded", params.name)
                return result
            except Exception as e:  # tolerate any per-step failure; try the next
                if logger:
                    logger.warning("403 recovery: step '%s' failed: %s", params.name, e)
                last = e
                continue
        raise last
