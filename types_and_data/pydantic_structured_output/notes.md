# Pydantic: turning an LLM's string response into a dependable object

**English** | [简体中文](notes.zh.md)

When you want your program to use a model's answer directly, the most convenient thing to ask for is JSON. But JSON already looks a lot like an object, and yet by the time it reaches you it is still just a `str`. `json.loads` can turn that text into a dictionary, but it won't check field types, required fields, or value ranges for you. Pydantic can: you write field types, required fields, and value ranges into a single model definition, and it handles parsing and validation in one go.

This post and its code are based on pydantic 2.14.4.

## What the model returns is always a string

A model response often looks like this:

````text
```json
{
  "title": "深度学习",
  "author": "Ian Goodfellow",
  "year": "2016",
  "publisher": "MIT Press"
}
```
The information above is taken from the book's back cover.
````

The text looks well structured, but it is a `str`, not an object. To turn it into data you can read by field and check item by item, without pydantic you have to write at least four steps by hand.

1. **Strip the Markdown fence**: models like to wrap JSON in a code fence (a block wrapped in three backticks) and add a sentence of explanation. If you pass the whole text straight to `json.loads`, you get `JSONDecodeError -> Expecting value: line 1 column 1 (char 0)`, and the reported position points at the first backtick. You have to find where the fence starts and ends and slice it out yourself.
2. **Decode into a dictionary**: `json.loads` only guarantees the text is valid JSON. If the model writes `year` as `"2016"`, you get `'2016'` (of type `str`), and it won't convert it to an `int` for you.
3. **Check every field**: required fields, types, and value ranges all have to be written by hand. For required fields you first have to copy out a list:

    ```python
    REQUIRED_FIELDS = ("title", "author", "year", "publisher")
    ```

    This list is a transcription of the prompt, and nothing keeps it in sync with the prompt. Add a field to the prompt and the code never learns about it; remove a field from the code and the model's response still parses fine.
4. **Assemble an error message**: to list every problem at once, you have to collect them first and then raise:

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

    Validating `{"title": "深度学习", "year": "2016 年"}` gives `ValueError -> missing field: author; missing field: publisher; year is not a number: '2016 年'`; if you just `raise` on the first problem, the first error stops everything and the caller has to keep trying one error at a time.

**The most insidious cost** is that missed checks fail silently: the checks only cover the rules you wrote down, and whatever you didn't write neither fails nor warns. For instance, the hand-written validation above has at least two holes.

1. **Extra keys**: say the response has an extra `isbn` field:

    ```python
    raw = {
        "title": "深度学习",
        "author": "Ian Goodfellow",
        "year": "2016",
        "publisher": "MIT Press",
        "isbn": "978-7",
    }
    ```

    The hand-written check only verifies that the four names in `REQUIRED_FIELDS` are present; it never checks whether `raw` contains other keys. So `problems` is empty and `isbn` stays in the dictionary. A hand-written validation "passing" only means the four required fields are there; it does not mean the data matches the contract. If the extra key flows downstream (to generate column names, a table, or constructor arguments), the resulting error may no longer point straight back at the response itself.

2. **The validated result never lands back in the data**: in the code above, `year = int(str(year))` only changes the local variable `year`, it doesn't write back to the dictionary, so after "validation passes" `raw["year"]` is still the string `'2016'`. The error only shows up when something downstream does arithmetic on it:

    ```python
    raw["year"] + 1  # TypeError: can only concatenate str (not "int") to str
    ```

    The error points at the addition, not at the oversight of writing a number as a string. Validation actually computed `2016`, but it only lived in a local variable. Adding `raw["year"] = year` removes this error, but with new fields and new spellings, similar silent misses can still happen.

## Pydantic `BaseModel` keeps the contract in one place

Switch to pydantic and declare the four fields as a `BaseModel`:

```python
from pydantic import BaseModel

class Book(BaseModel):
    """One book as the prompt asks the model to return it."""

    title    : str
    author   : str
    year     : int
    publisher: str
```

