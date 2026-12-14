"""Handle one LLM response without pydantic: peel the text apart by hand.

This is the baseline that pydantic replaces. Nothing here is wrong code; the
point is how much of it is mandatory. Every step you skip is one field that
arrives unchecked, and every check you write is one you have to remember.

Run with `python parse_manually.py` to see the four things you owe yourself:
strip the wrapper, read the dict, check the fields, and build the error text.
"""

from __future__ import annotations

import json

# Same response as `sample_responses.py`: a JSON object wrapped in a Markdown
# fence with a sentence of commentary below it, so the text cannot be passed to
# `json.loads` directly.
RESPONSE = """```json
{
  "title": "深度学习",
  "author": "Ian Goodfellow",
  "year": "2016",
  "publisher": "MIT Press"
}
```
以上信息摘自原书封面。"""

REQUIRED_FIELDS = ("title", "author", "year", "publisher")


def strip_json_fence(text: str) -> str:
    """Return the JSON body of a response, with any Markdown fence removed.

    Args:
        text: The raw text the model returned.

    Returns:
        The text between the first fence opener and the next fence closer, or
        the stripped input when the response carries no fence.

    Raises:
        ValueError: If a fence opens but never closes, because then the body
            cannot be located reliably.
    """
    opener = text.find("```")
    if opener == -1:
        return text.strip()

    body_start = text.find("\n", opener)
    if body_start == -1:
        raise ValueError("fence opener is not followed by a line break")
    body_start += 1

    closer = text.find("```", body_start)
    if closer == -1:
        raise ValueError("fence opens but never closes")
    return text[body_start:closer].strip()


def load_book(text: str) -> dict[str, object]:
    """Turn a raw response into a dict whose values are not yet checked.

    Args:
        text: The raw text the model returned.

    Returns:
        The decoded object. Values keep the types JSON gave them, so a year
        written as a string stays a string.

    Raises:
        json.JSONDecodeError: If the body is not valid JSON, for example a
            trailing comma the model added.
    """
    return json.loads(strip_json_fence(text))


def normalize_book(raw: dict[str, object]) -> dict[str, object]:
    """Check the fields by hand and return a copy with the year as an int.

    This function is the hand-written stand-in for a model definition: the
    required fields, the conversion rule, and the message are all spelled out
    here, and nothing enforces them for any other response shape.

    Args:
        raw: A dict as returned by `load_book`.

    Returns:
        A new dict whose `year` is an int. Unknown keys are copied through,
        since only a hand-written whitelist would remove them.

    Raises:
        ValueError: If any required field is missing or the year cannot be
            read as an int. The message lists every problem at once, which is
            what a caller needs to ask the model for one corrected answer.
    """
    problems: list[str] = [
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

    return {**raw, "year": year}


def main() -> None:
    # The raw response is not JSON, and the decoder's complaint names character
    # 1 instead of the fence that caused it. This is why step 1 exists.
    print("=== decoding the raw text ===")
    try:
        json.loads(RESPONSE)
    except json.JSONDecodeError as error:
        print(type(error).__name__, "->", error)
    print()

    # Step 1-2: fence off, then decode. Two decisions the caller never sees
    # once pydantic owns the boundary.
    raw = load_book(RESPONSE)
    print("=== decoded dict ===")
    print(raw)
    print()
    # JSON has no integer/string distinction to preserve here: the model wrote
    # "2016", so json hands back a str and no conversion happens unasked.
    assert isinstance(raw["year"], str)

    # Step 3: the fields are checked only when this function runs, and only
    # because someone wrote the checks.
    book = normalize_book(raw)
    print("=== validated dict ===")
    print(book)
    print()
    assert book["year"] == 2016

    # Step 4: what the caller gets when the response is wrong. The error text
    # is assembled by hand, and it only exists because `normalize_book`
    # remembered to collect instead of raising on the first field.
    broken = {"title": "深度学习", "year": "2016 年"}
    message = ""
    print("=== failure without pydantic ===")
    try:
        normalize_book(broken)
    except ValueError as error:
        message = str(error)
        print(type(error).__name__, "->", message)
    print()
    assert "missing field: author" in message
    assert "year is not a number" in message

    # The same data with no hand-written check is not an error at all: a key
    # that nothing validated simply reaches the code that reads it.
    unchecked = load_book('{"title": "深度学习", "year": 2016, "isbn": "978-7"}')
    assert "isbn" in unchecked  # extra key survives silently

    # And the failure that is easiest to ship: the dict looks fine until a
    # number is needed, then the error points at the arithmetic, not at the
    # response that caused it.
    print("=== the failure that ships ===")
    try:
        raw["year"] + 1  # str + int
    except TypeError as error:
        print(type(error).__name__, "->", error, "(raised far from the response)")
    print()

    print("Conclusion: without pydantic this file *is* the schema - the fields,")
    print("the conversion and the error text live in hand-written code that")
    print("nothing checks against the model's own description.")


if __name__ == "__main__":
    main()
