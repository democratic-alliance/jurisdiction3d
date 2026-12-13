"""Minimal JSON Schema (draft 2020-12 subset) validator for the fixtures.

Supports the keywords used by ``test-vectors/*.schema.json``: ``type``,
``const``, ``enum``, ``pattern``, ``required``, ``properties``,
``items``, ``minItems``, ``additionalProperties``. It is deliberately
small: full JSON Schema validation is out of scope for the reference
implementation and can be delegated to a standard library in production.
"""

import re

TYPES = {
    "object": dict,
    "array": list,
    "string": str,
    "number": (int, float),
    "integer": int,
    "boolean": bool,
    "null": type(None),
}


def validate(instance, schema, path="$"):
    """Return a list of violation strings; empty means valid."""
    errors = []

    def fail(msg):
        errors.append("%s: %s" % (path, msg))

    expected = schema.get("type")
    if expected is not None:
        types = expected if isinstance(expected, list) else [expected]
        # bool is a subclass of int in Python; exclude it from number/integer.
        if not any(
            (t in ("number", "integer") and isinstance(instance, bool))
            or isinstance(instance, TYPES[t])
            for t in types
        ):
            fail("expected type %s" % expected)
            return errors

    if "const" in schema and instance != schema["const"]:
        fail("expected const %r" % (schema["const"],))
    if "enum" in schema and instance not in schema["enum"]:
        fail("value %r not in enum" % (instance,))
    if "pattern" in schema and isinstance(instance, str) \
            and not re.search(schema["pattern"], instance):
        fail("%r does not match pattern %r" % (instance, schema["pattern"]))

    if isinstance(instance, dict):
        for key in schema.get("required", []):
            if key not in instance:
                fail("missing required property %r" % key)
        props = schema.get("properties", {})
        for key, value in instance.items():
            if key in props:
                errors.extend(validate(value, props[key], "%s.%s" % (path, key)))
            elif schema.get("additionalProperties") is False:
                fail("additional property %r not allowed" % key)
            elif isinstance(schema.get("additionalProperties"), dict):
                errors.extend(validate(
                    value, schema["additionalProperties"],
                    "%s.%s" % (path, key)))

    if isinstance(instance, list):
        if len(instance) < schema.get("minItems", 0):
            fail("expected at least %d items" % schema["minItems"])
        items = schema.get("items")
        if isinstance(items, dict):
            for idx, item in enumerate(instance):
                errors.extend(validate(item, items, "%s[%d]" % (path, idx)))

    return errors
