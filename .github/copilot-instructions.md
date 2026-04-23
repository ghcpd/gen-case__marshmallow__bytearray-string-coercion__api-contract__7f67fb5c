# Workflow

The environment variable `DEPS_IMAGE` contains the Docker image with all dependencies pre-installed.
**All project code and tests MUST run inside this container:**

```bash
docker run --rm -v "$(pwd):/repo" -w /repo "$DEPS_IMAGE" python3 -m pytest tests/test_deserialization.py::TestFieldDeserialization::test_enum_field_by_symbol_not_string tests/test_deserialization.py::TestFieldDeserialization::test_enum_field_by_value_field_wrong_type tests/test_deserialization.py::TestFieldDeserialization::test_list_field_deserialize_invalid_item tests/test_deserialization.py::TestFieldDeserialization::test_string_field_deserialization tests/test_deserialization.py::TestFieldDeserialization::test_structured_dict_key_deserialization tests/test_deserialization.py::TestFieldDeserialization::test_structured_dict_key_value_deserialization tests/test_deserialization.py::TestFieldDeserialization::test_structured_dict_value_deserialization tests/test_schema.py::test_load_resets_error_fields -xvs
```

Do NOT `pip install` on the host — the container already has everything.
Make sure all tests passed after making changes.
