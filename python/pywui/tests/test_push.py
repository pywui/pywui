"""`pywui.push` on a computer: nothing comes, and nothing fails."""

import asyncio

import anyio
from pywui import push


def test_none_on_a_computer() -> None:
    async def main() -> None:
        assert not push.available()
        assert await push.token() is None
        with anyio.move_on_after(0.05) as scope:
            async with push.received() as messages:
                async for _ in messages:
                    raise AssertionError("nobody sent it")
        assert scope.cancelled_caught

    asyncio.run(main())
