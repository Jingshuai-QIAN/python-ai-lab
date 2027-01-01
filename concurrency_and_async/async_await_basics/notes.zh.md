# Python 的 `async` 和 `await` 基础

假设程序要下载两张图片。发出第一张图片的下载请求后，程序可以趁着等待服务器响应的时间，发出第二个请求。这就是异步编程的一种用法。

`async` 和 `await` 是 Python 的两个关键字。把 `async` 加在 `def` 前面，写成 `async def`，就能定义本文所说的**异步函数**，也叫**协程函数**。这种函数可以在等待结果时暂停，等结果准备好后再从暂停的地方继续执行。

在异步函数里，用 `await` 指明要等待哪个操作完成。比如，用 `await` 等待服务器响应时，程序就有机会去处理另一个下载请求。

## 1. 调用异步函数后，函数体什么时候开始执行？

### 对比普通函数和用 `async def` 定义的协程函数

同样是算 `2 + 3`，调用普通函数 `add(2, 3)` 时，Python 会立即执行函数体，算出并返回 `5`。调用协程函数 `add_async(2, 3)` 时，Python 会先返回一个协程对象。此时函数体里的第一条语句还没执行。在下面的例子里，我们把这个对象保存到 `pending_sum`，等执行到 `await pending_sum` 时，Python 才开始执行 `add_async` 的函数体。

怎么知道函数体什么时候开始执行？我们把 `print` 放在两个函数体的第一行。`add` 一开始执行就会打印 `Inside add`，`add_async` 一开始执行就会打印 `Inside add_async`。

如果直接写 `await add_async(2, 3)`，调用和 `await` 紧挨着，单看输出就分不清是哪一步让函数体开始执行。把这两步拆开，就能在调用返回后、执行 `await` 前打印一行 `About to await`（即将执行 `await`）。如果调用时就执行了函数体，`Inside add_async` 应该出现在这行之前。如果等到 `await` 时才执行，它就会出现在这行之后。

```python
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
```

在本节目录下运行 `python demo.py`，就能看到[这段代码](demo/compare_calls.py)的输出。

```text
Calling add
Inside add
Got: 5
Calling add_async
Got: coroutine
About to await
Inside add_async
Got: 5
```

先看普通函数。`Inside add` 出现在 `Got: 5` 之前。执行 `result = add(2, 3)` 时，Python 先进入 `add`，打印消息、计算加法，再把返回的 `5` 赋给 `result`。

再看协程函数。`Calling add_async` 后面紧跟着 `Got: coroutine`。这行打印的是 `pending_sum` 的类型名。`add_async` 是协程函数，调用它得到的 `pending_sum` 是一个协程对象，保存着这次调用传入的两个数。

关键在于，直到打印完 `About to await`，我们都没看到 `Inside add_async`。在这个例子里，执行到 `result = await pending_sum` 时，Python 才进入 `add_async`，打印消息并返回 `5`。

这里特意让 `add_async` 只做加法。即使函数体里没有 `await`，用 `async def` 定义的这个函数依然是协程函数。例子里的 `await` 写在调用方 `main` 里，脚本最后一行用 `asyncio.run(main())` 启动它。
