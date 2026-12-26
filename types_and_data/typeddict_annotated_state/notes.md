# TypedDict and Annotated: writing declarations for dictionaries and types

**English** | [简体中文](notes.zh.md)

Suppose your program passes a `state` dictionary back and forth between several functions. The plan says one field is `messages`, but at some point you mistype `state["mesages"]`. The editor does not react, and only when the program runs does it raise `KeyError`... And these conventions live only in comments, so changing one thing means digging through several places in the code. The type annotation `dict[str, Any]` looks broad and powerless, roughly equivalent to saying nothing at all.

`TypedDict` and `Annotated` exist to solve exactly this:

- The former fixes a dictionary's keys and value types, so the type checker blocks misspelled keys and wrongly typed values at edit time.
- The latter does not change the type; it only attaches program-readable notes to it.

Together, they describe the shape of the data in one declaration, while at runtime it is still a plain `dict` with no validation at all.

This post and its code are based on Python 3.11.18 and mypy 2.5.0.

## Where do problems tend to arise without `TypedDict`?

Storing data in a plain `dict` or `dict[str, Any]` carries four kinds of cost.

1. **Misspelled keys**: reading a wrong key name (such as `state["mesages"]`) raises `KeyError` only at runtime, or `.get()` silently returns `None`; writing a wrong key name (such as `state["mesages"] = [...]`) silently adds an extra key that nobody reads, reporting no error at all.
2. **Not daring to change the data**: the code that reads and writes it does not know which keys this data has or what type each key holds, so it can only assume. To add a key or change a value's type, there is no declaration to compare against; you can only search for key names as strings and then read each site to judge whether it has a dependency. The information is scattered with no unified standard, making it slow and hard to tell whether a change is right.
3. **The type checker cannot help**: under a plain `dict` or `dict[str, Any]`, fetched values carry no type information, and both IDE completion and static checks stop working.
4. **Field descriptions have nowhere to live**: conventions such as units, value ranges, or "append only, never overwrite" can only go in comments, which programs cannot read, and comments easily drift out of sync with code when things change; downstream frameworks (such as LangGraph) cannot consume them either.

The second kind of cost is the most hidden one. The data itself is only one line; the hard part is changing it. Suppose (as below) two people use the same piece of data.

```python
state = {"messages": ["你好"], "step": 1}

def append_reply(text: str) -> None:
    state["messages"].append(text)  # assumes messages is a list

def step_label() -> str:
    current = state["step"]         # assumes step is an int
    return f"第 {current + 1} 步"    # relies on the value having advanced one level
```

Then the second kind of cost mainly shows up in two aspects:

- **Adding a field**: for example, adding a `retry: int` requires confirming that every place that builds `state` adds this key, and that every place that traverses, stores, or forwards the whole dictionary knows about it. With no declaration listing "the only valid keys are these", nobody will remind you if you miss a site; you can only search for strings such as `"messages"` and `"step"` and compare them yourself.
- **Changing a type**: for example, changing `step` from `int` to `str`. Searching for `state["step"]` only stops at the line `current = state["step"]`, and cannot show that the next line's `current + 1` will break. Here the checker is powerless too: in its eyes, `current` is just of type `Any`, and it does not care what is on either side of `+`.

## `TypedDict`: fixing a dictionary's keys and value types

`TypedDict` writes a type declaration for a dictionary whose set of keys is fixed: a class declares the key set and the value type of each key.

```python
from typing import TypedDict

class State(TypedDict):
    messages: list[str]
    step: int

state: State = {"messages": ["hi"], "step": 1}   # keys and value types both match
bad: State = {"messages": "hi", "step": "1"}     # both mistakes are flagged by the checker

print(type(state))
print(type(bad["messages"]))
```

Output:

```text
<class 'dict'>
<class 'str'>
```

- "Type checker" means the kind of tool that only reads source code and does not run it. Common checkers include Pylance / pyright in VS Code, PyCharm's built-in inspection, and the command-line `mypy` or `pyright`.
- When a checker sees `class State(TypedDict)`, it knows this is a dictionary table with fixed keys and value types, so `state["mesages"]` (a misspelled key) or `state["step"] = "1"` (a wrong value type) gets a red squiggle in the editor.
- At runtime these annotations do nothing: `print(type(state))` prints `<class 'dict'>`, and the string in `bad` is stored as-is with no error.

