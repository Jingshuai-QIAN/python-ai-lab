# Pydantic：把 LLM 的字符串响应变成可靠对象

[English](notes.md) | **简体中文**

想让程序直接使用模型的回答，最顺手的方式就是让它返回 JSON。可 JSON 看起来已经很像一个对象，到你手里时仍然只是一段 `str`。`json.loads` 能把这段文本变成字典，却不会替你把字段类型、必填项和取值范围检查一遍。而 Pydantic 可以做到这些：把字段类型、必填项和取值范围都写进一个模型定义，由它一次完成解析和校验。

本篇文章与相关代码基于 pydantic 2.14.4 编写。

## 模型返回的永远是一段字符串

模型返回的响应往往长这样：

````text
```json
{
  "title": "深度学习",
  "author": "Ian Goodfellow",
  "year": "2016",
  "publisher": "MIT Press"
}
```
以上信息摘自原书封面。
````

这段文本看起来结构清晰，但它是 `str`，不是对象。想把它变成能按字段取值、能逐项校验的数据，不用 pydantic 时至少得手写四步。

1. **剥 Markdown 围栏**：模型习惯把 JSON 包进代码围栏（用三个反引号包起来的代码块），再补一句说明。直接拿整段文本调 `json.loads`，得到的是 `JSONDecodeError -> Expecting value: line 1 column 1 (char 0)`，报错位置指向第一个反引号。你得自己找出围栏起止位置再切片。
2. **解码成字典**：`json.loads` 只保证文本是合法 JSON。模型把 `year` 写成 `"2016"`，解出来就是 `'2016'`（`str` 类型），而不会替你转成 `int`。
3. **逐字段检查**：必填、类型、取值范围全要手写。必填字段得先抄一份清单：

    ```python
    REQUIRED_FIELDS = ("title", "author", "year", "publisher")
    ```

    这份清单是从提示词里抄过来的转录件，和提示词之间没有任何同步机制。提示词新加一个字段，代码不知情；代码删掉一个字段，模型返回依然能通过解析。
4. **拼错误文本**：要一次列出所有问题，就得先收集再抛出：

    ```python
    problems = [
        f"missing field: {name}" for name in REQUIRED_FIELDS if name not in raw
    ]

    year: object = raw.get("year")
    if year is not None:
        try:
            year = int(str(year))
        except ValueError:
            problems.append(f"year is not a number: {year!r}")

    if problems:
        raise ValueError("; ".join(problems))
    ```

    校验 `{"title": "深度学习", "year": "2016 年"}` 时得到 `ValueError -> missing field: author; missing field: publisher; year is not a number: '2016 年'`；如果随手 `raise`，第一条错误就中断，调用方只能一次次试。

**最隐蔽的代价**是漏检不报错：检查只覆盖被写下来的那几条规则，没写的部分既不会失败，也不会给出提示。例如，上面那段手写校验至少有两处漏洞。

1. **多余的键**。比如，响应多了 `isbn` 字段：

    ```python
    raw = {
        "title": "深度学习",
        "author": "Ian Goodfellow",
        "year": "2016",
        "publisher": "MIT Press",
        "isbn": "978-7",
    }
    ```

    手写校验只核对 `REQUIRED_FIELDS` 里的四个名字在不在，没有检查 `raw` 里还有没有别的键。因此，`problems` 是空的，`isbn` 留在了字典里。手写校验 “通过” 只能说明四个必填字段齐全，不能说明这份数据符合契约；多出来的键如果进入下游（生成列名、表格或构造参数），产生的错误可能就已经不会直接指向响应内容本身了。

2. **校验结果没有落回数据里**。上面代码里的 `year = int(str(year))` 改的只是局部变量 `year`，没有写回字典，所以 “校验通过” 之后 `raw["year"]` 仍然是字符串 `'2016'`。只有在下游用它进行算术时，错误才会出现：

    ```python
    raw["year"] + 1  # TypeError: can only concatenate str (not "int") to str
    ```

    错误指向加法运算，而不是把数字写成字符串的疏忽。校验阶段其实算出了 `2016`，但它只活在局部变量里。补一句 `raw["year"] = year` 能消掉这里的错误，可碰到新字段、新写法，类似的漏检还是可能出现。

