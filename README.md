# Python for AI Application Development

[中文](README.zh.md)

A personal learning repository for the Python techniques that AI application development actually requires.

Each topic lives in its own folder under its section: a small runnable `demo.py` and a written conclusion in `notes.md`, with a Chinese translation in `notes.zh.md` where one exists. Every topic runs in one shared environment, and the packages they need are declared once in the root `requirements.txt`, not per folder.

## Repository structure

A section folder mirrors a heading in the checklist below, and each folder inside it covers one checklist entry:

```text
python/
├── README.md                               # learning checklist, English
├── README.zh.md                            # the same checklist in Chinese, entry for entry
├── requirements.txt                        # dependencies shared by every topic, installed once
├── types_and_data/                         # section folder, named after a checklist heading
│   ├── pydantic_structured_output/         # one topic folder per checklist entry
│   │   ├── demo/                           # the scripts the topic runs, one idea per file
│   │   │   ├── internal_dataclass.py       # trusted-source case where a dataclass is enough
│   │   │   ├── lax_validation.py           # default lax mode: conversions, limits, strict switches
│   │   │   ├── optional_fields.py          # Optional[X] versus a field with a default
│   │   │   ├── parse_manually.py           # the same response handled without pydantic
│   │   │   ├── parse_with_pydantic.py      # the same response handled with a BaseModel
│   │   │   └── sample_responses.py         # what the model actually returns
│   │   ├── demo.py                         # single entry point, runs every script above
│   │   ├── notes.md                        # the written conclusion, English
│   │   └── notes.zh.md                     # the same conclusion in Chinese
│   └── typeddict_annotated_state/          # same layout, for TypedDict and Annotated
│       ├── demo/                           # the scripts the topic runs, one idea per file
│       │   ├── metadata_check.py           # input to metadata_is_transparent.py: annotated parameters
│       │   ├── metadata_is_transparent.py  # Annotated metadata changes neither the checker nor the runtime type
│       │   ├── no_runtime_validation.py    # a TypedDict is a plain dict at runtime, so nothing is checked
│       │   ├── optional_keys.py            # optional keys and merged declarations, checker and runtime views
│       │   ├── optional_keys_check.py      # input to optional_keys.py: total=False, Required, NotRequired, merging
│       │   ├── typo_comparison.py          # runs mypy on a plain dict and a TypedDict version of the same state
│       │   ├── typo_plain_dict.py          # the same state without a declaration: the checker stays silent
│       │   └── typo_typeddict.py           # the same state with a declaration: the checker flags each typo
│       ├── demo.py                         # single entry point, runs every script above
│       ├── notes.md                        # the written conclusion, English
│       └── notes.zh.md                     # the same conclusion in Chinese
└── concurrency_and_async/                  # section folder for the async checklist entries
    └── async_await_basics/                 # one topic folder per checklist entry
        ├── demo/                           # the scripts the topic runs, one idea per file
        │   └── compare_calls.py            # prints from inside each body to show when a call starts
        ├── images/                         # figures the notes embed
        │   └── control_handoff.png         # the sequence diagram of control passing between caller and coroutine
        ├── demo.py                         # single entry point, runs the script above
        ├── make_images.py                  # renders the diagram in images/
        ├── notes.md                        # the written conclusion, English
        └── notes.zh.md                     # the same conclusion in Chinese
```

Files kept out of Git are omitted: virtual environments, caches, `tmp/`, and the private working notes listed in `.gitignore`.

## Learning checklist

Tick a box when the topic has a working example and a written conclusion, not when the documentation has been read.

### Types and data

- [x] `pydantic` v2 models for structured LLM or API output, including validation of model-generated fields
- [x] `TypedDict` and `Annotated`, the shapes LangGraph state and tool schemas expect
- [ ] `Literal` and `Protocol`: constraining values, and matching an interface without inheriting
- [ ] `dataclass` and `field` defaults: the mutable-default trap and `default_factory`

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
