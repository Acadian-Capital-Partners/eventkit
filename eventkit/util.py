import asyncio
import datetime as dt
import sys
import warnings
from typing import AsyncIterator, Final


class _NoValue:
    def __bool__(self):
        return False

    def __repr__(self):
        return "<NoValue>"

    __str__ = __repr__


NO_VALUE: Final = _NoValue()


if sys.version_info >= (3, 14):

    def _thread_loop() -> asyncio.AbstractEventLoop | None:
        """Return the loop set for this thread, or None (3.14+ never creates one)."""
        try:
            return asyncio.get_event_loop()
        except RuntimeError:
            return None

else:

    def _thread_loop() -> asyncio.AbstractEventLoop | None:
        """Return the loop set for this thread, or None."""
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            try:
                return asyncio.get_event_loop_policy().get_event_loop()
            except RuntimeError:
                return None


def get_event_loop() -> asyncio.AbstractEventLoop:
    """Get asyncio event loop or create one if it doesn't exist.

    Prefers the running loop, then the thread's current loop if open,
    and otherwise creates and sets a fresh event loop. Avoids the
    Python 3.14+ RuntimeError and DeprecationWarning from
    ``asyncio.get_event_loop_policy().get_event_loop()``.
    """
    try:
        return asyncio.get_running_loop()
    except RuntimeError:
        pass
    loop = _thread_loop()
    if loop is None or loop.is_closed():
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop


async def timerange(start=0, end=None, step: float = 1) -> AsyncIterator[dt.datetime]:
    """
    Iterator that waits periodically until certain time points are
    reached while yielding those time points.

    Args:
        start: Start time, can be specified as:

            * ``datetime.datetime``.
            * ``datetime.time``: Today is used as date.
            * ``int`` or ``float``: Number of seconds relative to now.
              Values will be quantized to the given step.
        end: End time, can be specified as:

            * ``datetime.datetime``.
            * ``datetime.time``: Today is used as date.
            * ``None``: No end limit.
        step: Number of seconds, or ``datetime.timedelta``,
            to space between values.
    """
    tz = getattr(start, "tzinfo", None)
    now = dt.datetime.now(tz)
    if isinstance(step, dt.timedelta):
        delta = step
        step = delta.total_seconds()
    else:
        delta = dt.timedelta(seconds=step)
    t = start
    if t == 0 or isinstance(t, (int, float)):
        t = now + dt.timedelta(seconds=t)
        # quantize to step
        t = dt.datetime.fromtimestamp(step * int(t.timestamp() / step))
    elif isinstance(t, dt.time):
        t = dt.datetime.combine(now.today(), t)

    if t < now:
        # t += delta
        t -= ((t - now) // delta) * delta

    if isinstance(end, dt.time):
        end = dt.datetime.combine(now.today(), end)
    elif isinstance(end, (int, float)):
        end = now + dt.timedelta(seconds=end)

    while end is None or t <= end:
        now = dt.datetime.now(tz)
        secs = (t - now).total_seconds()
        await asyncio.sleep(secs)
        yield t
        t += delta