`Field`, `ConfigDict`, and `ValidationError` are imported from `pydantic` as well, just like `BaseModel`.

`BaseModel` is pydantic's data model base class; the field names and types go right inside it. It doesn't take over all four steps:

- The method `Book.model_validate_json` takes a JSON string and parses and validates it in a single call; both invalid JSON and bad field values raise `ValidationError`.
- But pydantic does not strip Markdown fences. Hand it the fenced response above as-is and the first error is `json_invalid`, with an empty tuple for `loc` and the message `Invalid JSON: expected value at line 1 column 1`.

So you still strip the fence first, then call `Book.model_validate_json(...)`, and get:

```python
title     = '深度学习'
author    = 'Ian Goodfellow'
year      = 2016
publisher = 'MIT Press'
```

When you already have a Python dictionary, use `model_validate`: it does no JSON parsing and only validates the values you pass in. Like `model_validate_json`, it returns a model instance and raises `ValidationError` when validation fails.

On failure, `ValidationError` collects all the problems at once instead of stopping at the first one. Validating `{"title": "深度学习", "year": "2016 年"}` makes pydantic raise 3 errors:

```text
ValidationError -> 3 errors
 - ('author',) missing Field required
 - ('year',) int_parsing Input should be a valid integer, unable to parse string as an integer
 - ('publisher',) missing Field required
```

A quick word about `error.errors()`: it turns the report into a list of dictionaries, one for each field that failed. For example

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

Inside each dictionary:

- `loc` is the tuple path to the field, here `("author",)`;
    - Special case: response-level errors such as invalid JSON have no field path, so `loc` is an empty tuple.
- `type` is the short code for the failure kind; `msg` is the specific reason.

So steps 3 and 4 no longer need hand-written per-field checks or hand-written failure descriptions: `error.errors()` already gives you the field path and failure reason for each error, and formatting is all that's left. Looping over it can build the retry text to feed back to the model:

```python
lines = []
for item in error.errors():
    # Response-level errors have no field path; fall back to body.
    field = ".".join(str(part) for part in item["loc"]) or "body"
    lines.append(f"- {field}: {item['msg']}")
feedback = "The previous response failed validation. Fix these fields:\n" + "\n".join(lines)
```

The resulting `feedback` is:

```text
The previous response failed validation. Fix these fields:
- author: Field required
- year: Input should be a valid integer, unable to parse string as an integer
- publisher: Field required
```

The field checks from step 3 now live in the class, and the prompt side can get its description from that same class via `Book.model_json_schema()`. This method never touches any response text; it generates a JSON Schema dictionary straight from the class definition. For the model in this section, laid out with indentation, it is:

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

- The class docstring becomes `description`.
- Field names, types, and the `required` list are all derived from the class definition.

So what shape the prompt asks for and what rules the validator checks now point at the same definition.

## Fields that may be omitted: look at the default, not `Optional`

The schema in section 2 lists all four fields under `required`. Can they be omitted or not?

Start with a common misunderstanding. `Optional[X]` is only a type annotation meaning the value can be `X` or `None`; it is equivalent to `Union[X, None]`, and in Python 3.10+ you can also write `X | None`. It only governs the field type, not whether the field may be omitted.

Whether a field can be omitted is decided by its **default value**. Compare `subtitle: Optional[str]` and `note: Optional[str] = None`:

| Input | Result |
| --- | --- |
| `subtitle=None` | `subtitle=None, note=None` |
| omit `subtitle` | `rejected (missing)` |
| omit `note` | `subtitle='副标题', note=None` |
| `note=None` | `subtitle='副标题', note=None` |

- `Optional[str]` has no default, so it is still required; omitting it reports `missing` with the message `Field required`.
- Only `note`, which explicitly writes `= None`, can be omitted. The official migration guide marks this as a breaking change from v1 to v2: in v1, `Optional[X]` used to imply a default of `None`, and v2 went back to "no default means required".

That gives us two practical rules:

