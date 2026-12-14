# Python for AI Application Development（AI 应用开发 Python 学习库）

[English](README.md)

一个个人学习仓库，专门记录 AI 应用开发真正会用到的 Python 技术点。

每个专题放在独立文件夹里：一个可直接运行的最小示例 `demo.py`，一份写下的结论 `notes.md`。

## 学习清单

勾选的标准是有可运行的示例和写下的结论，而不是"读过文档"。

### 类型与数据

- [ ] `typing`：`Protocol`、`TypedDict`、`Literal`、`Generic`
- [ ] `dataclass` 与 `field` 默认值，尤其是可变默认值
- [ ] `pydantic` v2，用于结构化 LLM 或 API 输出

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
