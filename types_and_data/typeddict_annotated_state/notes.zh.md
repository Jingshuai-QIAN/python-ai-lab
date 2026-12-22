# TypedDict 与 Annotated：给字典和类型写声明

假设程序里有一个 `state` 字典在几个函数之间传来传去。按计划，有个字段是 `messages`，但某次你错写成了 `state["mesages"]`，编辑器没有反应，直到跑起来才抛出 `KeyError`……而且，这些约定只写在注释里，改一处得翻好几处代码。`dict[str, Any]` 的类型标注显得宽泛无力，约等于什么也没说。

`TypedDict` 和 `Annotated` 要解决的就是这件事：

- 前者给字典定下固定的键和值类型，让类型检查器在编辑期挡住拼错的键和类型错误的值；
- 后者不改变类型，只给类型挂上程序可读的说明。

两者合起来，就是用一份声明把数据的形状写清楚，而运行时它仍是普通的 `dict`，不做任何校验。

本篇文章与相关代码基于 Python 3.11.18、mypy 2.5.0。

## 不用 `TypedDict`，问题容易出在哪？

用普通 `dict` 或 `dict[str, Any]` 存数据，有四类代价。

1. **键拼错**：读错误键名（如 `state["mesages"]`）要到运行时才抛 `KeyError`，或者用 `.get()` 静默返回 `None`；写错误键名（如 `state["mesages"] = [...]`）则静默多出一个没人读的键，不报任何错。
2. **改数据时不敢动**：各处读写它的代码不知道这份数据有哪些键、每个键是什么类型，只能假设这些内容。要加或改一个值的类型，没有可以对照的声明，只能按字符串搜索键名、再逐处读代码判断有没有依赖。信息分散、没有统一标准，既慢又难判断操作对不对。
3. **类型检查器帮不上忙**：普通 `dict` 或 `dict[str, Any]` 下，取出的值没有类型信息，IDE 补全和静态检查都失效。
4. **字段说明没有位置**：单位、取值范围或“只追加不覆盖”这类约定只能写在注释里，程序读不到，改动时注释也容易和代码脱节；下游框架（如 LangGraph）也没法消费。

第 2 类代价最隐蔽。数据本身只有一行，难的是改它。（如下）假设某份数据有两个人用。

```python
state = {"messages": ["你好"], "step": 1}

def append_reply(text: str) -> None:
    state["messages"].append(text)  # 假定 messages 是 list

def step_label() -> str:
    current = state["step"]         # 假定 step 是 int
    return f"第 {current + 1} 步"    # 依赖已经往下走了一层
```

那么第 2 类代价主要表现在两个方面：

- **加字段**：比如加一个 `retry: int`，得确认所有构造 `state` 的地方都补上这个键，以及所有整个遍历、存储、转发这份字典的地方都认识它。没有声明列出“合法键只有这几个”，漏了哪一处都不会有人提醒；只能搜 `"messages"`、`"step"` 这样的字符串自己去对照。
- **改类型**：比如把 `step` 从 `int` 改成 `str`，搜 `state["step"]` 只能停在 `current = state["step"]` 这一行，看不出下一行 `current + 1` 会出错。这一点，检查器也无能为力；在检查器眼里， `current` 只是 `Any` 类型，`+` 两边是什么它不管。

## TypedDict：给字典定下键和值类型

`TypedDict` 给“键集合固定”的字典写类型声明：用类声明键集合与每个键的值类型。

```python
from typing import TypedDict

class State(TypedDict):
    messages: list[str]
    step: int

state: State = {"messages": ["hi"], "step": 1}   # 键和值类型都对
bad: State = {"messages": "hi", "step": "1"}     # 两处都会被检查器标红

print(type(state))
print(type(bad["messages"]))
```

输出：

```text
<class 'dict'>
<class 'str'>
```