1. To allow omission, give an explicit default.
2. When omission is allowed but `None` is not, don't add `Optional`. For example:
    - `note: str = ""` takes `''` when omitted, and passing `None` raises a `string_type` error;
    - change it to `note: Optional[str] = ""` and passing `None` is accepted by validation, with the field value becoming `None`.

Defaults also come in two kinds: fixed values and factories. `default` supplies a fixed value; `default_factory` takes a zero-argument function, calls it only when the field is omitted to produce the default, and never calls it when a value is passed explicitly.

```python
import datetime
import uuid

from pydantic import BaseModel, Field

class Tags(BaseModel):
    tags: list[str] = Field(default_factory=list)
    ident: str = Field(default_factory=lambda: uuid.uuid4().hex)
    stamp: str = Field(default_factory=lambda: datetime.datetime.now().isoformat())
```

Construct two instances, pause 0.5 seconds in between, then look at the field values and the identity of the lists:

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

Output:

```text
first : {'tags': [], 'ident': '0c4a3682b25d4ee8bb6ff66fb1ca88ad', 'stamp': '2026-12-16T21:02:03.522262'}
second: {'tags': [], 'ident': '51dbcdc5dcd34b47a82c75e31d30fe47', 'stamp': '2026-12-16T21:02:04.036957'}
same list: False
after append: ['python'] | []
explicit: {'tags': ['already'], 'ident': 'fixed-id', 'stamp': '2026-12-16T21:02:04.036957'}
```

> `model_dump()` expands an instance's fields by name into a dictionary, which is handy for printing, logs, or serialization. To go the other way, from a dictionary or JSON string to an instance, use `model_validate()` and `model_validate_json()`.

- Each instance gets its own new list, new ID, and new timestamp: `tags` is not a shared default (`is` evaluates to `False`), modifying one doesn't affect the other, and the `ident` and `stamp` values differ too.
- When `tags` and `ident` are passed explicitly, the factories are not called and the fields hold the values you passed.

**Where factories fit**: when the default must be generated at construction time, such as an empty list, an empty dictionary, a new `uuid4` ID, or the current time.

Fields with a default or a factory don't appear in the schema's `required` list, which is exactly where section 2's `required` list comes from.

## What the validator actually accepts: the default lax mode

The schema says `year` is `{"title": "Year", "type": "integer"}`, so why does `"year": "2016"` in the JSON pass?

- Because pydantic 2.x defaults to `strict=False`, i.e. lax mode; the validator keeps a conversion table for each target type, first accepting inputs of the same type, then looking up the table to try a conversion.
- Lax mode validates loosely on the receiving end, trying to convert input whose type doesn't match (say `"2016"` (str)) into the target type (say `2016` (int)), so some inputs without an exact type match are still accepted.

Measured results for `year: int`:

| Input | Result |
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

- Decimal literals allow leading and trailing whitespace, a `+` sign, and underscore grouping.
- Float-shaped inputs are accepted and converted to `int` only when the fractional part is zero.
- `True` passes because `bool` is a subclass of `int`.

Now the conversion rules for two other classic types.

- A `bool` field accepts `'true'`, `'false'`, `'yes'`, `'no'`, `'on'`, `'off'`, `'1'`, `'0'`, as well as the integers `0` and `1`.
    - It rejects `2` and `'2'` with `bool_parsing`.
- A `str` field accepts `'x'` and also `bytes` (decoded as UTF-8 into `'bytes'`). Given `123` or `True` and the like, it reports `string_type`.
    - So "a number written as a string" is tolerated, while "a string field given a number" is not.

Two things to keep apart here: the schema and lax mode govern different questions. The schema asks the model to write JSON numbers, yet the validator happily accepts JSON strings. Passing

```json
{
    "title": "深度学习", 
    "author": "Ian Goodfellow", 
    "year": "2016",
    "publisher": "MIT Press"
}
```

to `Book.model_validate_json` gives `year=2016` with no error in practice. So from the schema alone you cannot deduce whether a given response will error.

The price of lax mode's leniency is silent value rewriting. Taking `year: int` again,

