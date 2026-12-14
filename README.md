# Python for AI Application Development

[中文](README.zh.md)

A personal learning repository for the Python techniques that AI application development actually requires.

Each topic lives in its own folder: a small runnable `demo.py` and a written conclusion in `notes.md`.

## Learning checklist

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
