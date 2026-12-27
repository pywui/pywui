"""Run on the phone by `mirror-wheels.yml`: does this `pydantic-core` work there?"""

from pydantic_core import (
    SchemaValidator,
    ValidationError,
    core_schema,
    from_json,
    to_json,
)

person = SchemaValidator(
    core_schema.typed_dict_schema(
        {
            "name": core_schema.typed_dict_field(core_schema.str_schema(pattern="^A")),
            "age": core_schema.typed_dict_field(core_schema.int_schema(ge=0)),
        }
    )
)
value = person.validate_json('{"name": "Ada", "age": "36"}')
assert value == {"name": "Ada", "age": 36}
assert from_json(to_json(value)) == value
try:
    person.validate_python({"name": "Bob", "age": -1})
except ValidationError as e:
    assert [x["type"] for x in e.errors()] == [  # noqa: PT017 - no pytest there
        "string_pattern_mismatch",
        "greater_than_equal",
    ]
else:
    raise AssertionError("wrong data was accepted")
print("pydantic-core works")