## What the checker actually blocks once `TypedDict` is in place

For the same misspelled-key code, mypy's feedback is completely different depending on whether a `TypedDict` is declared.

```python
# no TypedDict declaration
state: dict[str, Any] = {"messages": ["你好"], "step": 1}

def read_typo() -> Any:
    return state["mesages"]

def write_typo() -> None:
    state["mesages"] = ["新消息"]
```

```python
# with a TypedDict declaration (State is declared in the previous section)
state: State = {"messages": ["你好"], "step": 1}

def read_typo() -> list[str]:
    return state["mesages"]

def write_typo() -> None:
    state["mesages"] = ["新消息"]
```

mypy 2.5.0 output (line numbers come from the full file):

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

- Without a `TypedDict` declaration, `dict[str, Any]` lets every string key through, so the checker has nothing to compare against.
- With the declaration, both the misspelled read and the misspelled write are flagged, and it conveniently gives `Did you mean "messages"?`, moving the moment you find out from "after it runs" to "as soon as the code is written".

Changing the data is the same story: `TypedDict` takes "which keys exist and what type each has" out of the assumptions scattered across the code and writes it as `State`, one unified declaration. After that, when you change a field type or add a field, the checker can flag the places that construct and use it according to the declaration, instead of relying only on searching strings.

In short, with `TypedDict` in place, type information is gathered efficiently in data-related operations, improving correctness, efficiency, and confidence.

## How `TypedDict`, pydantic, and dataclass divide the work

`TypedDict` declares `messages: list[str]` and `step: int`. Does it actually stop wrong values at runtime? No. Here is still the same `State` as before:

```python
def new_state() -> State:
    return {"messages": ["你好"], "step": 1}

def read_messages(state: State) -> list[str]:
    return state["messages"]

state = new_state()
state["step"] = "1"                # declared int, stored as str at runtime
state["messages"] = "不是列表"      # declared list[str], not blocked either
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

Output:

```text
state["step"]      -> '1' (str)
state["messages"]  -> '不是列表' (str)
type(state)        -> <class 'dict'>  (a plain dict)
after state["mesages"] = ["新消息"] -> keys ['mesages', 'messages', 'step']
read_messages(state) (declared key) -> ['你好']
state["mesages"] (written key)      -> ['新消息']
len(state) -> 3  (was 2 before the write)
```

Note that `len(state)` goes from 2 to 3: the misspelled write raised no error; it just left the dictionary with an extra key nobody reads. A checker's red squiggle is only an edit-time hint; at runtime `TypedDict` and a plain `dict` are exactly the same, and neither mismatched value types nor misspelled writes raise an error.

This is the boundary of `TypedDict`, and an important reason to let it divide work with pydantic and dataclass. Common divisions look like this:

- **External input needs runtime validation**: for data such as API responses, user input, or file contents, do not count on `TypedDict`; it does not block wrong field names or types, and that is `pydantic`'s job. In practice, validate with pydantic first, then use `TypedDict` to describe the data shape inside the program.
- **You need instance behavior**: if the data type needs instance behavior such as default values or methods, a `dataclass` or pydantic model fits; `TypedDict`'s capability is limited to describing a dictionary's field names and types.

## `Annotated`: notes on fields without changing the type

For example, a note on `messages` such as "ordered by time", or conventions like units and value ranges: where can they go besides a comment? `Annotated` can attach them to the type as metadata. For example

```python
from typing import Annotated, TypedDict

def check_range(value: str) -> None:
    pass

class Field(TypedDict):
    title: Annotated[str, "窗口标题"]      # metadata: a string
    label: Annotated[str, check_range]    # metadata: a function
    note : Annotated[str, 1, {"max": 5}]  # metadata: a number + a dict

def show(text: str) -> None:
    pass

def show_range(text: Annotated[str, check_range]) -> None:
    pass

state: Field = {
    "title": "标题", 
    "label": "范围", 
    "note" : "说明"
}

show(state["label"])            # function metadata, same base type str: accepted
show_range(state["title"])      # string metadata, same base type str: accepted
state["title"] = state["note"]  # different metadata on both sides, both str

