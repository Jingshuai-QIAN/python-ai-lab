# LinkedIn 帖子草稿：Pydantic 的 lax 模式

来源文章：[notes.zh.md](../notes.zh.md) / [notes.md](../notes.md)，实测基于 pydantic 2.14.4。本目录只存草稿与配图，不参与学习主题的 README 清单。

```text
linkedin_post/
├── draft.md                 # 本文件：选题、帖子正文、配图方案、评论区第一条
├── post_en.txt              # 可直接复制的英文帖子正文
├── post_zh.txt              # 可直接复制的中文帖子正文
├── make_images.py           # 用 Pillow 重新生成两张配图
└── images/
    ├── evidence_cards.png   # 1080x1350 实测结果对比图
    └── two_layers.png       # 1080x1350 类型层与语义层示意图
```

## 选题与切入角度

- **一个知识点**：默认 lax 校验下，`year: int` 不只接受 `"2016"`，还会把 `True` 静默转成 `1`、把 `"007"` 转成 `7`；要拦住这两类问题，需要 `strict=True` 收紧类型层、`Field(ge=1000, le=2100)` 补齐语义层。
- **为什么选它**：一句话就能讲清，反直觉（JSON Schema 写着 integer，校验器却放行字符串），并且正好落在“LLM 返回结构化数据”这个实际场景上。帖子本身给出结论和错误码，文章与可运行代码只提供深度。
- **目标读者**：用 Python 接 LLM 输出的开发者。准备中英文两个版本，选一版发布即可；中文版面向中文技术人脉，英文版面向国际同行。
- **帖子结构**：反直觉开场 -> 默认 lax 的实测 -> 加语义层与 strict 后的区分 -> 两层合用的写法 -> 以具体问题收尾，并说明代码在评论区第一条。
- **互动设计**：结尾问读者给模型输出的数字字段加过什么约束，任何有校验经验的人都能回答；发布后的第一个小时留在评论区，优先回复能补充约束或纠正细节的评论。

## 帖子正文

### 中文版

可直接复制 `post_zh.txt`，以下为同一内容：

把 {"year": true} 交给 Pydantic 的 int 字段，它安静地收下了，值变成 1。

这是 Pydantic 2.x 默认的 lax 模式在转换。`year: int` 能接受 `"2016"`，也会把 `True` 转成 `1`、`"007"` 转成 `7`，原始写法不留痕迹。JSON Schema 写着 integer，校验器照样放行字符串。

打开 `strict=True` 只是收紧类型层：`"2016"` 现在报 `int_type`，但年份合不合理它不管。再加上语义层的 `Field(ge=1000, le=2100)`，`True` 和 `"007"` 转换后被 `greater_than_equal` 拦下，`"2016"` 照常通过。

两层合起来写进字段：`year: int = Field(strict=True, ge=1000, le=2100)`。类型错误归类型层，离谱的值归语义层。让 LLM 返回 JSON 时，schema 只是对模型的要求，校验规则还得自己写进字段。

你给模型的数字字段加过哪些约束？完整笔记和可运行代码（pydantic 2.14.4 实测）放在评论区第一条。

#Pydantic #Python #LLM #StructuredOutput

### 英文版

可直接复制 `post_en.txt`，以下为同一内容：

Pass {"year": true} to a Pydantic int field, and the validator quietly accepts it as 1.

That is Pydantic 2.x validating in lax mode by default. A `year: int` field also accepts `"2016"`, turns `"007"` into `7`, and keeps no trace of the original spelling. The JSON Schema says integer; the validator lets the string through anyway.

Turning on `strict=True` tightens only the type layer: `"2016"` now fails with `int_type`, but nothing checks whether a year makes sense. Add the semantic layer, `Field(ge=1000, le=2100)`, and `True` and `"007"` are converted to 1 and 7, then rejected with `greater_than_equal`; `"2016"` still passes.

Put both layers on the field: `year: int = Field(strict=True, ge=1000, le=2100)`. Type errors belong to the type layer; implausible values to the semantic layer. When a model returns JSON, the schema is only a request; the rules I validate against still belong in the field definition.

Which constraints do you add to numeric fields that come from a model? Full notes and runnable code, measured on pydantic 2.14.4, are in the first comment.

#Pydantic #Python #LLM #StructuredOutput

## 配图方案

配图全部取自 `demo/lax_validation.py` 的实测输出，由 `make_images.py` 重新生成；两张都是 1080x1350（4:5 竖图），朋友圈里单张就能看清，轮播时按“证据 -> 原理”的顺序读。统一用浅色纸张底和等宽字体，没有表情符号或装饰图标。

### 图 1：实测结果对比（首图，建议必带）

文件：`images/evidence_cards.png`