- “类型检查器”指只读源码、不运行代码的那类工具。常见的检查器有 VS Code 的 Pylance / pyright、PyCharm 的内置检查、命令行 `mypy` 或 `pyright`。
- 检查器看到 `class State(TypedDict)` 就知道这是一张键与值类型都定死的字典表，因此 `state["mesages"]`（键拼错）或 `state["step"] = "1"`（值类型不对）会在编辑器里画出红色波浪线。
- 运行时，这些注解没有任何作用：`print(type(state))` 输出 `<class 'dict'>`；`bad` 里的字符串也原样存着，不报错。

## 换上 TypedDict 后，检查器具体挡住了什么

同一段拼错键的代码，有没有声明 TypedDict，mypy 的反馈完全不同。

```python
# 未声明 TypedDict
state: dict[str, Any] = {"messages": ["你好"], "step": 1}

def read_typo() -> Any:
    return state["mesages"]

def write_typo() -> None:
    state["mesages"] = ["新消息"]
```

```python
# 声明 TypedDict（State 的声明见上一节）
state: State = {"messages": ["你好"], "step": 1}

def read_typo() -> list[str]:
    return state["mesages"]

def write_typo() -> None:
    state["mesages"] = ["新消息"]
```

mypy 2.5.0 的输出（行号来自完整文件）：

```text
--- typo_plain_dict.py ---
Success: no issues found in 1 source file

--- typo_typeddict.py ---
typo_typeddict.py:23: error: TypedDict "State" has no key "mesages"  [typeddict-item]
typo_typeddict.py:23: note: Did you mean "messages"?
typo_typeddict.py:28: error: TypedDict "State" has no key "mesages"  [typeddict-unknown-key]
typo_typeddict.py:28: note: Did you mean "messages"?
Found 2 errors in 1 file (checked 1 source file)
```

- 未声明 TypedDict 时，`dict[str, Any]` 对任何字符串键都放行，检查器无从比对。
- 声明 TypedDict 后，读写两处拼错的键都被标红，并顺手给出 `Did you mean "messages"?`，把发现问题的时机从“跑起来后”提前到“刚写完代码时”。

改动数据时，同理：`TypedDict` 把“有哪些键、各是什么类型”从各处代码的假设里提出来，写成 `State` 从而统一声明。之后改字段类型或加字段，检查器能按声明把构造和使用它的地方标出来，不用只靠搜字符串。

总之，有了 `TypedDict` 之后，在数据相关的操作中，类型信息能被高效汇总，正确率、效率和信心都能提高。

## TypedDict 与 pydantic、dataclass 的分工

`TypedDict` 声明了 `messages: list[str]` 和 `step: int`，运行时真的会拦错值吗？不会。下面还是前面那个 `State`：

```python
def new_state() -> State:
    return {"messages": ["你好"], "step": 1}

def read_messages(state: State) -> list[str]:
    return state["messages"]

state = new_state()
state["step"] = "1"                # 声明是 int，运行时存成 str
state["messages"] = "不是列表"      # 声明是 list[str]，同样不拦
print(f'state["step"]      -> {state["step"]!r} ({type(state["step"]).__name__})')
print(f'state["messages"]  -> {state["messages"]!r} ({type(state["messages"]).__name__})')
print(f"type(state)        -> {type(state)}  (a plain dict)")

state = new_state()
state["mesages"] = ["新消息"]
print(f'after state["mesages"] = ["新消息"] -> keys {sorted(state)}')
print(f"read_messages(state) (declared key) -> {read_messages(state)}")
print(f'state["mesages"] (written key)      -> {state["mesages"]}')
print(f"len(state) -> {len(state)}  (was 2 before the write)")
```

输出：

```text
state["step"]      -> '1' (str)
state["messages"]  -> '不是列表' (str)
type(state)        -> <class 'dict'>  (a plain dict)
after state["mesages"] = ["新消息"] -> keys ['mesages', 'messages', 'step']
read_messages(state) (declared key) -> ['你好']
state["mesages"] (written key)      -> ['新消息']
len(state) -> 3  (was 2 before the write)
```

