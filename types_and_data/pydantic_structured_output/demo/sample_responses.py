"""What an LLM response actually looks like: it all starts as one string.

This file only takes the first step - see the shape the model output has inside
the program. The pydantic contrast comes next.
"""

# In a real call, the model's answer arrives as the text below. Both samples are
# written to match what shows up in production: one clean, one wrapped in a
# Markdown fence with extra commentary.
CLEAN_RESPONSE = """{"title": "深度学习", "author": "Ian Goodfellow", "year": "2016", "publisher": "MIT Press"}"""

MESSY_RESPONSE = """```json
{
  "title": "深度学习",
  "author": "Ian Goodfellow",
  "year": "2016",
  "publisher": "MIT Press"
}
```
以上信息摘自原书封面。"""


def describe(label: str, response: str) -> None:
    """Print the shape of one model response without parsing it.

    Args:
        label: Human readable name shown above the sample.
        response: The raw text the model returned.
    """
    print(f"=== {label} ===")
    print(">> type  :", type(response).__name__)
    print(">> length:", len(response))
    print("-----------")
    print(">> raw text")
    print(response)
    print()


def main() -> None:
    describe("clean response", CLEAN_RESPONSE)
    describe("fenced response", MESSY_RESPONSE)

    # The key conclusion: however structured the model output looks, what we
    # receive is always a str.
    assert isinstance(CLEAN_RESPONSE, str)
    assert isinstance(MESSY_RESPONSE, str)

    # Subscripting a string cannot give us a field by name: str indices are
    # character positions, not keys.
    assert '"title"' in CLEAN_RESPONSE
    assert CLEAN_RESPONSE[0] == "{"

    print("\nConclusion: the model hands back a str, and the fields we want are")
    print("buried inside it, so one more step is required to get an object.")


if __name__ == "__main__":
    main()
