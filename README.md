# Python for AI Application Development

[中文](README.zh.md)

A personal learning repository for the Python techniques that AI application development actually requires.

## How this repository works

The starting point is existing Python knowledge: functions, classes, and modules are already covered, so there is no need to walk through a linear tutorial again. Instead, learning is triggered by real work.

Three mechanisms keep that from turning into scattered notes.

1. **Topic folder on demand**: when a piece of code is hard to understand, create one folder for it and write a minimal runnable example plus a short conclusion.
2. **Backlog queue**: do not stop the main task to research. Record one line here, and batch the queue into a focused topic once several related items accumulate.
3. **Minimum checklist**: the required skills that rarely appear in early code. The checklist shows what has not been touched yet, so gaps become visible.

## Backlog queue

Add one row when something unfamiliar shows up. Clear a row when it becomes a topic folder.

| Seen in | Topic | Status |
| --- | --- | --- |
| | | |

## Minimum checklist

Tick a box when the topic has a working example and a written conclusion, not when the documentation has been read.

### Types and data

- [ ] `typing`: `Protocol`, `TypedDict`, `Literal`, `Generic`
- [ ] `dataclass` and `field` defaults, especially mutable defaults
- [ ] `pydantic` v2 models for structured LLM or API output

### Concurrency and async

- [ ] `async` / `await` basics and what actually blocks the event loop
- [ ] `asyncio` task management: `gather`, `TaskGroup`, timeouts, cancellation
- [ ] Calling synchronous libraries from async code without blocking

### Language mechanisms

- [ ] Generators and iterators, including streaming over large results
- [ ] Context managers, both `with` classes and `contextlib`
- [ ] Decorators, including decorators that take arguments
- [ ] `functools` and `itertools` for small, readable transformations

### Engineering

- [ ] Virtual environments and `pyproject.toml`, with `uv` or `venv`
- [ ] `logging` configuration instead of `print` for diagnostics
- [ ] `pytest`, fixtures, and mocking external services
- [ ] Exceptions, retries, and timeouts as a deliberate design

### AI application specific

- [ ] `httpx` for sync and async HTTP clients
- [ ] Server-sent events and streaming response parsing
- [ ] Token counting and chunking
- [ ] `numpy` basics for embeddings and similarity
- [ ] Jupyter for exploratory work

## Directory conventions

```text
python/
├── README.md                          # This file: queue, checklist, topic list
├── README.zh.md                       # Chinese version
├── AGENTS.md                          # Rules for agents working in this repository
├── async_gather_vs_taskgroup/
│   ├── demo.py                        # Minimal runnable comparison
│   └── notes.md                       # Conclusion, pitfalls, references
├── typing_protocol/
│   ├── demo.py
│   ├── notes.md
│   └── requirements.txt               # Only when a third-party package is essential
└── ...
```

Folder names use descriptive `snake_case` keywords rather than numeric prefixes. The order of study depends on what work happens to require, so numbering would claim a prerequisite chain that does not exist. Keywords also keep folders findable with `rg`.

### What a topic folder contains

- `demo.py`: the smallest program that demonstrates the technique and shows the contrast that made it confusing. It runs with `python demo.py` from inside the folder, with no arguments and no setup.
- `notes.md`: the written conclusion. It must answer what problem the technique solves, when to use it, when to avoid it, which pitfalls appeared, and one takeaway sentence. Copying documentation is not the goal.
- `requirements.txt`: optional, only when the topic genuinely needs an external package. The install command belongs in `notes.md`.
- `.venv/`: optional, per topic, when dependencies conflict between topics. Never committed.

Keep third-party dependencies out of examples unless the technique is about that dependency. A standard-library version makes the mechanism visible and stays readable years later.

### notes.md template

```markdown
# <Topic>

## Question
What was confusing, with the snippet or situation that raised it.

## Conclusion
The short answer, in a few sentences.

## Demo
What `demo.py` shows and the command to run it.

## Pitfalls
What looks correct but is not.

## When not to use this
The alternative that fits better, and why.

## References
Official documentation links, with the section that mattered.
```

### Habits to apply in every demo

The real difficulty of AI application development is rarely syntax. Treat these as defaults rather than separate study topics: handle failures explicitly, log instead of printing, set timeouts on every network call, keep dependencies isolated, and give each example one assert or small check that proves it still works.
