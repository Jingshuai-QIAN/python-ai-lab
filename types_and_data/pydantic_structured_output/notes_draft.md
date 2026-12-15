# Pydantic：把模型输出变成可靠对象

> 骨架起草中。占位段落先留空，跑通 `demo.py` 后再回填，只写自己得出的结论。

## 核心作用

LLM 返回的永远是一段字符串，Pydantic 负责把它变成程序里可寻址、可校验、可替换的对象。

## 不写会怎样

不用 pydantic、也不上其他数据模型时，一次 LLM 响应要经过四步，每一步都得手写（见 `demo/parse_manually.py`）：

- **剥 Markdown 围栏**：模型习惯先把 JSON 包进代码围栏，再补一句“以上信息摘自原书封面”，`json.loads` 拿到整段文本直接报 `JSONDecodeError`，所以要先找出围栏的起止位置自己切片。
- **解码成 `dict`**：`json.loads` 只保证文本是合法 JSON。模型写成 `"year": "2016"`，解出来就是 `str`，没有东西替你转成 `int`。
- **逐字段检查**：必填、类型、取值范围全要手写。这份 “schema” 只活在代码里，和提示词里对模型提的要求没有任何同步机制。`REQUIRED_FIELDS` 那四个名字就是从提示词里抄过来的转录件，仓库里没有任何东西能证明它还是当前契约：提示词新加一个字段，代码不知情；代码删掉一个字段，模型照旧返回。
- **拼错误文本**：只有自己先收集所有问题再抛，调用方才能一次拿到多条；随手 `raise` 则第一条错误就中断，消息里只有键名。

最隐蔽的代价是“漏检不报错”：多余的键（如 `isbn`）静默通过，没人拦；`raw["year"] + 1` 要到几百行之外才抛 `TypeError`，栈指向算术，而不是那份响应。

- 具体的报错或 bug：`KeyError: 'author'`；`TypeError: can only concatenate str (not "int") to str`；围栏未剥干净时的 `json.JSONDecodeError`。
- 触发条件：模型加解释或围栏、字段名漂移、数字被写成字符串、某个字段缺失。
- 是在哪一步漏掉的：`json.loads` 之后的 dict 边界。JSON 只保证结构和值类型，不保证字段契约。

## 什么时候不该用 Pydantic

- `dataclass` 就够的边界：数据来自内部可信来源、不需要运行时校验时，多写一层模型是纯成本。对照见 `demo/internal_dataclass.py`：`Book` 由代码里的字面量直接构造，不经校验就能做算术；而同一形状经 `json.loads` 解码后 `year` 是 `"2016"`，dataclass 静默收下，错误延迟到算术处才暴露。
    - “可信”的判断标准：来源是你自己控制的代码（同仓库、同进程构造）；不跨序列化边界（没有“文本、字节 → 对象”的解码）；生产方和消费方在同一次改动里演进，由类型检查器在开发期把关；违反契约会在编写或提交时暴露。任一条不满足（用户输入、外部 API、数据库读出、配置文件、环境变量、LLM 输出），即使名义上是内部数据也按不可信处理，这时该上 Pydantic。
- 其他替代方案，以及为什么这个场景选了 `pydantic`：

## Demo 里要看见的机制

1. [x] **两版对照**：`json.loads` 加字典取值 vs `BaseModel`，同一份输入，报错位置和报错信息不同。
2. [x] **lax 模式的宽容**：`"123"` 被静默转成 `123`，以及这种宽容在哪个字段上会改变数据含义（结论见下文“lax 模式”一节）。
3. [x] **`Optional[X]` 与字段缺失**：两者不是一回事，看默认值和必填字段各自的表现。
4. [x] **多余的键**：默认忽略，`extra="forbid"` 时报什么错，什么场景才真的需要它。
5. [x] **`ValidationError` 回喂模型**：把错误消息整理成能写回提示词的文本，用于重试。

## lax 模式：默认的宽容校验

