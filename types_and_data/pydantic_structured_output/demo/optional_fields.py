"""Show that `Optional` and an omissible field are two different things.

`Optional[X]` is a typing annotation: the value may be `X` or `None`. It says
nothing about whether the input may leave the field out, which is decided by
a default value alone. Pydantic v1 used to give `Optional[X]` an implicit
default of `None`; v2 makes a field with no default required, so the two ideas
must not be confused.

Run with `python optional_fields.py`.
"""

from typing import Optional

from pydantic import BaseModel, ValidationError


class Book(BaseModel):
    """Two optional-shaped fields, one without a default and one with `= None`."""

    subtitle: Optional[str]
    note: Optional[str] = None


class RequiredNoteBook(BaseModel):
    """A field that may be omitted but must never be `None`."""

    note: str = ""


class OptionalNoteBook(BaseModel):
    """Same field with `Optional` added, which silently accepts `None`."""

    note: Optional[str] = ""


def ex_optional_vs_default() -> None:
    """Show that only the field with `= None` can be omitted.

    `subtitle: Optional[str]` allows `None` but is still required, so leaving
    it out raises `missing`. `note: Optional[str] = None` passes both ways:
    omitted it takes the default, and `None` is a valid value for the type.
    """
    print("=== Optional[str] vs Optional[str] = None ===")
    rows = []
    for label, payload in [
        ("subtitle=None", {"subtitle": None, "note": None}),
        ("subtitle omitted", {"note": None}),
        ("note omitted", {"subtitle": "副标题"}),
        ("note=None", {"subtitle": "副标题", "note": None}),
    ]:
        try:
            book = Book.model_validate(payload)
        except ValidationError as error:
            rows.append((label, f"rejected ({error.errors()[0]['type']})"))
        else:
            rows.append((label, f"subtitle={book.subtitle!r}, note={book.note!r}"))
    for label, outcome in rows:
        print(f"  {label:<16} -> {outcome}")
    print()


def ex_optional_allows_none() -> None:
    """Show why `Optional` is wrong when the field should only be omissible.

    `note: str = ""` can be omitted and falls back to an empty string; passing
    `None` fails with `string_type`. Adding `Optional` to the same default
    opens the door for `None` as well, so the field value is suddenly `None`
    where callers expect a string.
    """
    print("=== Optional widens the accepted values ===")
    for label, model in [
        ('note: str = ""', RequiredNoteBook),
        ('note: Optional[str] = ""', OptionalNoteBook),
    ]:
        print(label)
        for input_label, payload in [("omitted", {}), ("None", {"note": None})]:
            try:
                note = model.model_validate(payload).note
            except ValidationError as error:
                outcome = f"rejected ({error.errors()[0]['type']})"
            else:
                outcome = repr(note)
            print(f"  {input_label:<8}-> {outcome}")
    print()


def main() -> None:
    """Run each example step in order."""
    ex_optional_vs_default()
    ex_optional_allows_none()


if __name__ == "__main__":
    main()
