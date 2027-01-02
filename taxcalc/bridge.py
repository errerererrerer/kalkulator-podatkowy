"""One text-in, text-out entry point for programs that embed the package, such as the phone app."""

import json
from decimal import InvalidOperation

from taxcalc.api import business_result, contract_result, vat_result, years_result
from taxcalc.requests import (
    BAD_REQUEST,
    INVALID_VALUE,
    RequestFailure,
    calculate,
    error_body,
    parse_body,
)

HANDLERS = {
    "contract": contract_result,
    "business": business_result,
    "vat": vat_result,
}


def _result(kind: str, body: str) -> dict:
    if kind == "years":
        return years_result()
    handler = HANDLERS.get(kind)
    if handler is None:
        raise RequestFailure(BAD_REQUEST, f"{kind}: unknown kind")
    try:
        return calculate(handler, parse_body(body))
    except (InvalidOperation, RecursionError) as error:
        raise RequestFailure(INVALID_VALUE, "Calculation out of range") from error


def answer(kind: str, body: str) -> str:
    """Return the JSON result of a request, or a JSON error object."""
    try:
        data = _result(kind, body)
    except RequestFailure as failure:
        data = error_body(failure.code, failure.message)
    return json.dumps(data)