注意 `len(state)` 从 2 变成 3：拼错的写入没有报错，只是让字典多了一个没人读的键。检查器标红只是编辑期的提示，运行时 `TypedDict` 和普通 `dict` 完全一样，类型不符的值、拼错的写入都不会报错。

这是 `TypedDict` 的边界，也是需要让它与 pydantic、dataclass 分工的重要原因。常见的分工情形如下：

- **外部输入需要运行时校验**：API 响应、用户输入、文件内容这类数据，不要指望 `TypedDict`，它不拦字段名称与类型的错误，那是 `pydantic` 的职责。实际写法是先交给 pydantic 校验，再用 `TypedDict` 描述程序内部的数据形状。
- **需要实例行为**：如果数据类型需要包含默认值、方法等实例行为，则适合用 `dataclass` 或 pydantic 模型；`TypedDict` 的功能仅限于描述字典的字段名称和类型。

## Annotated：给字段的说明，不改变类型

比如 `messages` 的说明“按时间顺序排列”，或者单位、取值范围这类约定，除了写注释还能放哪？`Annotated` 可以把它们挂在类型上，作为元数据。例如

```python
from typing import Annotated, TypedDict

def check_range(value: str) -> None:
    pass

class Field(TypedDict):
    title: Annotated[str, "窗口标题"]      # 元数据：字符串
    label: Annotated[str, check_range]    # 元数据：函数
    note : Annotated[str, 1, {"max": 5}]  # 元数据：数字 + 字典

def show(text: str) -> None:
    pass

def show_range(text: Annotated[str, check_range]) -> None:
    pass

state: Field = {
    "title": "标题", 
    "label": "范围", 
    "note" : "说明"
}

show(state["label"])            # 元数据是函数，基础类型同为 str，通过
show_range(state["title"])      # 元数据是字符串，基础类型同为 str，通过
state["title"] = state["note"]  # 两边元数据不同，基础类型都是 str

bad: Annotated[int, "数字"] = state["title"]   # 唯一被报错的一行
```

- 元数据可以是任意 Python 对象；类型后面可以跟一个或多个（用逗号 `,` 分隔）元数据对象。
- 对类型检查器来说，`title`、`label`、`note` 都是 `str`。元数据只能由读注解的程序自己取出来用（比如当作字段的说明文字，或交给下游框架消费）；没有程序读它时，它就只是一个被存下来的信息。
- `Annotated` 不改变类型本身，检查器比较的始终是字段类型，而不检查元数据。

mypy 2.5.0 的输出（行号来自完整文件）：

```text
metadata_check.py:46: error: Incompatible types in assignment (expression has type "str", variable has type "int")  [assignment]
Found 1 error in 1 file (checked 1 source file)
```

只报了基础类型不匹配的那一行，元数据差异一处都没提。因此，元数据不影响字段类型的判断：`Annotated[int, "秒"]` 和 `Annotated[int, "毫秒"]` 在检查器眼里都是 `int`，互相赋值、传参都不报错——没法靠说明文字，让检查器区分两个基础类型相同的字段。要做到这一点，得用 `NewType` 或彼此独立的类，比如：

```python
from typing import NewType

Seconds = NewType("Seconds", int)
Millis  = NewType("Millis" , int)

def wait(seconds: Seconds) -> None:
    pass

wait(Millis(500))
```

这段代码中，`Seconds` 和 `Millis` 被 `NewType` 设置为了两种不同的数据类型。于是，最后一行的传参，mypy 直接报类型不兼容：

```
mypy: Argument 1 to "wait" has incompatible type "Millis"; expected "Seconds"  [arg-type]
```

## 把注解和元数据读出来

### `get_type_hints`

写上去的说明，程序怎么拿到？

- 读注解的入口是 `typing.get_type_hints(obj)`：它接收一个类、函数或模块，读出其上的类型注解并返回 `{名字: 类型}` 的字典，顺手把字符串形式的前向引用（详见下一章节）解析成真正的类型对象。
- 默认情况下，`Annotated` 的元数据在这一步会被剥掉，只留下类型本体；要拿回元数据，得加上 `include_extras=True`。