## Pydantic `BaseModel` 把契约收进一处

换成 pydantic，先把四个字段声明成一个 `BaseModel`：

```python
from pydantic import BaseModel

class Book(BaseModel):
    """One book as the prompt asks the model to return it."""

    title    : str
    author   : str
    year     : int
    publisher: str
```

下文的 `Field`、`ConfigDict`、`ValidationError` 也和 `BaseModel` 一样从 `pydantic` 导入。

`BaseModel` 是 pydantic 的数据模型基类，字段名、类型直接写在其中。它接手的不是全部四步：

- 方法 `Book.model_validate_json` 接收 JSON 字符串，并在一次调用里解析、校验；JSON 格式非法和字段值不对都会抛 `ValidationError`。
- 但 pydantic 不剥 Markdown 围栏。把上面那段带围栏的响应原样交给它，第一个错误是 `json_invalid`，位置 `loc` 为空元组，消息是 `Invalid JSON: expected value at line 1 column 1`。

所以围栏仍然得先剥掉，再调用 `Book.model_validate_json(...)`，得到：

```python
title     = '深度学习'
author    = 'Ian Goodfellow'
year      = 2016
publisher = 'MIT Press'
```

手里已经有 Python 字典时用 `model_validate`，它不做 JSON 解析，只校验传进去的值。这个方法和 `model_validate_json` 一样，返回模型实例，校验出错时抛 `ValidationError`。

校验失败时，`ValidationError` 会一次收集全部问题，而不是碰到第一条就中断。校验 `{"title": "深度学习", "year": "2016 年"}` 时，pydantic 抛出 3 个错误：

```text
ValidationError -> 3 errors
 - ('author',) missing Field required
 - ('year',) int_parsing Input should be a valid integer, unable to parse string as an integer
 - ('publisher',) missing Field required
```

补充介绍 `error.errors()`：它把报告变成一个字典列表，每个未通过的字段对应一个字典。例如

```python
[
    {
        "type" : "missing",
        "loc"  : ("author",),
        "msg"  : "Field required",
        "input": {"title": "深度学习", "year": "2016 年"},
        "url"  : "https://errors.pydantic.dev/2.14/v/missing",
    },
    {
        "type" : "int_parsing",
        "loc"  : ("year",),
        "msg"  : "Input should be a valid integer, unable to parse string as an integer",
        "input": "2016 年",
        "url"  : "https://errors.pydantic.dev/2.14/v/int_parsing",
    },
    ...
]
```

字典里：

- `loc` 是指向字段的元组路径，这里为 `("author",)`；
    - 特殊情况：非法 JSON 这类响应体级别的错误没有字段路径，故 `loc` 是空元组。
- `type` 是失败类型的短代码；`msg` 是具体的失败原因。

所以第 3、4 步不用自己写逐字段检查，也不用自己描述失败原因：`error.errors()` 已经给出每条错误的字段路径和失败原因，按行格式化即可。遍历它就能整理出回喂模型的重试文本：

```python
lines = []
for item in error.errors():
    # 响应体级别的错误没有字段路径，落到 body。
    field = ".".join(str(part) for part in item["loc"]) or "body"
    lines.append(f"- {field}: {item['msg']}")
feedback = "The previous response failed validation. Fix these fields:\n" + "\n".join(lines)
```

得到的 `feedback` 是：

```text
The previous response failed validation. Fix these fields:
- author: Field required
- year: Input should be a valid integer, unable to parse string as an integer
- publisher: Field required
```

第 3 步的字段检查现在写在类里，提示词那一侧也能通过 `Book.model_json_schema()` 从同一个类拿到描述。这个方法不接触任何响应文本，直接从类定义生成一个 JSON Schema 字典。针对这个章节的模型，展开排版后是：

```json
{
  "title": "Book",
  "type": "object",
  "description": "One book as the prompt asks the model to return it.",
  "properties": {
    "title": {"title": "Title", "type": "string"},
    "author": {"title": "Author", "type": "string"},
    "year": {"title": "Year", "type": "integer"},
    "publisher": {"title": "Publisher", "type": "string"}
  },
  "required": ["title", "author", "year", "publisher"]
}
```