pydantic 2.x 默认 `strict=False`，即 lax 模式。校验器为每种目标类型维护一张转换表，先收同类型输入，再查表尝试转换，表里没有的照样抛 `ValidationError`。规则只保证算出来的值对，不保留原始写法（`"007"` 和 `" 7 "` 都只剩 `7`）。要注意 schema 和 lax 管的是两回事：`model_json_schema()` 给 `year` 写的是 `"type": "integer"`，那是要求模型写 JSON 数字；校验时 `"2016"` 这种 JSON 字符串同样通过。模型被要求写什么，和校验器愿意收什么并不一致，所以看 schema 不能推断某份响应会不会报错。

`year: int` 的实测结果（pydantic 2.14.4）：

| 输入 | 结果 | 规则 |
| --- | --- | --- |
| `"2016"` | `2016` | 十进制字面量，允许首尾空白、`+` 号、下划线分组，`" 12 "`、`"+12"`、`"1_2"` 都通过 |
| `"2016.0"`、`2016.0` | `2016` | 只接受小数部分为零的写法 |
| `2016.5`、`"2016.5"` | 报错 | 需要截断，不接收 |
| `"2016 年"`、`"二〇一六"` | 报错 | 不是纯数字 |
| `True` | `1` | bool 是 int 的子类，直接通过 |
| `None`、`[1]` | 报错 | 转换表里没有对应项 |

转换表按类型各写一份。`bool` 字段接收 `"true"`、`"false"`、`"yes"`、`"no"`、`"on"`、`"off"`、`"1"`、`"0"` 和整数 `0`、`1`，但拒绝 `2` 和 `"2"`。`str` 字段只接收 `str` 和 `bytes`，`123`、`True` 都报错。所以“数字被写成字符串”被宽容，“字符串字段收到数字”不会。

`str` 转换表里 `b"bytes"` 这个输入的前缀 `b` 是字节串字面量标记，表示类型是 `bytes` 而不是 `str`：它保存原始字节（字面量只能写 ASCII 字符），`len(b"bytes")` 是 5，取下标得到整数 `98`（`b` 的 ASCII 码），`repr` 出来同样带 `b` 前缀。要验证的是 `bytes → str` 这条转换：pydantic 按 UTF-8 解码，字段值变成 `'bytes'`、类型变成 `str`，证明传进去的不是字符串也照样被收下。注意区分几种前缀：`b"x"` 是 `bytes`，`r"x"` 只是关闭转义、类型仍是 `str`（可组合成 `rb"x"`），`f"x"` 是格式化字符串且不能与 `b` 同用。

关闭方式有三档：模型级 `ConfigDict(strict=True)`、字段级 `Field(strict=True)`、单次调用 `model_validate(..., strict=True)`；strict 下 `"2016"` 报 `int_type`。

`Book` 里 `title`、`author`、`publisher` 是 `str`，收到数字或布尔值就报错；唯一会被静默转换的是 `year: int`。后两种写法都是隐患：输入本身就不是合理年份，lax 只按 `int` 的可转换性放行，转换出来的 `1` 和 `7` 它不管语义。

```python
from pydantic import BaseModel

class Book(BaseModel):
    year: int

Book(year="2016")   # year=2016，想要的宽容
Book(year=True)     # year=1，通过，但不是合理年份
Book(year="007")    # year=7，前导零丢失，也不是合理年份
```

类型层和语义层必须分开看。

- lax 只解决类型层（宽容地接受多种写法），语义层要靠字段约束：`Field(ge=1000, le=2100)` 实测能拦下 `True` 和 `"007"`（报 `greater_than_equal`），`"2016"` 照样通过。
- 标识符字段则是另一类问题：`id: int`、`isbn: int` 的 `"007"` 会被压成 `7`，和原始响应不再一一对应且不留痕迹。这类字段应声明成 `str`：它能原样收下 `"007"` 和 `"978-7"`，而 pydantic 不把整数转成字符串，收到 `7` 会报 `string_type`。
    - `Field(strict=True)` 不能替代 `str`：实测 `int = Field(strict=True)` 收到 `"007"` 报 `int_type`，它只是把静默改值变成拒绝，并没有让 `"007"` 有地方可去。
    - 只有值域本来就是纯数字、前导零无意义的标识（如自增主键）才适合用 strict 模式的 `int`。开启 strict 只收紧类型层，不提供语义校验；`year` 收到 `"2016"` 会报 `int_type`，语义仍得靠 `Field` 约束。