例如

```python
from typing import Annotated, TypedDict, get_type_hints

class Label(TypedDict):
    title: Annotated[str, "窗口标题"]

print(get_type_hints(Label))
print(get_type_hints(Label, include_extras=True))  # 保留元数据
hint = get_type_hints(Label, include_extras=True)["title"]
print(hint.__metadata__)  # 打印元数据
```

输出

```text
{'title': <class 'str'>}
{'title': typing.Annotated[str, '窗口标题']}
('窗口标题',)
```

### 前向引用

写注解时，如果引用的类型此刻还没有定义出来，直接写它的名字会立刻 `NameError`（注解在定义时求值），所以允许把类型写成字符串，等以后再解析。

```python
from typing import get_type_hints

class Node:
    value: int
    next: "Node | None"

class Broken:
    next: "Missing"

print(Node.__annotations__)
print(get_type_hints(Node)["next"])
try:
    get_type_hints(Broken)
except NameError as error:
    print(f"NameError: {error}")
```

输出：

```text
{'value': <class 'int'>, 'next': 'Node | None'}
__main__.Node | None
NameError: name 'Missing' is not defined
```

- `Node.__annotations__` 里 `next` 的类型是一段字符串，直接用它是拿不到真实类型的。
- `get_type_hints` 把这些字符串解析成真正的类型对象。代价是解析时机被推到了调用 `get_type_hints` 的那一刻：名字那时还没定义（拼错，或只存在于函数局部作用域里）会直接抛 `NameError`，上面 `Broken` 就是这样。

**易混淆点**：写注解时“类型还没有定义”和调用 `get_type_hints` 时“类型依旧没有定义”是两回事。前者可以用引号把类型注解暂时写成字符串来通过检查；后者发生在解析的那一刻，逃不过，只能抛出 `NameError`。

- `Node` 的 `"Node | None"`：写 `class Node` 时 `Node` 确实还不存在，但等到 `get_type_hints(Node)` 被调用时，类已经创建完、`Node` 也已绑定在 `__main__` 的全局命名空间里，所以 `Node` 和 `None` 都能查到，拼出 `Node | None`。
- `Broken` 的 `"Missing"`：这个名字从头到尾没有任何地方定义过，调用时在全局命名空间里查不到，于是抛 `NameError: name 'Missing' is not defined`。

所以字符串注解只是把求值推迟到调用 `get_type_hints` 的那一刻，并不能保证解析成功；成功的前提是那一刻这个名字能在模块的全局命名空间里查到。

上面说的模块全局命名空间，指的是类所在的模块（`sys.modules[cls.__module__]`）的全局变量区，不包括任何函数的局部变量。类定义在函数内部时，它的字符串注解默认仍按模块全局区查找，函数里定义的其他类型即使当时可见也查不到：

```python
from typing import get_type_hints

def build():
    class Inner:
        pass

    class Outer:
        inner: "Inner"

    print(get_type_hints(Outer, localns={"Inner": Inner}))
    return Outer

Outer = build()
try:
    get_type_hints(Outer)
except NameError as error:
    print(f"NameError: {error}")
```

输出

```text
{'inner': <class '__main__.build.<locals>.Inner'>}
NameError: name 'Inner' is not defined
```

`Inner` 和 `Outer` 都在函数 `build` 内部定义：写 `"Inner"` 时这个名字在局部作用域里可见，但 `get_type_hints(Outer)` 只查模块全局区，而 `Inner` 从未绑定到模块全局，所以照样抛 `NameError`，原因和 `Broken` 的 `"Missing"` 相同。确实要在函数内部定义类并用字符串注解，可以显式传入 `localns`（如上面的 `localns={"Inner": Inner}`），或者把相关名字放进模块全局。

## 可选字段：total=False、Required 与 NotRequired

字典里不是每个键都必然出现时，有两种相反的写法。