bad: Annotated[int, "数字"] = state["title"]   # the only line reported
```

- Metadata can be any Python object; after the type you can put one or more metadata objects, separated by commas `,`.
- To a type checker, `title`, `label`, and `note` are all `str`. The metadata can only be taken and used by a program that reads the annotations (for example as a field's descriptive text, or handed to a downstream framework to consume); when no program reads it, it is just information that was stored.
- `Annotated` does not change the type itself; the checker always compares field types and does not inspect metadata.

mypy 2.5.0 output (line numbers come from the full file):

```text
metadata_check.py:46: error: Incompatible types in assignment (expression has type "str", variable has type "int")  [assignment]
Found 1 error in 1 file (checked 1 source file)
```

Only the line with mismatched base types is reported; none of the metadata differences is mentioned. So metadata does not affect how field types are judged: `Annotated[int, "秒"]` and `Annotated[int, "毫秒"]` are both `int` in the checker's eyes, and assigning or passing them to each other raises no error — you cannot make the checker distinguish two fields with the same base type through descriptive text. To do that, you need `NewType` or separate classes, for example:

```python
from typing import NewType

Seconds = NewType("Seconds", int)
Millis  = NewType("Millis" , int)

def wait(seconds: Seconds) -> None:
    pass

wait(Millis(500))
```

In this code, `NewType` makes `Seconds` and `Millis` two different data types. So for the argument on the last line, mypy directly reports an incompatible type:

```
mypy: Argument 1 to "wait" has incompatible type "Millis"; expected "Seconds"  [arg-type]
```

## Reading annotations and metadata back out

### `get_type_hints`

How does a program get the notes you wrote?

- The entry point for reading annotations is `typing.get_type_hints(obj)`: it takes a class, function, or module, reads the type annotations on it, and returns a `{name: type}` dictionary, resolving string-form forward references (see the next section) into real type objects along the way.
- By default, `Annotated` metadata is stripped at this step, leaving only the type itself; to get the metadata back, pass `include_extras=True`.

For example

```python
from typing import Annotated, TypedDict, get_type_hints

class Label(TypedDict):
    title: Annotated[str, "窗口标题"]

print(get_type_hints(Label))
print(get_type_hints(Label, include_extras=True))  # keeps metadata
hint = get_type_hints(Label, include_extras=True)["title"]
print(hint.__metadata__)  # prints the metadata
```

Output

```text
{'title': <class 'str'>}
{'title': typing.Annotated[str, '窗口标题']}
('窗口标题',)
```

### Forward references

When writing an annotation, if the referenced type has not been defined yet, writing its name directly raises `NameError` immediately (annotations are evaluated at definition time), so you are allowed to write the type as a string and resolve it later.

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

Output:

```text
{'value': <class 'int'>, 'next': 'Node | None'}
__main__.Node | None
NameError: name 'Missing' is not defined
```

- In `Node.__annotations__`, the type of `next` is a string; using it directly does not give you the real type.
- `get_type_hints` resolves these strings into real type objects. The cost is that resolution time is pushed to the moment `get_type_hints` is called: if the name is not yet defined then (misspelled, or only existing in a function's local scope), it directly raises `NameError`, which is what happens to `Broken` above.

**A common confusion**: "the type is not defined yet" when writing the annotation and "the type is still not defined" when calling `get_type_hints` are two different things. The former can be worked around by temporarily quoting the annotation as a string to pass the check; the latter happens at the moment of resolution, cannot be escaped, and can only raise `NameError`.

- `Node`'s `"Node | None"`: when writing `class Node`, `Node` really does not exist yet, but by the time `get_type_hints(Node)` is called, the class has been created and `Node` is bound in `__main__`'s global namespace, so both `Node` and `None` can be looked up and `Node | None` is assembled.
- `Broken`'s `"Missing"`: this name is never defined anywhere, so at call time it cannot be found in the global namespace, and it raises `NameError: name 'Missing' is not defined`.

So a string annotation only postpones evaluation until the moment `get_type_hints` is called; it cannot guarantee successful resolution. Success requires that the name can be found in the module's global namespace at that moment.

The module global namespace mentioned above means the global variable area of the module where the class lives, and does not include any function's local variables. When a class is defined inside a function, its string annotations are still looked up in the module globals by default; other types defined in the function cannot be found even if they are visible at that moment:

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

Output

```text
{'inner': <class '__main__.build.<locals>.Inner'>}
NameError: name 'Inner' is not defined
```

`Inner` and `Outer` are both defined inside the function `build`: when `"Inner"` is written, the name is visible in the local scope, but `get_type_hints(Outer)` only checks module globals, and `Inner` was never bound to the module globals, so it raises `NameError` all the same, for the same reason as `Broken`'s `"Missing"`. If you really need to define a class inside a function and use string annotations, you can pass `localns` explicitly (such as `localns={"Inner": Inner}` above).

## Optional fields: `total=False`, `Required`, and `NotRequired`

When not every key in a dictionary is guaranteed to appear, there are two opposite ways to write it.

- `class ChatState(TypedDict, total=False)` makes every key declared in the class optional, and omitting one during construction raises no error; to make one of those keys required again, wrap it in `Required[T]`.
- The default is `total=True`: all keys are required, and to mark only one key as optional, use `NotRequired[T]`.

```python
from typing import NotRequired, Required, TypedDict, get_type_hints

