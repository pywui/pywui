"""Run on the phone by `mirror-wheels.yml`: does this `pydantic-core` work there?"""

import sys

import pytest
from pydantic_core import (
    SchemaValidator,
    ValidationError,
    core_schema,
    from_json,
    to_json,
)


def test_it_works_on_this_system() -> None:
    """It loads, validates, refuses, and writes JSON."""
    fields = {
        "name": core_schema.str_schema(pattern="^A"),
        "age": core_schema.int_schema(ge=0),
    }
    person = SchemaValidator(
        core_schema.typed_dict_schema(
            {k: core_schema.typed_dict_field(v) for k, v in fields.items()}
        )
    )
    value = person.validate_json('{"name": "Ada", "age": "36"}')
    assert value == {"name": "Ada", "age": 36}
    assert from_json(to_json(value)) == value
    with pytest.raises(ValidationError) as caught:
        person.validate_python({"name": "Bob", "age": -1})
    errors = [e["type"] for e in caught.value.errors()]
    assert errors == ["string_pattern_mismatch", "greater_than_equal"]
    print("pydantic-core works on", sys.platform)