- `class ChatState(TypedDict, total=False)` 把类里声明的键全部设为可选，构造时省略不报错；想让其中某个键回到必填，用 `Required[T]` 把它包起来。
- 默认就是 `total=True`：所有键必填，想只把某一个键标成可选，用 `NotRequired[T]`。

```python
from typing import NotRequired, Required, TypedDict, get_type_hints

class ChatState(TypedDict, total=False):
    messages: list[str]
    draft: str
    step: Required[int]

class Reply(TypedDict):
    messages: list[str]
    step: int
    note: NotRequired[str]

missing_required: ChatState = {"draft": "写一半"}   # 缺了必填的 step
unknown_key: ChatState = {"step": 1, "nope": 1}     # 可选键照样不能拼错

def set_draft(state: ChatState) -> None:
    state["draft"] = 123                             # 值类型仍然要匹配
```

mypy 2.5.0 对这三处写法的报告（行号来自完整文件；同一份完整报告里还有下一节合并相关的三条，这里先省略）：

```text
optional_keys_check.py:47: error: Missing key "step" for TypedDict "ChatState"  [typeddict-item]
optional_keys_check.py:50: error: Extra key "nope" for TypedDict "ChatState"  [typeddict-unknown-key]
optional_keys_check.py:55: error: Value of "draft" has incompatible type "int"; expected "str"  [typeddict-item]
```

检查器的规则可以归成三句：没写 `Required` 的键可以省，标了 `Required` 的键省了就报 `Missing key`；可选键仍然要拼对；值类型仍然要匹配（`NotRequired` 的 `note` 也是同一个规则）。

运行时的类属性直接记着哪些键必填，字典本身仍是普通 `dict`：

```python
state: ChatState = {"step": 1, "draft": "写一半"}
print(f"__total__          -> {ChatState.__total__}")
print(f"__required_keys__  -> {sorted(ChatState.__required_keys__)}")
print(f"__optional_keys__  -> {sorted(ChatState.__optional_keys__)}")
print(f'"messages" in state -> {"messages" in state}')
try:
    state["messages"]
except KeyError as error:
    print(f'state["messages"]  -> KeyError: {error}')
print(f'state.get("messages", []) -> {state.get("messages", [])}')
```

输出：

```text
__total__          -> False
__required_keys__  -> ['step']
__optional_keys__  -> ['draft', 'messages']
"messages" in state -> False
state["messages"]  -> KeyError: 'messages'
state.get("messages", []) -> []
```

`NotRequired` 只给一个键标可选，其余键保持必填：

```python
reply: Reply = {"messages": ["你好"], "step": 1}
print(f"__required_keys__  -> {sorted(Reply.__required_keys__)}")
print(f"__optional_keys__  -> {sorted(Reply.__optional_keys__)}")
print(f'"note" in reply     -> {"note" in reply}')
try:
    reply["note"]
except KeyError as error:
    print(f'reply["note"]      -> KeyError: {error}')
print(f'reply.get("note")  -> {reply.get("note")!r}')
hints = get_type_hints(Reply, include_extras=True)
print(f"get_type_hints(include_extras=True)['note'] -> {hints['note']}")
print(f"get_type_hints(Reply)['note']               -> {get_type_hints(Reply)['note']}")
```

输出：

```text
__required_keys__  -> ['messages', 'step']
__optional_keys__  -> ['note']
"note" in reply     -> False
reply["note"]      -> KeyError: 'note'
reply.get("note")  -> None
get_type_hints(include_extras=True)['note'] -> typing.NotRequired[str]
get_type_hints(Reply)['note']               -> <class 'str'>
```

- 检查器只管“构造时要不要写这个键”，读取时不拦：mypy 对直接 `state["messages"]` 不报错，没注意到就会在运行时抛 `KeyError`。读取可选键要自己用 `state.get("messages")` 或 `"messages" in state` 兜底。
- `NotRequired` 在运行时只是注解上的包装：`get_type_hints(..., include_extras=True)` 得到 `typing.NotRequired[str]`，不带 `include_extras` 会剥成 `str`。
- 实操建议：默认保持 `total=True`、只给个别字段加 `NotRequired`，以后新增可选字段不会动到已有键的必填性；只有大多数键都可省时再用 `total=False`。