class ChatState(TypedDict, total=False):
    messages: list[str]
    draft   : str
    step    : Required[int]

class Reply(TypedDict):
    messages: list[str]
    step    : int
    note    : NotRequired[str]

missing_required: ChatState = {"draft": "写一半"}  # missing the required step
unknown_key: ChatState = {"step": 1, "nope": 1}  # an optional key still cannot be misspelled

def set_draft(state: ChatState) -> None:
    state["draft"] = 123  # the value type still has to match
```

mypy 2.5.0's report for these three writings (line numbers come from the full file; the same full report also has three merging-related entries from the next section, omitted here):

```text
optional_keys_check.py:47: error: Missing key "step" for TypedDict "ChatState"  [typeddict-item]
optional_keys_check.py:50: error: Extra key "nope" for TypedDict "ChatState"  [typeddict-unknown-key]
optional_keys_check.py:55: error: Value of "draft" has incompatible type "int"; expected "str"  [typeddict-item]
```

The checker's rules can be summarized in three lines:

- Keys without `Required` may be omitted; omitting a key marked `Required` reports `Missing key`.
- Optional keys still have to be spelled correctly.
- Value types still have to match (the `NotRequired` `note` follows the same rule).

At runtime the class attributes directly record which keys are required, and the dictionary itself is still a plain `dict`:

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

Output:

```text
__total__          -> False
__required_keys__  -> ['step']
__optional_keys__  -> ['draft', 'messages']
"messages" in state -> False
state["messages"]  -> KeyError: 'messages'
state.get("messages", []) -> []
```

`NotRequired` marks only one key optional, leaving the other keys required:

```python
reply: Reply = {"messages": ["你好"], "step": 1}
print(f"__required_keys__  -> {sorted(Reply.__required_keys__)}")
print(f"__optional_keys__  -> {sorted(Reply.__optional_keys__)}")
print(f'"note" in reply    -> {"note" in reply}')
try:
    reply["note"]
except KeyError as error:
    print(f'reply["note"]      -> KeyError: {error}')
print(f'reply.get("note")  -> {reply.get("note")!r}')
hints = get_type_hints(Reply, include_extras=True)
print(f"get_type_hints(include_extras=True)['note'] -> {hints['note']}")
print(f"get_type_hints(Reply)['note']               -> {get_type_hints(Reply)['note']}")
```

Output:

```text
__required_keys__  -> ['messages', 'step']
__optional_keys__  -> ['note']
"note" in reply    -> False
reply["note"]      -> KeyError: 'note'
reply.get("note")  -> None
get_type_hints(include_extras=True)['note'] -> typing.NotRequired[str]
get_type_hints(Reply)['note']               -> <class 'str'>
```

- The checker only cares about "whether this key must be written at construction"; it does not block reads: mypy reports nothing for a direct `state["messages"]`, so if you do not notice, it raises `KeyError` at runtime. To read an optional key you have to guard it yourself with `state.get("messages")` or `"messages" in state`.
- At runtime `NotRequired` is only a wrapper on the annotation: `get_type_hints(..., include_extras=True)` gives `typing.NotRequired[str]`, and without `include_extras` it is stripped to `str`.
- Practical advice: keep `total=True` by default and add `NotRequired` only to individual fields; new optional fields later will not change the requiredness of existing keys. Consider `total=False` only once you have confirmed that most keys can be omitted.

## Merging several `TypedDict`s

When a state is pieced together from fields of several sources (for example, messages + steps + audit information), or several groups of common fields are reused in multiple places, you can declare each group of common fields as its own `TypedDict` and merge them through inheritance. After merging, the keys are the union, and each key's required or optional status is kept according to **the declaration it originally came from**. Continuing with `Reply` from the previous section:

```python
class Audit(TypedDict, total=False):
    trace_id: str

