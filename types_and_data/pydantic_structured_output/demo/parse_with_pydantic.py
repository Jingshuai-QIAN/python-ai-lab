"""Handle the same LLM response with pydantic instead of by hand.

Contrast to `parse_manually.py`: the same `MESSY_RESPONSE` goes through a
`BaseModel`, so decoding, type conversion, field checks, and the error report
all come from one definition instead of hand-written code.

What does not move into pydantic is the fence: `model_validate_json` only
accepts JSON, so the Markdown wrapper still has to be stripped first. Run with
`python parse_with_pydantic.py`.
"""

from pydantic import BaseModel, ConfigDict, ValidationError

from parse_manually import strip_json_fence
from sample_responses import MESSY_RESPONSE as RESPONSE


class Book(BaseModel):
    """One book as the prompt asks the model to return it.

    This model replaces `REQUIRED_FIELDS` and `normalize_book` from the manual
    version: the field names, the types, and the conversion rule live here.
    """

    title: str
    author: str
    year: int
    publisher: str


class StrictBook(Book):
    """A Book that rejects unknown fields instead of ignoring them.

    It subclasses Book, so it inherits the four fields and only tightens how
    the model treats keys it does not declare.

    model_config: the class-level configuration pydantic reads at validation
        time; declared here, it applies to this subclass.
    ConfigDict: a typed dict builder for that configuration, so misspelled
        keys or invalid values can be caught before running.
    extra: what to do with undeclared keys:
        - "ignore" (default): drop them silently after validation.
        - "allow": keep them, readable via `model_extra`.
        - "forbid": raise a ValidationError naming the offending key.
    """

    # Reject undeclared keys so a misspelled field name fails loudly at validation.
    model_config = ConfigDict(extra="forbid")


def format_feedback(error: ValidationError) -> str:
    """Turn validation errors into prompt text that asks for a correction.

    Args:
        error: The validation error raised for one model response.

    Returns:
        A message listing every failing field at once, suitable to append to
        the conversation before retrying.

    Example:
        Validating `{"title": "深度学习", "year": "2016 年"}` raises `error`,
        a `ValidationError` whose `str()` is the multi-line report
        `3 validation errors for Book ...`.

        `error.errors()` turns that report into a list of dictionaries, one
        per failing field:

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

        `item` is one dictionary from that list:
            - `item["loc"]` is the tuple path to the field, `("author",)` here
            and empty for a body-level error such as invalid JSON;
            - `item["msg"]` is the reason written into the prompt;
            - `item["type"]` is the short code for that kind of failure.
    """
    lines = []
    for item in error.errors():
        # A body-level error such as invalid JSON has an empty location.
        field = ".".join(str(part) for part in item["loc"]) or "body"
        lines.append(f"- {field}: {item['msg']}")
    return "The previous response failed validation. Fix these fields:\n" + "\n".join(lines)


def ex_validate_raw_text() -> None:
    """Show that pydantic rejects the fenced response as it arrives.

    `model_validate_json` is the single entry point this module relies on: it
    takes one JSON string and, in that call, parses it and validates the result
    against the model, raising a `ValidationError` for both malformed JSON and
    wrong field values.

    Pydantic does not strip Markdown fences. The failure here is a body-level
    error at the boundary, which is why the fence has to be stripped first.
    """
    print("=== validating the raw text ===")
    try:
        Book.model_validate_json(RESPONSE)
    except ValidationError as error:
        print(type(error).__name__, "->", error.errors()[0]["msg"])
    print()


def ex_validated_object() -> None:
    """Parse the fenced response into a Book with one validation call."""
    book = Book.model_validate_json(strip_json_fence(RESPONSE))
    print("=== validated object ===")
    print(book)
    print()


def ex_model_schema() -> None:
    """Print the JSON schema pydantic generates from the model.

    `model_json_schema` derives a schema from the class definition itself, so
    no response text is involved. The returned dictionary describes each field
    and its type, the fields that are required, and the class docstring as
    `description`. This is the object a prompt hands to the model to state the
    exact shape the response must have.

        - Input: the `Book` model class, which has four fields with no defaults.

        - Output: a plain dictionary in JSON Schema form, for example:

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
    """
    schema = Book.model_json_schema()
    print("=== schema handed to the model ===")
    print(schema)
    print()


def ex_validation_failure() -> None:
    """Validate a broken book and show the errors and retry feedback.

    Pydantic collects every problem at once and returns structured errors.
    No message is assembled by hand.
    """
    broken = {"title": "深度学习", "year": "2016 年"}
    problems = []
    print("=== failure with pydantic ===")
    try:
        Book.model_validate(broken)
    except ValidationError as error:
        problems = error.errors()
        print(type(error).__name__, "->", len(problems), "errors")
        for item in problems:
            print(" -", item["loc"], item["type"], item["msg"])
    print()


def ex_extra_keys() -> None:
    """Compare ignored and forbidden extra keys on the same response.

    `model_validate` checks a Python value you already have, such as a dict
    built in code (here `raw_with_isbn`); it does no JSON parsing. By contrast,
    `model_validate_json` takes a JSON string, parses it, and validates the
    result in one call. Both return a model instance, or raise
    `ValidationError` when the data does not fit the model.

        - Input: {"title": "深度学习", "author": "Ian Goodfellow",
          "year": 2016, "publisher": "MIT Press", "isbn": "978-7"}

        - Output: Book(title='深度学习', author='Ian Goodfellow', year=2016,
          publisher='MIT Press'), with `isbn` dropped; `StrictBook` raises a
          `ValidationError` naming `isbn` instead.

    - Book silently drops `isbn`.
    - `extra="forbid"` turns schema drift into a reported error instead.
    """
    print("=== extra keys ===")
    raw_with_isbn = {
        "title": "深度学习",
        "author": "Ian Goodfellow",
        "year": 2016,
        "publisher": "MIT Press",
        "isbn": "978-7",
    }
    loose = Book.model_validate(raw_with_isbn)
    assert not hasattr(loose, "isbn")

    extra_problem = None
    try:
        StrictBook.model_validate(raw_with_isbn)
    except ValidationError as error:
        extra_problem = error.errors()[0]
        print(type(error).__name__, "->", extra_problem["loc"], extra_problem["type"])
    print()
    assert extra_problem is not None
    assert extra_problem["type"] == "extra_forbidden"
    assert extra_problem["loc"] == ("isbn",)


def main() -> None:
    """Run each example step in order."""
    ex_validate_raw_text()
    ex_validated_object()
    ex_model_schema()
    ex_validation_failure()
    ex_extra_keys()


if __name__ == "__main__":
    main()