## `Optional[X]` 与字段缺失

`Optional[X]` 是 `typing` 的类型标注，只表达“值可以是 `X` 或 `None`”，等价于 `Union[X, None]`，Python 3.10+ 可简写为 `X | None`。它管的是类型层，不管字段能不能从输入里整个省略。

字段能否省略由默认值决定，Pydantic 2.14.4 实测：

| 声明 | 不传 | 传 `None` |
| --- | --- | --- |
| `subtitle: Optional[str]` | 报错 `missing`（`Field required`） | 通过，值为 `None` |
| `note: Optional[str] = None` | 通过，取默认值 `None` | 通过 |

Pydantic v1 曾让 `Optional[X]` 隐含默认 `None`，v2 改回无默认值即必填，两者最容易混成同一个概念。推论有两条：要允许省略就显式写 `= None`；只想允许省略、并不想接受 `None` 的值（如默认空串的 `note: str = ""`）就不要加 `Optional`，否则传 `None` 会被校验放行，字段值变成 `None`。

## 文档回查索引

只读 Models、Fields、JSON Schema 三节，约 30 分钟；其余按关键词回查。

| 要查的问题 | 文档位置 | 关键词 |
| --- | --- | --- |
| 字段约束怎么写 | Models / Fields | `Field`, `gt`, `min_length` |
| 校验错误的结构 | Errors | `ValidationError.errors()` |
| 给模型看的 schema | JSON Schema | `model_json_schema` |
| 直接解析 JSON 文本并校验 | Models | `model_validate_json` |

### `Field`

给单个字段加约束、默认值等配置：`strict=True` 只对该字段关闭 lax 转换，`default` 给固定默认值，`default_factory` 给省略时调用的无参函数，两者都让字段可以省略。用法是把它写在字段类型后面、充当默认值。

最常用的限定取值参数：

| 参数名 | 含义 |
| --- | --- |
| `gt` | 严格大于，`>` |
| `ge` | 大于等于，`>=` |
| `lt` | 严格小于，`<` |
| `le` | 小于等于，`<=` |
| `multiple_of` | 必须是该数的整数倍 |
| `min_length` | 字符串、列表、字典的最小长度 |
| `max_length` | 字符串、列表、字典的最大长度 |
| `pattern` | 字符串必须匹配该正则 |

```python
from pydantic import BaseModel, Field

class Book(BaseModel):
    year    : int       = Field(ge=1000, le=2100)      # 1000 <= year <= 2100，含边界
    edition : int       = Field(strict=True)           # 只对该字段关闭 lax 转换
    copies  : int       = Field(multiple_of=10)        # 必须是 10 的整数倍
    isbn    : str       = Field(pattern=r"^\d{13}$")   # 13 位数字
    subtitle: str       = Field(default="")            # 省略该字段时取空串 ""
    tags    : list[str] = Field(default_factory=list)  # 省略时调用 list() 新建空列表
```

### `default_factory`

`default` 给的是固定值；`default_factory` 接收的是无参函数本身，字段省略时才调用它生成默认值，显式传入则不调用。

```python
Book(year=2016, edition=2)              # 省略 tags -> 调用 list() -> []
Book(year=2016, edition=2, tags=["a"])  # 显式传入 -> 直接用 ["a"]
```

- 用于默认值必须在构造时生成、写不成常量的场景：`list`、`dict` 生成空容器，`uuid4` 生成新 ID，`lambda: datetime.now().isoformat()` 生成当前时间。
- 空容器习惯写 `default_factory=list`，而不是 `default=[]`：语义上明确是“每次新建”。pydantic 2.14.4 实测会为每个实例复制 `default=[]`（`a.tags is b.tags` 为 `False`），不存在多实例共享同一列表的问题，工厂的作用在于表达动态默认值。
- 语法：传函数本身，写 `list` 不带括号；工厂必须能不带参数调用；`default` 与 `default_factory` 不能同时写，实测抛 `TypeError: cannot specify both default and default_factory`。