class RunState(Reply, Audit):
    role: str

class DraftState(Reply, total=False):
    draft: str
```

Runtime result:

```python
print(f"RunState  __required_keys__ -> {sorted(RunState.__required_keys__)}")
print(f"RunState  __optional_keys__ -> {sorted(RunState.__optional_keys__)}")
state: RunState = {"messages": ["你好"], "step": 1, "role": "agent"}
print(f"state keys  -> {sorted(state)}  (trace_id omitted)")
print(f"type(state) -> {type(state)}  (still a plain dict)")
print(f"DraftState __required_keys__ -> {sorted(DraftState.__required_keys__)}")
print(f"DraftState __optional_keys__ -> {sorted(DraftState.__optional_keys__)}")
```

Output:

```text
RunState  __required_keys__ -> ['messages', 'role', 'step']
RunState  __optional_keys__ -> ['note', 'trace_id']
state keys  -> ['messages', 'role', 'step']  (trace_id omitted)
type(state) -> <class 'dict'>  (still a plain dict)
DraftState __required_keys__ -> ['messages', 'step']
DraftState __optional_keys__ -> ['draft', 'note']
```

- `RunState` merges `Reply`, `Audit`, and the newly added `role`.
- Writing `total=False` on the subclass only affects the newly added keys (the new `draft` becomes optional, while inherited keys stay unchanged).

The merged declaration still has to satisfy each key's original requiredness, and conflicts are also reported by the checker at the class definition:

```python
merged_missing: RunState = {"messages": [], "step": 0}  # still missing the required role after merging

class ConflictState(ChatState, Reply):  # the two classes from the previous section
    pass

class WrongTypeState(Reply):
    step: str
```

The remaining three lines of the same report (line numbers likewise from the full file):

```text
optional_keys_check.py:60: error: Missing key "role" for TypedDict "RunState"  [typeddict-item]
optional_keys_check.py:64: error: Field "messages" is required in base class "Reply" but can be deleted in base class "ChatState"  [misc]
optional_keys_check.py:72: error: Definition of field "step" incompatible with base class "Reply"  [misc]
```

- `merged_missing` shows that a merged declaration still has to satisfy each key's original requiredness.
- In `ConflictState`, the same key `messages` is required in one base class and optional in the other, so the merge is rejected.
- `WrongTypeState` redefines `step` (`int`) from base class `Reply` with an incompatible type (`str`), and is rejected too.

## Putting them together and where this lands in practice

`TypedDict` and `Annotated` together answer "what this data looks like": keys and types go to `TypedDict`, and extra notes go to `Annotated`. In real work this mostly lands in a few places:

- Define a dictionary structure with a declaration; reads and writes both follow the same declaration.
- Attach notes to fields, such as units, value ranges, or conventions, for programs that read annotations to use.
- When reading real code written as `Annotated[str, "说明"]`, tell which part is the type and which part is metadata.
- Optional fields and declaration merging: `total=False` / `NotRequired` control which keys may be omitted, and several `TypedDict`s merge through inheritance.

Back to the opening: at edit time the checker remembers this declaration for you. But at runtime it is still a plain `dict`, and bad data does not stop on its own; if you want runtime validation, let pydantic guard the door. The `TypedDict` and `Annotated` declaration is responsible for writing the shape of the program's internal data in one place, making the few minutes spent writing code and changing fields a little easier.
