from copy import deepcopy
from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator


def object_output_schemas():
    for path in Path("tools").glob("*.yaml"):
        definition = yaml.safe_load(path.read_text())
        properties = (definition.get("output_schema") or {}).get("properties") or {}
        for name, schema in properties.items():
            if not isinstance(schema, dict):
                continue
            if name == "result" and schema.get("type") == "object":
                yield path.name, name, schema, False
            elif path.name == "tripo_get_task.yaml" and name in {"assets", "rig_checks"}:
                yield path.name, name, schema, True
            elif path.name == "tripo_get_tasks.yaml" and name == "results":
                yield path.name, name, schema, True


@pytest.mark.parametrize(
    "value",
    [
        {},
        {"data": [{"value": 1}], "extra": None},
        {"name": "file-like", "url": "https://example.invalid/x"},
        None,
        [],
        "text",
    ],
)
def test_object_outputs_keep_unrestricted_json_contract(value):
    # The equivalent allOf keeps Dify's variable picker from treating a bare object as File.
    checked = 0
    for path, name, schema, is_array in object_output_schemas():
        previous = deepcopy(schema)
        inner = previous["items"] if is_array else previous
        assert inner.pop("allOf") == [{"type": "object"}], (path, name)
        Draft202012Validator.check_schema(schema)
        sample = [value] if is_array else value
        assert Draft202012Validator(schema).is_valid(sample) == Draft202012Validator(
            previous
        ).is_valid(sample), (path, name, value)
        checked += 1
    assert checked > 0
