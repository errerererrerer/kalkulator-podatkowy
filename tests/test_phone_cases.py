"""The requests that the phone app sends give the results it expects.

The app's own test builds the same requests from the ``screen`` part of each case.
"""

import json
from pathlib import Path

import pytest

from taxcalc.bridge import answer

CASES = json.loads(Path(__file__).with_name("phone_cases.json").read_text(encoding="utf-8"))


def _value(result, path):
    """Find a value such as ``months.0.net``."""
    for key in path.split("."):
        result = result[int(key)] if isinstance(result, list) else result[key]
    return result


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["name"])
def test_phone_request_gives_the_expected_amounts(case):
    result = json.loads(answer(case["tab"], json.dumps(case["request"])))
    assert {path: _value(result, path) for path in case["result"]} == case["result"]
