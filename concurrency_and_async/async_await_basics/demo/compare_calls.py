"""Show when each function starts by printing from inside its body."""

import asyncio


def add(a: int, b: int) -> int:
    print("Inside add")
    return a + b


async def add_async(a: int, b: int) -> int:
    print("Inside add_async")
    return a + b


async def main() -> None:
    print("Calling add")
    result = add(2, 3)
    print("Got:", result)

    print("Calling add_async")
    pending_sum = add_async(2, 3)
    print("Got:", type(pending_sum).__name__)
    print("About to await")
    result = await pending_sum
    print("Got:", result)


if __name__ == "__main__":
    asyncio.run(main())
