# Python for AI Application Development（AI 应用开发 Python 学习库）

[English](README.md)

一个个人学习仓库，专门记录 AI 应用开发真正会用到的 Python 技术点。

每个专题放在对应分区下的独立文件夹里：一个可直接运行的最小示例 `demo.py`，一份写下的结论 `notes.md`，中文译文放在同目录的 `notes.zh.md`。所有专题共用一个虚拟环境，需要的第三方库统一声明在根目录的 `requirements.txt`，不在各文件夹里重复。

## 目录结构

分区文件夹与下方学习清单的分区标题对应，分区内的每个文件夹对应清单里的一项：

```text
python/
├── README.md                               # 英文学习清单
├── README.zh.md                            # 中文学习清单，条目与英文版一一对应
├── requirements.txt                        # 所有专题共用的依赖，装一次就够
├── types_and_data/                         # 分区文件夹，名称取自清单的分区标题
│   ├── pydantic_structured_output/         # 一个清单项对应一个专题文件夹
│   │   ├── demo/                           # 该专题的脚本，一个文件讲一件事
│   │   │   ├── internal_dataclass.py       # 可信来源下 dataclass 就够
│   │   │   ├── lax_validation.py           # 默认 lax 模式：转换表、语义边界与 strict 开关
│   │   │   ├── optional_fields.py          # Optional[X] 与有默认值的字段是两件事
│   │   │   ├── parse_manually.py           # 不用 pydantic 处理同一份响应
│   │   │   ├── parse_with_pydantic.py      # 用 BaseModel 处理同一份响应
│   │   │   └── sample_responses.py         # 模型实际返回的样子
│   │   ├── demo.py                         # 唯一入口，依次运行上面的脚本
│   │   ├── notes.md                        # 写下的结论，英文版
│   │   └── notes.zh.md                     # 同一份结论的中文版
│   └── typeddict_annotated_state/          # 同样布局，TypedDict 与 Annotated 专题
│       ├── demo/                           # 该专题的脚本，一个文件讲一件事
│       │   ├── metadata_check.py           # metadata_is_transparent.py 的输入：带元数据的参数
│       │   ├── metadata_is_transparent.py  # Annotated 的元数据既不改变检查视角，也不改变运行时类型
│       │   ├── no_runtime_validation.py    # TypedDict 运行时就是普通 dict，不做任何校验
│       │   ├── optional_keys.py            # 可选键与合并声明，检查器视角与运行时视角
│       │   ├── optional_keys_check.py      # optional_keys.py 的输入：total=False、Required、NotRequired 与继承合并
│       │   ├── typo_comparison.py          # 用 mypy 分别检查普通 dict 与 TypedDict 写法的同一份状态
│       │   ├── typo_plain_dict.py          # 同一份状态不加声明：检查器保持沉默
│       │   └── typo_typeddict.py           # 同一份状态加上声明：检查器标出每处拼写错误
│       ├── demo.py                         # 唯一入口，依次运行上面的脚本
│       ├── notes.md                        # 写下的结论，英文版
│       └── notes.zh.md                     # 同一份结论的中文版
└── concurrency_and_async/                  # 异步相关清单项的分区文件夹
    └── async_await_basics/                 # 一个清单项对应一个专题文件夹
        ├── demo/                           # 该专题的脚本，一个文件讲一件事
        │   └── compare_calls.py            # 在函数体内打印，看出调用何时真正开始
        ├── images/                         # 笔记引用的图片
        │   └── control_handoff.png         # 控制权在调用方与协程之间转移的时序图
        ├── demo.py                         # 唯一入口，运行上面的脚本
        ├── make_images.py                  # 生成 images/ 里的图
        ├── notes.md                        # 写下的结论，英文版
        └── notes.zh.md                     # 同一份结论的中文版
```

不入 Git 的文件不在树中列出：虚拟环境、缓存、`tmp/`，以及 `.gitignore` 里列出的私人工作笔记。

## 学习清单

勾选的标准是有可运行的示例和写下的结论，而不是"读过文档"。

### 类型与数据

- [x] `pydantic` v2，用于结构化 LLM 或 API 输出，包括校验模型生成的内容
- [x] `TypedDict` 与 `Annotated`，LangGraph 状态与工具 schema 期待的形状
- [ ] `Literal` 与 `Protocol`：限定取值，以及不继承也能匹配接口
- [ ] `dataclass` 与 `field` 默认值：可变默认值陷阱与 `default_factory`

### 并发与异步

- [ ] `async` / `await` 基础，以及什么操作会真正阻塞事件循环
- [ ] `asyncio` 任务管理：`gather`、`TaskGroup`、超时、取消
- [ ] 在异步代码里调用同步库而不阻塞

### 语言机制

- [ ] 生成器与迭代器，包括对大数据量结果的流式处理
- [ ] 上下文管理器，`with` 类写法与 `contextlib`
- [ ] 装饰器，包括带参数的装饰器
- [ ] `functools` 与 `itertools`，用于小而清晰的变换

### 工程化

- [ ] 虚拟环境与 `pyproject.toml`，用 `uv` 或 `venv`
- [ ] 用 `logging` 而不是 `print` 做诊断
- [ ] `pytest`、fixture，以及模拟外部服务
- [ ] 把异常、重试、超时当作有意的设计

### AI 应用相关

- [ ] `httpx`，同步与异步 HTTP 客户端
- [ ] Server-sent events 与流式响应解析
- [ ] token 计数与切分
- [ ] `numpy` 基础，用于向量与相似度
- [ ] Jupyter，用于探索式分析
