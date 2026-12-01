import asyncio
import threading
import warnings

import eventkit.util as util


def test_get_event_loop_creates_loop_when_none_set() -> None:
    """Python 3.14+ raises RuntimeError on policy.get_event_loop() with no loop."""
    errors: list[BaseException] = []
    created: list[asyncio.AbstractEventLoop] = []

    def worker() -> None:
        try:
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always", DeprecationWarning)
                loop = util.get_event_loop()
            assert isinstance(loop, asyncio.AbstractEventLoop)
            assert not loop.is_closed()
            assert not [
                w for w in caught if issubclass(w.category, DeprecationWarning)
            ], f"Unexpected DeprecationWarning: {caught}"
            # Second call returns the same loop
            assert util.get_event_loop() is loop
            # Closed loop is replaced
            loop.close()
            loop2 = util.get_event_loop()
            assert loop2 is not loop
            assert not loop2.is_closed()
            created.append(loop2)
            loop2.close()
            asyncio.set_event_loop(None)
        except BaseException as exc:
            errors.append(exc)

    t = threading.Thread(target=worker)
    t.start()
    t.join()
    assert not errors, f"Worker failed: {errors!r}"
    assert len(created) == 1


def test_get_event_loop_returns_running_loop() -> None:
    async def check() -> bool:
        return util.get_event_loop() is asyncio.get_running_loop()

    assert asyncio.run(check()) is True
