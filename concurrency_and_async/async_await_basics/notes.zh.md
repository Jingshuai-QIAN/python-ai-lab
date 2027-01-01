# Python 的 `async` 和 `await` 基础

假设程序要下载两张图片。发出第一张图片的下载请求后，程序可以趁着等待服务器响应的时间，发出第二个请求。这就是异步编程的一种用法。

`async` 和 `await` 是 Python 的两个关键字。把 `async` 加在 `def` 前面，写成 `async def`，就能定义本文所说的**异步函数**，也叫**协程函数**。这种函数可以在等待结果时暂停，等结果准备好后再从暂停的地方继续执行。

在异步函数里，用 `await` 指明要等待哪个操作完成。比如，用 `await` 等待服务器响应时，程序就有机会去处理另一个下载请求。

## 1. 调用异步函数后，函数体什么时候开始执行？

### 对比普通函数和用 `async def` 定义的协程函数

同样是算 `2 + 3`，调用普通函数 `add(2, 3)` 时，Python 会立即执行函数体，算出并返回 `5`。调用协程函数 `add_async(2, 3)` 时，Python 会先返回一个协程对象。此时函数体里的第一条语句还没执行。在下面的例子里，我们把这个对象保存到 `pending_sum`，等执行到 `await pending_sum` 时，Python 才开始执行 `add_async` 的函数体。

怎么知道函数体什么时候开始执行？我们把 `print` 放在两个函数体的第一行。`add` 一开始执行就会打印 `Inside add`，`add_async` 一开始执行就会打印 `Inside add_async`。

如果直接写 `await add_async(2, 3)`，调用和 `await` 紧挨着，单看输出就分不清是哪一步让函数体开始执行。把这两步拆开，就能在调用返回后、执行 `await` 前打印一行 `About to await`（即将执行 `await`）。如果调用时就执行了函数体，`Inside add_async` 应该出现在这行之前。如果等到 `await` 时才执行，它就会出现在这行之后。

读代码时，可以先看最后一行 `asyncio.run(main())`。`asyncio` 是 Python 标准库中用来运行和调度协程的模块。`main` 也是协程函数，所以调用 `main()` 只会创建一个协程对象。外层的 `asyncio.run(...)` 负责运行这个协程，直到它结束。因此，下面的打印顺序要从 `main` 的第一条语句开始看。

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

再看协程函数。`Got: coroutine` 表明调用 `add_async(2, 3)` 得到的是一个协程对象。`Inside add_async` 出现在 `About to await` 之后，说明调用返回时，函数体还没开始执行。等 `main` 执行到 `result = await pending_sum` 时，Python 才进入 `add_async`，打印消息、计算加法，再把返回的 `5` 赋给 `result`。

### 每个用到 `await` 的函数都要用 `asyncio.run()` 启动吗？

不需要。这个脚本只在入口处用一次 `asyncio.run(main())`。之后，`main` 按顺序执行，打印完 `About to await`，下一步就会执行 `await pending_sum`。等 `add_async` 返回结果后，`main` 才会继续执行最后一条 `print`。

`add_async` 自己只做加法，没有需要等待的操作，所以它的函数体里没有 `await`。假如在加法前加一行 `await asyncio.sleep(1)`，让它先等一秒，`main` 仍然可以用原来的 `await pending_sum` 等它算完，无需再调用一次 `asyncio.run()`。

### 在函数外面能直接写 `await` 吗？

在普通的 `.py` 脚本里，`await` 必须写在 `async def` 定义的函数体内。直接在文件顶层写 `result = await add_async(2, 3)` 会报语法错误。如果脚本只需要运行这一次加法，保留上面的 `import asyncio` 和 `add_async` 定义，就可以省去 `main`，直接在文件顶层写下面两行。这里的 `asyncio.run()` 会把协程返回的 `5` 交给调用方。

```python
result = asyncio.run(add_async(2, 3))
print(result)
```

有些交互环境支持在函数外直接写 `await`。例如，在终端运行 `python -m asyncio` 打开异步交互环境后，先定义上面的 `add_async`，就可以直接输入 `await add_async(2, 3)`。