## 合并多个 TypedDict

状态由几个来源的字段拼成（消息 + 步骤 + 审计信息），或几组公共字段被多处复用时，可以把公共字段各自声明成 `TypedDict`，再用继承合并。合并后键是并集，每个键的必填或可选按它原来所在的声明保留。沿用上一节的 `Reply`：

```python
class Audit(TypedDict, total=False):
    trace_id: str

class RunState(Reply, Audit):
    role: str

class DraftState(Reply, total=False):
    draft: str
```

运行结果：

```python
print(f"RunState  __required_keys__ -> {sorted(RunState.__required_keys__)}")
print(f"RunState  __optional_keys__ -> {sorted(RunState.__optional_keys__)}")
state: RunState = {"messages": ["你好"], "step": 1, "role": "agent"}
print(f"state keys        -> {sorted(state)}  (trace_id omitted)")
print(f"type(state)       -> {type(state)}  (still a plain dict)")
print(f"DraftState __required_keys__ -> {sorted(DraftState.__required_keys__)}")
print(f"DraftState __optional_keys__ -> {sorted(DraftState.__optional_keys__)}")
```

输出：

```text
RunState  __required_keys__ -> ['messages', 'role', 'step']
RunState  __optional_keys__ -> ['note', 'trace_id']
state keys        -> ['messages', 'role', 'step']  (trace_id omitted)
type(state)       -> <class 'dict'>  (still a plain dict)
DraftState __required_keys__ -> ['messages', 'step']
DraftState __optional_keys__ -> ['draft', 'note']
```

- `RunState` 合并了 `Reply`、`Audit` 和新增的 `role`：`Reply` 里的 `messages`、`step` 和新增的 `role` 必填，`Reply` 的 `note` 与 `Audit` 的 `trace_id` 可选。
- 子类上写 `total=False` 只影响新增的键（`DraftState` 只有 `draft` 变成可选，继承来的键保持原样）。

合并后的声明仍要满足各键原本的必填性，冲突也会在类定义处被检查器报出来：

```python
merged_missing: RunState = {"messages": [], "step": 0}   # 合并后仍缺必填的 role

class ConflictState(ChatState, Reply):
    pass

class WrongTypeState(Reply):
    step: str
```

同一份报告余下的三条（行号同样按完整文件）：

```text
optional_keys_check.py:60: error: Missing key "role" for TypedDict "RunState"  [typeddict-item]
optional_keys_check.py:64: error: Field "messages" is required in base class "Reply" but can be deleted in base class "ChatState"  [misc]
optional_keys_check.py:72: error: Definition of field "step" incompatible with base class "Reply"  [misc]
```

- `merged_missing` 说明合并后的声明仍要满足各键原本的必填性。
- `ConflictState` 里同一个键 `messages` 在一个基类必填、在另一个基类可选，合并被拒绝。
- `WrongTypeState` 用不兼容的类型（`str`）重定义基类 `Reply` 的 `step`（`int`），也被拒绝。

## 合起来用与落点

`TypedDict` 和 `Annotated` 合起来回答“这份数据长什么样”：键与类型交给 `TypedDict`，额外的说明交给 `Annotated`。实际工作里的落点大概是这几件事：

- 定义一份带声明的字典结构，读写都按同一份声明来。
- 给字段附加说明，比如单位、取值范围或约定，让读注解的程序取用。
- 阅读真实代码里的 `Annotated[str, "说明"]` 这类写法，分清哪部分是类型、哪部分是元数据。
- 可选字段与声明合并：`total=False` / `NotRequired` 控制哪些键可省，多个 `TypedDict` 用继承合并。

回到开头：编辑期检查器替你记得这份声明，运行时它仍是普通 `dict`，坏数据不会自己停下。想同时要运行时校验，就让 pydantic 守门口；这份声明负责把程序内部数据的形状写在一处，让写代码、改字段的那几分钟轻松一点。