- **画面**：三张卡片从上到下对比 `year: int` 的三种声明。每张卡片列出同一组输入的实测结果：默认 lax 模式下 `'2016' -> 2016`、`'007' -> 7`、`True -> 1`，静默转换的值用琥珀色标出；加 `Field(ge=1000, le=2100)` 后 `'007'` 和 `True` 被 `greater_than_equal` 拦下；两层都加后 `'2016'` 报 `int_type`，`2016` 正常通过。底部一句点题：JSON Schema 写着 integer，lax 模式仍然放行字符串。
- **作用**：把帖子里的证据做成一张图，读者不点链接、不看正文也能一眼看到 `True -> 1` 这个反直觉结果；绿色表示通过、琥珀色表示静默改值、红色表示拒绝，颜色本身就是图例。
- **英文 alt text**：Three stacked cards comparing a Pydantic year: int field under three declarations: default lax mode accepts '2016' as 2016, '007' as 7, and True as 1; Field(ge=1000, le=2100) rejects '007' and True with greater_than_equal while '2016' passes; adding strict=True rejects '2016' with int_type and accepts 2016.
- **中文 alt text**：三张卡片对比 Pydantic 中 year: int 在三种声明下的实测结果：默认 lax 模式接受 '2016' 为 2016、'007' 为 7、True 为 1；加 Field(ge=1000, le=2100) 后 '007' 和 True 被 greater_than_equal 拒绝，'2016' 通过；再加 strict=True 后 '2016' 报 int_type，2016 通过。

### 图 2：类型层与语义层（第二张，可选）

文件：`images/two_layers.png`

- **画面**：纵向流程。类型层 `Field(strict=True)` 问“能不能转成 int”，示例 `'2016'` 报 `int_type`；语义层 `Field(ge=1000, le=2100)` 问“年份是否合理”，示例 `999` 报 `greater_than_equal`；两层合用时 `2016` 通过。不同层用蓝色和琥珀色侧边条区分。
- **作用**：图 1 给现象，图 2 给心智模型；讲清 `strict` 和范围约束各管一类错误，避免读者以为打开 strict 就万事大吉。单独发或跟着图 1 做两图轮播都成立。
- **英文 alt text**：Vertical diagram: a type layer Field(strict=True) asks whether the value can be converted to an int and rejects '2016' with int_type; a semantic layer Field(ge=1000, le=2100) asks whether the value is a plausible year and rejects 999 with greater_than_equal; both layers together accept 2016.
- **中文 alt text**：纵向流程图：类型层 Field(strict=True) 判断值能否转成 int，'2016' 报 int_type；语义层 Field(ge=1000, le=2100) 判断年份是否合理，999 报 greater_than_equal；两层合用时 2016 通过。

### 其他可选形式

- **录屏**：后续可以录 20 秒运行 `python demo/lax_validation.py` 的终端画面，让表格逐行滚出来；这次先用一张静态图，信息密度更高。
- **不要做的事**：不要把整篇笔记做成文档轮播；这个知识点两张图就能讲完，超过两张读者会划走。

## 评论区第一条

帖子正文说“放在评论区第一条”，发布后立刻自己评论并置顶这一条：

中文版：

```text
完整笔记：https://github.com/Jingshuai-QIAN/python-ai-lab/blob/main/types_and_data/pydantic_structured_output/notes.zh.md
可运行示例：https://github.com/Jingshuai-QIAN/python-ai-lab/blob/main/types_and_data/pydantic_structured_output/demo/lax_validation.py
```

英文版：

```text
Full notes: https://github.com/Jingshuai-QIAN/python-ai-lab/blob/main/types_and_data/pydantic_structured_output/notes.md
Runnable example: https://github.com/Jingshuai-QIAN/python-ai-lab/blob/main/types_and_data/pydantic_structured_output/demo/lax_validation.py
```

中文版链接中文笔记，英文版链接英文笔记，避免读者多跳一次。

## 话题标签

`#Pydantic #Python #LLM #StructuredOutput`

覆盖一个宽泛标签（`#Python`）、一个库标签（`#Pydantic`）、一个领域标签（`#LLM`）和一个具体主题标签（`#StructuredOutput`），正好四个。

## 发布前检查

- 正文已通过 `check_linkedin_post.py`：`post_zh.txt` 和 `post_en.txt` 均为 0 issue、0 warning（首段长度、段落数、字数都在建议范围内）。
- 所有数值、错误类型和错误消息都与 [notes.md](../notes.md) 及 `demo/lax_validation.py` 的实测输出一致。
- 发布时在 LinkedIn 编辑器中选一张图片版本，按帖子语言粘贴对应的 alt text；图片和正文一起发，链接留在第一条评论。
- 两个语言版本不要同一天各发一条：先发一版，隔几天再用同一个知识点发另一版，或留到以后换角度再写。