```python
raw = {
    "title": "深度学习",
    "author": "Ian Goodfellow",
    "publisher": "MIT Press",
}
Book.model_validate({**raw, "year": True})   # year=1
Book.model_validate({**raw, "year": "007"})  # year=7
```

`True` becomes `1` and `'007'` becomes `7`, with no trace of the original spelling. Both pass the type layer, and neither is a reasonable year.

## Tighter limits: the semantic layer and `strict`

As mentioned earlier, in lax mode both `True` and `'007'` pass type validation for `year (int)`, which is not what we want to see. So is turning on strict mode enough to be safe? Again, keep the type layer and the semantic layer separate. The type layer asks "can this value be converted to the target type"; the semantic layer asks "does this value make business sense".

### The semantic layer

The semantic layer relies on field constraints. Give `year` a `Field(ge=1000, le=2100)`:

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

Measured results:

```text
bounded year=True   -> rejected (greater_than_equal)
bounded year='007'  -> rejected (greater_than_equal)
bounded year='2016' -> 2016
bounded year=2016   -> 2016
```

`True` is first converted to `1` by lax mode and `'007'` to `7`, and both are then stopped by `greater_than_equal` for being below 1000; the legitimate `'2016'` passes as before. Constraints check the value after conversion.

### A special type: identifiers

Identifier fields have a peculiar set of requirements.

- Fields like `id` are often used to mark things with values such as `'007'` or `'978-7'`;
- but in lax mode, declaring `id (int)` converts `'007' (str)` into `7 (int)`, which is not what we want to record.

More examples:

| Declaration | Input `'007'` | Input `'978-7'` | Input `7` |
| --- | --- | --- | --- |
| `id: int` | `7` | `rejected (int_parsing)` | `7` |
| `id: str` | `'007'` | `'978-7'` | `rejected (string_type)` |
| `id: int = Field(strict=True)` | `rejected (int_type)` | `rejected (int_type)` | `7` |

So some practical advice here:

- Identifiers with leading zeros or hyphens should be declared as `str`: it accepts `'007'` and `'978-7'` as they are, and pydantic doesn't turn integers into strings, so `7` raises `string_type`.
- `id: int = Field(strict=True)` is no substitute for `str` — it only turns silent rewriting into a rejection, without giving `'007'` anywhere to go. Only identifiers whose domain is genuinely all digits and where leading zeros are meaningless (such as an auto-increment primary key) are a good fit for a strict-mode `int`.

### `strict` mode

`strict` can be turned on in three places:

- Model level: `ConfigDict(strict=True)`
- Field level: `Field(strict=True)`
- Single call: `model_validate(..., strict=True)`

But strict mode only tightens type validation; it does not provide semantic validation. In practice, then, combine `strict` with semantic-layer rules. For example:

```python
year: int = Field(strict=True, ge=1000, le=2100)
```

Passing `'2016'` raises an `int_type` error, and passing `999` raises a `greater_than_equal` error: one is stopped by the type layer, the other by the semantic layer. The two layers each own their own problems and still complement each other, giving tighter guarantees than either one alone.

## Extra keys

Say the model returns an extra `isbn`. Under the default setting `extra="ignore"` it is silently dropped. Measured:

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

Result:

```text
Book(title='深度学习', author='Ian Goodfellow', year=2016, publisher='MIT Press')
{'title': '深度学习', 'author': 'Ian Goodfellow', 'year': 2016, 'publisher': 'MIT Press'}
False
```

As shown, `loose` no longer has an `isbn` field. To keep the extra key you have to explicitly switch to `extra="allow"` and then read it from `model_extra`. For example:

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

Result:

```text
LooseBook(title='深度学习', author='Ian Goodfellow', year=2016, publisher='MIT Press', isbn='978-7')
{'isbn': '978-7'}
{'title': '深度学习', 'author': 'Ian Goodfellow', 'year': 2016, 'publisher': 'MIT Press', 'isbn': '978-7'}
```