- 类的 docstring 会成为 `description`
- 字段名、类型和 `required` 列表都从类定义推导出来。

于是，提示词要求什么形状、校验器按什么规则检查，现在指向同一处定义。

## 合法省略字段：看默认值，不看 `Optional`

第 2 节的 schema 里 `required` 列了四个字段，它们到底能不能被省略？

先看一个常见误解。`Optional[X]` 只是类型标注，表示值可以是 `X` 或 `None`，等价于 `Union[X, None]`，Python 3.10+ 也能写成 `X | None`。它只管字段类型，不管字段能不能被省略。

字段能否省略由**默认值**决定。实测 `subtitle: Optional[str]` 与 `note: Optional[str] = None`：

| 输入 | 结果 |
| --- | --- |
| `subtitle=None` | `subtitle=None, note=None` |
| 省略 `subtitle` | `rejected (missing)` |
| 省略 `note` | `subtitle='副标题', note=None` |
| `note=None` | `subtitle='副标题', note=None` |

- `Optional[str]` 没写默认值，所以仍然必填，省略时报 `missing`，消息是 `Field required`
- 只有显式写了 `= None` 的 `note` 才能省略。官方迁移指南把这条标为 v1 到 v2 的破坏性变化：v1 里 `Optional[X]` 曾被当作隐含默认 `None`，v2 改回无默认即必填。

因此，我们可以得到两条实战指南：

1. 要允许省略，就显式给默认值。
2. 只允许省略、不接受 `None` 时，不要加 `Optional`。例如
    -  `note: str = ""` 被省略时取 `''`，传 `None` 报 `string_type` 的错误；
    -  改成 `note: Optional[str] = ""` 后，传 `None` 会被校验放行，字段值变成 `None`。

默认值还分固定值和工厂（factory）。`default` 给的是固定值；`default_factory` 接收一个无参函数，字段省略时才调用它生成默认值，显式传入则不调用。

```python
import datetime
import uuid

from pydantic import BaseModel, Field

class Tags(BaseModel):
    tags: list[str] = Field(default_factory=list)
    ident: str = Field(default_factory=lambda: uuid.uuid4().hex)
    stamp: str = Field(default_factory=lambda: datetime.datetime.now().isoformat())
```

构造两个实例，中间停 0.5 秒，再看字段值和列表的身份：

```python
import time

first = Tags()
time.sleep(0.5)
second = Tags()
print("first :", first.model_dump())
print("second:", second.model_dump())
print("same list:", first.tags is second.tags)

first.tags.append("python")
print("after append:", first.tags, "|", second.tags)

fixed = Tags(tags=["already"], ident="fixed-id")
print("explicit:", fixed.model_dump())
```

输出：

```text
first : {'tags': [], 'ident': '0c4a3682b25d4ee8bb6ff66fb1ca88ad', 'stamp': '2026-12-16T21:02:03.522262'}
second: {'tags': [], 'ident': '51dbcdc5dcd34b47a82c75e31d30fe47', 'stamp': '2026-12-16T21:02:04.036957'}
same list: False
after append: ['python'] | []
explicit: {'tags': ['already'], 'ident': 'fixed-id', 'stamp': '2026-12-16T21:02:04.036957'}
```

> `model_dump()` 把实例的字段按名字展开成一个字典，方便打印、日志或序列化。要反过来把字典或 JSON 字符串变成实例，用的是 `model_validate()` 和 `model_validate_json()`。

- 两个实例拿到的是各自的新列表、新 ID 和新时间：`tags` 不是共享的默认值（`is` 判断为 `False`），改一个不影响另一个，`ident` 和 `stamp` 也不相同。
- 显式传入 `tags` 和 `ident` 时工厂不会被调用，字段就是传入的值。

**工厂适合的场景**：默认值必须在构造时生成，比如空列表、空字典、`uuid4` 新 ID、当前时间。

有默认值或工厂的字段不会出现在 schema 的 `required` 里，这正是第 2 节 `required` 列表的来源。

## 校验器到底会收下什么：默认 lax 模式

