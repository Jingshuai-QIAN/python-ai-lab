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
2. [ ] **lax 模式的宽容**：`"123"` 被静默转成 `123`，以及这种宽容在哪个字段上会改变数据含义。
3. [ ] **`Optional[X]` 与字段缺失**：两者不是一回事，看默认值和必填字段各自的表现。
4. [x] **多余的键**：默认忽略，`extra="forbid"` 时报什么错，什么场景才真的需要它。
5. [x] **`ValidationError` 回喂模型**：把错误消息整理成能写回提示词的文本，用于重试。

## 文档回查索引

只读 Models、Fields、JSON Schema 三节，约 30 分钟；其余按关键词回查。

| 要查的问题 | 文档位置 | 关键词 |
| --- | --- | --- |
| 字段约束怎么写 | Models / Fields | `Field`, `gt`, `min_length` |
| 校验错误的结构 | Errors | `ValidationError.errors()` |
| 给模型看的 schema | JSON Schema | `model_json_schema` |
| 直接解析非 JSON 文本 | Models | `model_validate_json` |

## 环境

pydantic 2.x，装在仓库共用的虚拟环境里。依赖统一写在根目录的 `requirements.txt`，重建时：

```bash
python -m pip install -r requirements.txt
```