- The extra `isbn` stays in the `model_extra` dictionary, and `model_dump()` exports it as well.
- `kept.isbn` also reads `'978-7'`, but it is not in `LooseBook.model_fields` and does not appear in the JSON schema, so it amounts to undeclared extra data with no type validation.

Change the model to `model_config = ConfigDict(extra="forbid")` and the same input raises `ValidationError`, located at `('isbn',)` with type `extra_forbidden`. For example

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

Result:

```text
('isbn',) extra_forbidden
Extra inputs are not permitted
```

Practical advice: turn `forbid` on only when a misspelled field must fail immediately; otherwise, having an entire response fail because the model added one harmless field is not necessarily a good trade.

## The boundary: when not to use Pydantic

Does every piece of data deserve a pydantic model? Not necessarily. Compare a `dataclass`:

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class BookRecord:
    title    : str
    author   : str
    year     : int
    publisher: str
```

When the data is constructed directly from literals in your own code, a `dataclass` is enough. For example

```python
BookRecord(
    title="Python 编程", 
    author="Mark Lutz", 
    year=2016, 
    publisher="O'Reilly Media"
)
```

Assuming `year` is guaranteed to be an `int` at the call site and needs no validation, a `dataclass` is enough and there is no need for the relatively heavier machinery of a Pydantic model.

But the moment that assumption breaks and a number arrives as text, the problem is right back:
- The `year` passed in is `'2016' (str)` and the `dataclass` accepts it silently, leaving `year='2016'`.
- Do any arithmetic on it, say `+1`, and you get `TypeError -> can only concatenate str (not "int") to str`.

To judge whether a piece of data can be trusted, ask yourself four questions:

1. Is this data written directly by your own code (literals, constants)?
2. From the moment it is produced to the moment you receive it, did it stay inside your code the whole way, without going through "text or bytes decoded into an object"?
3. When you change the data structure, do the producer and the reader change together in the same change, with a type checker checking for you during development?
4. If the data is wrong (wrong type, missing field), would it show up while writing the code or when committing?

If any one of the four answers is "no", treat the data as untrusted. The following three sources are often treated as "internal data", yet all of them fail these four questions:

- **Database reads**: `row["year"]` looks like an `int` to you, but the type checker can't see the column type in the database, and can't see the contents of the row either. The column might be nullable, in which case you get `None`; or it might hold an `'2016'` written earlier when nothing validated it. A database only guarantees what you put in, not that what comes out is the type you expect.
- **Configuration files**: the types parsed out of YAML or TOML are decided by the file's contents. Write `timeout` as `30` and you get an `int`; write it as `"30s"` and you get a `str`; misspell the key and the value doesn't exist at all. On top of that, changing configuration doesn't require changing code, so neither the type checker nor code review stands in the way of such mistakes.
- **Environment variables**: environment variables read by a process are always strings; `PORT=8080` reaches you as `'8080'`, and if it isn't set the key simply isn't there (`os.environ["PORT"]` raises `KeyError`), so you have to supply the default yourself. Do arithmetic or concatenation on `'8080'` and the error only surfaces at runtime, and it's hard to trace precisely back to `'8080'`, the root cause created at read time.

What these potentially untrusted sources share is that the data crossed a boundary you don't control, and beyond that boundary the type is only a convention with nothing checking it for you. Sources like these — user input, external APIs, databases, configuration files, environment variables, LLM output — should be treated as untrusted even when they are nominally internal, and that is when pydantic earns its place.

Back to the single point from the start: Pydantic pulls "what shape the prompt asks for" and "what rules to validate against on receipt" into the same model class, and turns failures into structured errors. But it does exactly one thing: at the single moment when raw data (a JSON string or a dictionary) becomes an object (an instance of the class defined with `BaseModel`), it checks once against the rules written in the class. Past that moment it stays out of the way:

- It doesn't know where the data came from, so it won't strip Markdown fences for you.
- It doesn't judge whether this data is worth writing a model for either.
- Changing a field after the object is built is not re-validated by default (`book.year = "2016"` takes effect immediately, unless you turn on `validate_assignment=True`).

Those decisions remain yours to make and control.