schema 里 `year` 明明写的是 `{"title": "Year", "type": "integer"}`，为什么 JSON 里写 `"year": "2016"` 也能通过？

- 因为 pydantic 2.x 默认 `strict=False`，也就是 lax 模式；校验器会为每种目标类型维护一张转换表，先收同类型输入，再查表尝试转换。
- lax 模式会在接收端进行宽松校验，尝试把类型不符合的输入（比如 `"2016" (str)`）转换为目标类型（比如 `2016 (int)`），使得部分类型没有严格匹配的输入也能被接受。

`year: int` 的实测结果：

| 输入 | 结果 |
| --- | --- |
| `'2016'` | `2016` |
| `' 12 '` | `12` |
| `'+12'` | `12` |
| `'1_2'` | `12` |
| `'2016.0'` | `2016` |
| `2016.0` | `2016` |
| `'007'` | `7` |
| `2016.5` | `rejected (int_from_float)` |
| `'2016.5'` | `rejected (int_parsing)` |
| `'2016 年'` | `rejected (int_parsing)` |
| `'二〇一六'` | `rejected (int_parsing)` |
| `True` | `1` |
| `None` | `rejected (int_type)` |
| `[1]` | `rejected (int_type)` |

- 十进制字面量允许首尾空白、`+` 号和下划线分组；
- 浮点数形式的输入，只在“小数部分为零”的情况下，能被接收、转换为 `int` 类型；
- `True` 通过是因为 `bool` 是 `int` 的子类。

再看其他两种经典类型的转换规则

- `bool` 字段接收 `'true'`、`'false'`、`'yes'`、`'no'`、`'on'`、`'off'`、`'1'`、`'0'` 以及整数 `0`、`1`
    - 拒绝 `2` 和 `'2'`，报 `bool_parsing`。
- `str` 字段收 `'x'`、也收 `bytes`（按 UTF-8 解码成 `'bytes'`）。收到 `123` 或 `True` 等，报 `string_type`。
    - 所以“数字被写成字符串”会被宽容，“字符串字段收到数字”不会。

这里要分清两件事：schema 和 lax 管的是不同问题。schema 要求模型写 JSON 数字，校验器却愿意收下 JSON 字符串。实测把
```json
{
    "title": "深度学习", 
    "author": "Ian Goodfellow", 
    "year": "2016",
    "publisher": "MIT Press"
}
```
交给 `Book.model_validate_json`，结果 `year=2016`，没有报错。因此，仅看 schema，推不出某份响应会不会报错。

Lax 模式宽容的代价是静默改值。依旧以 `year: int` 为例，

```python
raw = {
    "title": "深度学习",
    "author": "Ian Goodfellow",
    "publisher": "MIT Press",
}
Book.model_validate({**raw, "year": True})   # year=1
Book.model_validate({**raw, "year": "007"})  # year=7
```

`True` 变成 `1`，`'007'` 变成 `7`，原始写法不留痕迹。两者都通过了类型层，却没有一个是合理年份。

## 更严格的限制：语义层与 `strict`

前文提到，在 lax 模式下，`True` 和 `'007'` 都通过了 `year (int)` 的类型验证，这是我们不希望看到的。那么，打开 strict 模式是不是就安全了？还是得把类型层和语义层分开看。类型层问“这个值能不能转成目标类型”，语义层问“这个值是不是业务上说得通”。

### 语义层

语义层靠字段约束。给 `year` 加上 `Field(ge=1000, le=2100)`：

```python
class BoundedYearBook(BaseModel):
    year: int = Field(ge=1000, le=2100)

for raw in [True, "007", "2016", 2016]:
    try:
        year = BoundedYearBook(year=raw).year
    except ValidationError as error:
        print(f"bounded year={raw!r} -> rejected ({error.errors()[0]['type']})")
    else:
        print(f"bounded year={raw!r} -> {year}")
```

实测结果：

```text
bounded year=True   -> rejected (greater_than_equal)
bounded year='007'  -> rejected (greater_than_equal)
bounded year='2016' -> 2016
bounded year=2016   -> 2016
```

