"""Regression for error inputs and contexts that JSON cannot encode."""

import json

from app.request_diagnostics import validation_details


def test_validation_details_excludes_non_json_values_and_sensitive_input():
    details = validation_details([{"loc": ("body", "comment"), "msg": "Invalid value",
                                  "type": "value_error", "input": {"private": float("inf")},
                                  "ctx": {"error": ValueError("private")}}])
    assert json.loads(json.dumps(details, allow_nan=False)) == [
        {"loc": ["body", "comment"], "msg": "Invalid value", "type": "value_error"}]