### `ValidationError.errors()`

把校验错误变成要求模型改正的提示文本。

- 参数 `error`：为一次模型响应抛出的校验错误。
- 返回：一条一次性列出所有未通过字段的消息，适合在重试前追加到对话里。

示例：校验 `{"title": "深度学习", "year": "2016 年"}` 会抛出 `error`，即一个 `ValidationError`，它的 `str()` 是多行报告 `3 validation errors for Book ...`。

`error.errors()` 把那份报告变成一个字典列表，每个未通过的字段一个：

```python
[
    {
        "type": "missing",
        "loc": ("author",),
        "msg": "Field required",
        "input": {"title": "深度学习", "year": "2016 年"},
        "url": "https://errors.pydantic.dev/2.14/v/missing",
    },
    {
        "type": "int_parsing",
        "loc": ("year",),
        "msg": "Input should be a valid integer, ...",
        "input": "2016 年",
        "url": "https://errors.pydantic.dev/2.14/v/int_parsing",
    },
    ...
]
```

`item` 是那个列表中的一个字典：

- `item["loc"]` 是指向字段的元组路径，这里为 `("author",)`，遇到非法 JSON 这类响应体级别的错误时为空；
- `item["msg"]` 是要写进提示词的失败原因；
- `item["type"]` 是那类失败的短代码。

pydantic 一次性收集所有问题并返回结构化的错误，没有任何消息是手工拼出来的。

### `model_json_schema`

打印 pydantic 从模型生成的 JSON schema。

`model_json_schema` 从类定义本身推导出 schema，不涉及任何响应文本。返回的字典描述每个字段及其类型、哪些字段必填，并把类的 docstring 作为 `description`。这就是提示词交给模型、用来规定响应必须具有的确切形状的对象。

- 输入：`Book` 模型类，它有四个没有默认值的字段。
- 输出：一个 JSON Schema 形式的普通字典，例如：

```json
{
    "title": "Book",
    "type": "object",
    "description": "One book as the prompt asks the model to return it. ...",
    "properties": {
        "title": {"title": "Title", "type": "string"},
        "author": {"title": "Author", "type": "string"},
        "year": {"title": "Year", "type": "integer"},
        "publisher": {"title": "Publisher", "type": "string"},
    },
    "required": ["title", "author", "year", "publisher"],
}
```

### `model_validate_json`

展示 pydantic 拒绝原样到达的带围栏响应。

`model_validate_json` 是这个模块依赖的唯一入口：它接收一个 JSON 字符串，并在这一次调用里解析它、把结果按模型校验，JSON 格式非法和字段值不对都会抛出 `ValidationError`。

pydantic 不剥 Markdown 围栏。这里的失败是边界上的一次响应体级错误，这就是围栏必须先剥掉的原因。

文档（Models / Validating data、JSON / Json Parsing）同样只写“按 JSON 字符串或 `bytes` 校验”，不接受非 JSON 文本。实测（本环境 pydantic 2.8.2）：带围栏的 JSON、Python 字面量的单引号字典、纯文字、合法 JSON 后多出的尾随字符都报 `json_invalid`，只有严格合法的 JSON 文本通过。

`model_validate` 校验你手里已有的 Python 值，比如代码里构造的字典（这里是 `raw_with_isbn`）；它不做 JSON 解析。相比之下，`model_validate_json` 接收 JSON 字符串、解析它，并在一次调用里校验结果。两者都返回模型实例，数据不符合模型时抛出 `ValidationError`。

- 输入：`{"title": "深度学习", "author": "Ian Goodfellow", "year": 2016, "publisher": "MIT Press", "isbn": "978-7"}`
- 输出：`Book(title='深度学习', author='Ian Goodfellow', year=2016, publisher='MIT Press')`，`isbn` 被丢弃；`StrictBook` 则抛出指名 `isbn` 的 `ValidationError`。

## 环境

pydantic 2.x，装在仓库共用的虚拟环境里。依赖统一写在根目录的 `requirements.txt`，重建时：

```bash
python -m pip install -r requirements.txt
```