`True` 先被 lax 转成 `1`，`'007'` 先被转成 `7`，然后都因为小于 1000 被 `greater_than_equal` 拦下；合法的 `'2016'` 照样通过。约束检查的是转换之后的值。

### 特殊类型：标识符

标识符字段的需求比较特殊。

- 比如，`id` 之类的字段，往往用 `'007'` 或者 `'978-7'` 来标记；
- 但是，在 lax 模式下，设置 `id (int)`，就会把 `'007' (str)` 转化为 `7 (int)`，反而不是我们希望记录的内容。

更多例子如下

| 声明 | 输入 `'007'` | 输入 `'978-7'` | 输入 `7` |
| --- | --- | --- | --- |
| `id: int` | `7` | `rejected (int_parsing)` | `7` |
| `id: str` | `'007'` | `'978-7'` | `rejected (string_type)` |
| `id: int = Field(strict=True)` | `rejected (int_type)` | `rejected (int_type)` | `7` |

因此，这里有些实操建议

- 带前导零、连字符的标识符应该声明成 `str`：它能原样收下 `'007'` 和 `'978-7'`，而 pydantic 不把整数转成字符串，收到 `7` 会报 `string_type`。
- `id: int = Field(strict=True)` 替代不了 `str`——它只是把静默改值变成拒绝，并没有让 `'007'` 有地方可去。只有值域本来就是纯数字、前导零无意义的标识（比如自增主键）才适合用 strict 模式的 `int`。

### `strict` 模式

strict 一共能在三处打开：

- 模型级 `ConfigDict(strict=True)`
- 字段级 `Field(strict=True)`
- 单次调用 `model_validate(..., strict=True)`

但 strict 只收紧类型校验，不提供语义校验。因此，实操中，建议将 `strict` 与语义层规则结合使用。比如：

```python
year: int = Field(strict=True, ge=1000, le=2100)
```

传入 `'2016'` 报 `int_type` 的错误，传入 `999` 报 `greater_than_equal` 的错误：一个被类型层拦，一个被语义层拦。两层负责自己的问题，又能合作互补，其约束效果比仅用单独一方更严格。

## 多出来的键

比如，模型多返回一个 `isbn` 怎么办？默认配置 `extra="ignore"` 会静默丢弃它。实测：

```python
raw_with_isbn = {
    "title"    : "深度学习",
    "author"   : "Ian Goodfellow",
    "year"     : 2016,
    "publisher": "MIT Press",
    "isbn"     : "978-7",
}
loose = Book.model_validate(raw_with_isbn)

print(repr(loose))
print(loose.model_dump())
print(hasattr(loose, "isbn"))
```

结果：

```text
Book(title='深度学习', author='Ian Goodfellow', year=2016, publisher='MIT Press')
{'title': '深度学习', 'author': 'Ian Goodfellow', 'year': 2016, 'publisher': 'MIT Press'}
False
```

如上，`loose` 中已经没有 `isbn` 字段了。想保留多出来的键得显式改成 `extra="allow"`，再从 `model_extra` 里取。例如：

```python
class LooseBook(BaseModel):
    model_config = ConfigDict(extra="allow")

    title    : str
    author   : str
    year     : int
    publisher: str

kept = LooseBook.model_validate(raw_with_isbn)
print(repr(kept))
print(kept.model_extra)
print(kept.model_dump())
```

结果：

```text
LooseBook(title='深度学习', author='Ian Goodfellow', year=2016, publisher='MIT Press', isbn='978-7')
{'isbn': '978-7'}
{'title': '深度学习', 'author': 'Ian Goodfellow', 'year': 2016, 'publisher': 'MIT Press', 'isbn': '978-7'}
```

- 多出来的 `isbn` 留在 `model_extra` 这个字典里，`model_dump()` 也会把它一并导出
- `kept.isbn` 同样能读到 `'978-7'`，但它不在 `LooseBook.model_fields` 里，也不进入 JSON schema，等于一份没有声明、没有类型校验的额外数据。

把模型改成 `model_config = ConfigDict(extra="forbid")` 后，同一份输入会抛 `ValidationError`，错误定位 `('isbn',)`，类型 `extra_forbidden`。例如

```python
class StrictBook(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title    : str
    author   : str
    year     : int
    publisher: str

try:
    StrictBook.model_validate(raw_with_isbn)
except ValidationError as error:
    item = error.errors()[0]
    print(item["loc"], item["type"])
    print(item["msg"])
```

结果：

```text
('isbn',) extra_forbidden
Extra inputs are not permitted
```

实操建议：只有“字段拼错必须立刻失败”时，`forbid` 才值得打开；否则模型多写一个无害字段就让整份响应失败，未必划算。

## 边界：什么时候不用 Pydantic

所有数据都值得写一个 pydantic 模型吗？不一定。看 `dataclass` 的对照：

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class BookRecord:
    title    : str
    author   : str
    year     : int
    publisher: str
```

数据由代码里的字面量直接构造时，`dataclass` 足够。例如

```python
BookRecord(
    title="Python 编程", 
    author="Mark Lutz", 
    year=2016, 
    publisher="O'Reilly Media"
)
```

假设这里的 `year` 在调用处就能确保是 `int`，不需校验，那么使用 `dataclass` 足够，没必要使用机制相对复杂的 Pydantic 模型。

但是，一旦上述假设不成立，传入了文本类型的数字，问题立刻回来：
- 传入的 `year` 是 `'2016' (str)`，被 `dataclass` 静默收下，得到 `year='2016'`
- 此时，如果进行了代数运算，比如 `+1`，就得到 `TypeError -> can only concatenate str (not "int") to str`。

判断一份数据可不可信，可以问自己四个问题：

1. 这份数据是不是你自己的代码直接写出来的（比如字面量、常量）？
2. 从它产生到你拿到手，是不是全程都在你的代码里传递，没有经过“文本或字节解码成对象”这一步？
3. 改数据结构时，产生它的一方和读取它的一方，是不是在同一次改动里一起改，而且开发期有类型检查器帮你核对？
4. 如果数据填错了（类型不对、缺字段），是不是在写代码或提交的时候就会暴露？

四个问题只要有一个答“不是”，这份数据就按不可信处理。下面三个来源常被当成“内部数据”，其实都过不了这四问：

- **数据库读出**：`row["year"]` 在你眼里是 `int`，但类型检查器看不到数据库的列类型，也看不到行的内容。这一列可能是可空列，拿到的是 `None`；也可能存着早期写入、当时没校验过的 `'2016'`。数据库只保证你存进去什么，不保证读出来就是你要的类型。
- **配置文件**：YAML、TOML 解析出来的类型由文件内容决定。`timeout` 写成 `30` 得到 `int`，写成 `"30s"` 得到 `str`，键名拼错则整个值都不存在。此外，改配置的时候，不用改代码，所以代码的类型检查器和代码评审流程都拦不住这类错误。
- **环境变量**：进程读到的环境变量一律是字符串，`PORT=8080` 交到你手里是 `'8080'`；没设置时就是根本没有这个键（`os.environ["PORT"]` 会报 `KeyError`），默认值要你自己补。拿 `'8080'` 去做算术或拼接，错误要到运行时才冒出来，很难精准定位到 `'8080'` 这个读取时就产生的错误源头。

这些潜在的不可信数据的共同点是：数据越过了你管不到的边界，边界之后类型只是一个约定，没有任何机制替你检查。这类来源——用户输入、外部 API、数据库、配置文件、环境变量、LLM 输出——即使名义上是内部的，也按不可信处理，这时就该上 pydantic。

回到开头那个单点：Pydantic 把“提示词要求什么形状”和“收到后按什么规则校验”收进同一个模型类，并把失败变成结构化错误。但它只做一件事：在原始数据（JSON 字符串或字典）变成对象（用 `BaseModel` 定义的那个类的实例）的那一瞬间，按类里写的规则检查一遍。过了这一瞬间它就不再介入：

- 它不知道数据从哪来，所以不会替你剥 Markdown 围栏；
- 它也不判断这份数据值不值得写一个模型；
- 对象建好之后再改字段，默认也不会重新校验（`book.year = "2016"` 直接生效，除非打开 `validate_assignment=True`）。

这些仍然由你决定和控制。
